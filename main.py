"""
The Growth Bible - a 90 day tracker for becoming an expert, shipping projects,
and getting paid.

Stack: FastAPI + SQLite + Jinja templates. No JavaScript framework, no build
step, no Docker. Everything here is meant to be readable.

Run locally:   uvicorn main:app --reload
Then open:     http://127.0.0.1:8000
"""

import hashlib
import os
from datetime import date, timedelta

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import db

app = FastAPI(title="Growth Bible")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# --- Settings you can change with environment variables on Railway ----------

# The day your 90 days started. Set START_DATE=2026-08-01 on Railway.
START_DATE = os.environ.get("START_DATE", date.today().isoformat())

# A single password so the whole internet cannot edit your bible.
# Set APP_PASSWORD on Railway to something only you know.
APP_PASSWORD = os.environ.get("APP_PASSWORD", "changeme")

# How many outreach messages you want to send per week.
WEEKLY_OUTREACH_TARGET = int(os.environ.get("WEEKLY_OUTREACH_TARGET", "10"))

# The cookie value we hand out after a correct password.
# This is deliberately simple - it is Identity & Access Level 1.
# When you reach Level 2 on that ladder, come back and replace it properly.
SESSION_TOKEN = hashlib.sha256(f"growth-bible::{APP_PASSWORD}".encode()).hexdigest()

PRIMITIVES = [
    "Money Movement",
    "Identity & Access",
    "State Machines",
    "Multi-tenancy",
    "Scheduling",
    "Integration",
    "Reporting",
    "Other",
]

OUTCOMES = ["sent", "no reply", "replied", "call booked", "won", "lost"]


@app.on_event("startup")
def startup():
    db.init_db()


def logged_in(request: Request) -> bool:
    return request.cookies.get("session") == SESSION_TOKEN


def render(request: Request, template: str, **context):
    """Every page gets the same base context, so we do it in one place."""
    context.setdefault("today", date.today().isoformat())
    context.setdefault("stats", db.stats(START_DATE))
    context.setdefault("target", WEEKLY_OUTREACH_TARGET)
    return templates.TemplateResponse(template, {"request": request, **context})


def guard(request: Request):
    """Returns a redirect if the person is not logged in, otherwise None."""
    if not logged_in(request):
        return RedirectResponse("/login", status_code=303)
    return None


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(
        "login.html", {"request": request, "error": None}
    )


@app.post("/login")
def do_login(request: Request, password: str = Form(...)):
    if password == APP_PASSWORD:
        response = RedirectResponse("/", status_code=303)
        response.set_cookie(
            "session",
            SESSION_TOKEN,
            httponly=True,      # JavaScript cannot read it
            samesite="lax",     # not sent from other sites
            max_age=60 * 60 * 24 * 120,   # about 4 months
        )
        return response
    return templates.TemplateResponse(
        "login.html", {"request": request, "error": "Wrong password."}
    )


@app.get("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("session")
    return response


# ---------------------------------------------------------------------------
# Dashboard - the "am I actually improving" page
# ---------------------------------------------------------------------------

@app.get("/")
def dashboard(request: Request):
    if (r := guard(request)):
        return r

    logs = db.get_logs(limit=28)
    logged_days = {row["day"] for row in logs}

    # Last 28 days as a simple grid so you can SEE the consistency.
    grid = []
    for offset in range(27, -1, -1):
        day = (date.today() - timedelta(days=offset)).isoformat()
        grid.append({"day": day, "done": day in logged_days})

    return render(
        request,
        "dashboard.html",
        grid=grid,
        ladders=db.get_ladders(),
        recent=logs[:7],
        level_names=db.LEVEL_NAMES,
        logged_today=date.today().isoformat() in logged_days,
    )


# ---------------------------------------------------------------------------
# Daily log
# ---------------------------------------------------------------------------

@app.get("/log")
def log_page(request: Request):
    if (r := guard(request)):
        return r
    return render(request, "log.html", logs=db.get_logs())


@app.post("/log")
def add_log(
    request: Request,
    day: str = Form(...),
    what_i_shipped: str = Form(...),
    build_hours: float = Form(0),
    outreach_count: int = Form(0),
    energy: int = Form(3),
    got_stuck_on: str = Form(""),
):
    if (r := guard(request)):
        return r

    conn = db.connect()
    # If you log the same day twice, the second one replaces the first.
    conn.execute(
        """INSERT INTO daily_log
             (day, what_i_shipped, build_hours, outreach_count, energy, got_stuck_on, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(day) DO UPDATE SET
             what_i_shipped = excluded.what_i_shipped,
             build_hours    = excluded.build_hours,
             outreach_count = excluded.outreach_count,
             energy         = excluded.energy,
             got_stuck_on   = excluded.got_stuck_on""",
        (day, what_i_shipped, build_hours, outreach_count, energy,
         got_stuck_on, date.today().isoformat()),
    )
    conn.commit()
    conn.close()
    return RedirectResponse("/log", status_code=303)


# ---------------------------------------------------------------------------
# Projects
# ---------------------------------------------------------------------------

@app.get("/projects")
def projects_page(request: Request):
    if (r := guard(request)):
        return r
    return render(
        request, "projects.html",
        projects=db.get_projects(), primitives=PRIMITIVES,
    )


@app.post("/projects")
def add_project(
    request: Request,
    name: str = Form(...),
    primitive: str = Form(...),
    notes: str = Form(""),
):
    if (r := guard(request)):
        return r
    conn = db.connect()
    conn.execute(
        """INSERT INTO projects (name, primitive, status, started_on, notes)
           VALUES (?, ?, 'planned', ?, ?)""",
        (name, primitive, date.today().isoformat(), notes),
    )
    conn.commit()
    conn.close()
    return RedirectResponse("/projects", status_code=303)


@app.post("/projects/{project_id}")
def update_project(
    request: Request,
    project_id: int,
    status: str = Form(...),
    live_url: str = Form(""),
    writeup_url: str = Form(""),
):
    if (r := guard(request)):
        return r

    # A project only counts as shipped when it has a live URL. No URL, no ship.
    if status == "shipped" and not live_url.strip():
        status = "building"

    shipped_on = date.today().isoformat() if status == "shipped" else None

    conn = db.connect()
    conn.execute(
        """UPDATE projects
              SET status = ?, live_url = ?, writeup_url = ?,
                  shipped_on = COALESCE(?, shipped_on)
            WHERE id = ?""",
        (status, live_url, writeup_url, shipped_on, project_id),
    )
    conn.commit()
    conn.close()
    return RedirectResponse("/projects", status_code=303)


# ---------------------------------------------------------------------------
# Ladders
# ---------------------------------------------------------------------------

@app.get("/ladders")
def ladders_page(request: Request):
    if (r := guard(request)):
        return r
    return render(
        request, "ladders.html",
        ladders=db.get_ladders(), level_names=db.LEVEL_NAMES,
    )


@app.post("/ladders/{ladder_id}")
def update_ladder(
    request: Request,
    ladder_id: int,
    level: int = Form(...),
    evidence: str = Form(""),
):
    if (r := guard(request)):
        return r
    conn = db.connect()
    conn.execute(
        "UPDATE ladders SET level = ?, evidence = ?, updated_on = ? WHERE id = ?",
        (level, evidence, date.today().isoformat(), ladder_id),
    )
    conn.commit()
    conn.close()
    return RedirectResponse("/ladders", status_code=303)


# ---------------------------------------------------------------------------
# Outreach - goal number 3
# ---------------------------------------------------------------------------

@app.get("/outreach")
def outreach_page(request: Request):
    if (r := guard(request)):
        return r
    return render(
        request, "outreach.html",
        outreach=db.get_outreach(), outcomes=OUTCOMES,
    )


@app.post("/outreach")
def add_outreach(
    request: Request,
    who: str = Form(...),
    channel: str = Form(...),
    pitch: str = Form(""),
):
    if (r := guard(request)):
        return r
    conn = db.connect()
    conn.execute(
        "INSERT INTO outreach (day, who, channel, pitch, outcome) VALUES (?, ?, ?, ?, 'sent')",
        (date.today().isoformat(), who, channel, pitch),
    )
    conn.commit()
    conn.close()
    return RedirectResponse("/outreach", status_code=303)


@app.post("/outreach/{outreach_id}")
def update_outreach(request: Request, outreach_id: int, outcome: str = Form(...)):
    if (r := guard(request)):
        return r
    conn = db.connect()
    conn.execute("UPDATE outreach SET outcome = ? WHERE id = ?", (outcome, outreach_id))
    conn.commit()
    conn.close()
    return RedirectResponse("/outreach", status_code=303)


# ---------------------------------------------------------------------------
# Weekly reflection - the Friday explain-back
# ---------------------------------------------------------------------------

@app.get("/reflect")
def reflect_page(request: Request):
    if (r := guard(request)):
        return r
    # Default to the Sunday at the end of this week.
    today = date.today()
    week_ending = (today + timedelta(days=6 - today.weekday())).isoformat()
    return render(
        request, "reflect.html",
        reflections=db.get_reflections(), week_ending=week_ending,
    )


@app.post("/reflect")
def add_reflection(
    request: Request,
    week_ending: str = Form(...),
    concept: str = Form(...),
    plain_english: str = Form(...),
    what_stalled_me: str = Form(""),
):
    if (r := guard(request)):
        return r
    conn = db.connect()
    conn.execute(
        """INSERT INTO reflections
             (week_ending, concept, plain_english, what_stalled_me, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (week_ending, concept, plain_english, what_stalled_me, date.today().isoformat()),
    )
    conn.commit()
    conn.close()
    return RedirectResponse("/reflect", status_code=303)


# A tiny endpoint so you can check the app is alive without logging in.
@app.get("/health")
def health():
    return {"status": "ok"}
