"""
Everything that touches the database lives here.

We use SQLite through Python's built-in sqlite3 module. No ORM on purpose:
you should be able to read the actual SQL and know exactly what is happening.
"""

import os
import sqlite3
from datetime import date, timedelta

# Where the database file lives.
# Locally this is just ./growth.db
# On Railway you set DB_PATH=/data/growth.db so the data survives redeploys.
DB_PATH = os.environ.get("DB_PATH", "growth.db")

# The four ladders you are climbing. Seeded once when the database is created.
LADDERS = [
    ("Money Movement", "Collect payments reliably, then split, hold and reconcile them."),
    ("Identity & Access", "Login, roles, permissions, and keeping tenants isolated."),
    ("State Machines", "Records that move through stages with rules you control."),
    ("Multi-tenancy", "One system serving many businesses, with zero data leaks."),
]

LEVEL_NAMES = {
    1: "Happy path",
    2: "Reliable",
    3: "Business rules",
    4: "Complex / isolated",
    5: "Consultant",
}


def connect():
    """Open a connection. Rows come back like dictionaries, which is easier to read."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the tables if they do not exist yet. Safe to run on every startup."""
    conn = connect()
    c = conn.cursor()

    # One row per day you showed up.
    c.execute("""
        CREATE TABLE IF NOT EXISTS daily_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL UNIQUE,
            what_i_shipped TEXT NOT NULL,
            build_hours REAL NOT NULL DEFAULT 0,
            outreach_count INTEGER NOT NULL DEFAULT 0,
            energy INTEGER NOT NULL DEFAULT 3,
            got_stuck_on TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # Projects you are building or have shipped.
    c.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            primitive TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'planned',
            live_url TEXT,
            writeup_url TEXT,
            started_on TEXT,
            shipped_on TEXT,
            notes TEXT
        )
    """)

    # Your four skill ladders and what level you are on.
    c.execute("""
        CREATE TABLE IF NOT EXISTS ladders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            blurb TEXT NOT NULL,
            level INTEGER NOT NULL DEFAULT 1,
            evidence TEXT,
            updated_on TEXT
        )
    """)

    # Goal 3: get the bag. Every person you reached out to.
    c.execute("""
        CREATE TABLE IF NOT EXISTS outreach (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            who TEXT NOT NULL,
            channel TEXT NOT NULL,
            pitch TEXT,
            outcome TEXT NOT NULL DEFAULT 'sent'
        )
    """)

    # The Friday explain-back. Proof you actually understand what you built.
    c.execute("""
        CREATE TABLE IF NOT EXISTS reflections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            week_ending TEXT NOT NULL,
            concept TEXT NOT NULL,
            plain_english TEXT NOT NULL,
            what_stalled_me TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # Seed the four ladders the first time only.
    existing = c.execute("SELECT COUNT(*) AS n FROM ladders").fetchone()["n"]
    if existing == 0:
        for name, blurb in LADDERS:
            c.execute(
                "INSERT INTO ladders (name, blurb, level, evidence, updated_on) VALUES (?, ?, 1, '', ?)",
                (name, blurb, date.today().isoformat()),
            )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Reading data
# ---------------------------------------------------------------------------

def get_logs(limit=60):
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM daily_log ORDER BY day DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return rows


def get_projects():
    conn = connect()
    rows = conn.execute(
        """SELECT * FROM projects
           ORDER BY CASE status
                WHEN 'building' THEN 0
                WHEN 'planned' THEN 1
                WHEN 'shipped' THEN 2
                ELSE 3 END,
           id DESC"""
    ).fetchall()
    conn.close()
    return rows


def get_ladders():
    conn = connect()
    rows = conn.execute("SELECT * FROM ladders ORDER BY id").fetchall()
    conn.close()
    return rows


def get_outreach(limit=100):
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM outreach ORDER BY day DESC, id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return rows


def get_reflections():
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM reflections ORDER BY week_ending DESC"
    ).fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# The numbers that tell you whether you are actually improving
# ---------------------------------------------------------------------------

def current_streak():
    """
    How many days in a row you logged something.

    Counts backwards from today. If you have not logged today yet, we start
    from yesterday so the streak does not look broken before the day is over.
    """
    conn = connect()
    rows = conn.execute("SELECT day FROM daily_log ORDER BY day DESC").fetchall()
    conn.close()

    logged_days = {r["day"] for r in rows}
    if not logged_days:
        return 0

    today = date.today()
    start = today if today.isoformat() in logged_days else today - timedelta(days=1)

    streak = 0
    cursor = start
    while cursor.isoformat() in logged_days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def stats(start_date_iso):
    """The dashboard numbers, all in one place."""
    conn = connect()
    c = conn.cursor()

    shipped = c.execute(
        "SELECT COUNT(*) AS n FROM projects WHERE status = 'shipped'"
    ).fetchone()["n"]

    building = c.execute(
        "SELECT COUNT(*) AS n FROM projects WHERE status = 'building'"
    ).fetchone()["n"]

    total_hours = c.execute(
        "SELECT COALESCE(SUM(build_hours), 0) AS h FROM daily_log"
    ).fetchone()["h"]

    total_outreach = c.execute(
        "SELECT COALESCE(SUM(outreach_count), 0) AS n FROM daily_log"
    ).fetchone()["n"]

    replies = c.execute(
        "SELECT COUNT(*) AS n FROM outreach WHERE outcome IN ('replied', 'call booked', 'won')"
    ).fetchone()["n"]

    wins = c.execute(
        "SELECT COUNT(*) AS n FROM outreach WHERE outcome = 'won'"
    ).fetchone()["n"]

    ladder_total = c.execute(
        "SELECT COALESCE(SUM(level), 0) AS n FROM ladders"
    ).fetchone()["n"]

    reflections_done = c.execute(
        "SELECT COUNT(*) AS n FROM reflections"
    ).fetchone()["n"]

    # This week's outreach, measured against the weekly target.
    monday = (date.today() - timedelta(days=date.today().weekday())).isoformat()
    outreach_this_week = c.execute(
        "SELECT COUNT(*) AS n FROM outreach WHERE day >= ?", (monday,)
    ).fetchone()["n"]

    conn.close()

    start = date.fromisoformat(start_date_iso)
    days_in = (date.today() - start).days + 1
    days_in = max(0, min(days_in, 90))

    return {
        "shipped": shipped,
        "building": building,
        "total_hours": round(total_hours, 1),
        "total_outreach": total_outreach,
        "replies": replies,
        "wins": wins,
        "ladder_total": ladder_total,
        "ladder_max": 20,          # 4 ladders x level 5
        "ladder_target": 16,       # 4 ladders x level 4 = your goal
        "reflections_done": reflections_done,
        "outreach_this_week": outreach_this_week,
        "days_in": days_in,
        "days_left": 90 - days_in,
        "streak": current_streak(),
    }
