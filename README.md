# Growth Bible

A 90-day tracker for three goals: **become an expert, ship projects, get paid.**

Built with Python + FastAPI + SQLite. No JavaScript framework, no build step,
no Docker. Every file is meant to be readable by someone still learning.

---

## What it tracks

| Page | What it's for |
|---|---|
| **Dashboard** | The "am I actually improving?" numbers, all on one screen |
| **Daily log** | One line per day: what you shipped, hours, outreach, energy |
| **Projects** | Planned / building / shipped. A project cannot be marked shipped without a live URL |
| **Ladders** | Your level (1-5) on Money Movement, Identity & Access, State Machines, Multi-tenancy |
| **Outreach** | Every person you pitched, and what came of it. This is goal 3 |
| **Reflect** | The Friday explain-back: describe one concept in plain English |

### The six numbers on the dashboard

1. **Day streak** - consistency
2. **Projects shipped** - output
3. **Ladder points** - depth (target: 16 of 20, meaning level 4 on all four)
4. **Replies** - whether anyone is biting
5. **Build hours** - time on tools
6. **Explain-backs** - proof you actually understand what you built

---

## Run it on your own laptop first

You need Python 3.10 or newer.

```bash
# 1. Get into the folder
cd growth-bible

# 2. Create an isolated space for this project's libraries
python -m venv venv

# 3. Turn it on
#    Windows:
venv\Scripts\activate
#    Mac/Linux:
source venv/bin/activate

# 4. Install what it needs
pip install -r requirements.txt

# 5. Start it
uvicorn main:app --reload
```

Open **http://127.0.0.1:8000** in your browser.
The password is `changeme` until you set your own.

`--reload` means the server restarts automatically when you edit a file. Useful
while working, not used in production.

---

## Deploy it to Railway

### Step 1 - Put it on GitHub

```bash
git init
git add .
git commit -m "growth bible v1"
```

Create an empty repository on GitHub (make it **private**, this is personal data),
then:

```bash
git remote add origin https://github.com/YOURNAME/growth-bible.git
git branch -M main
git push -u origin main
```

### Step 2 - Create the Railway project

1. Go to railway.app, sign in with GitHub.
2. **New Project** → **Deploy from GitHub repo** → pick `growth-bible`.
3. Railway detects Python, installs `requirements.txt`, and runs the `Procfile`.

### Step 3 - Add a volume (IMPORTANT - do not skip)

Railway wipes the container's files on every redeploy. Without this step, your
whole bible disappears the next time you push code.

A **volume** is a piece of storage that survives redeploys.

1. In your Railway service, go to **Settings** → **Volumes** → **Add Volume**
2. Set the mount path to: `/data`

### Step 4 - Set your environment variables

In Railway, open **Variables** and add these four:

| Variable | Value | What it does |
|---|---|---|
| `DB_PATH` | `/data/growth.db` | Puts the database on the volume so it survives |
| `APP_PASSWORD` | something only you know | The password to get in |
| `START_DATE` | `2026-08-01` (your actual day 1) | Makes the "Day X of 90" counter correct |
| `WEEKLY_OUTREACH_TARGET` | `10` | How many pitches per week you're aiming for |

### Step 5 - Get your URL

**Settings** → **Networking** → **Generate Domain**.

You now have a live URL. Bookmark it on your phone. **That's your first ship.**

### Checking it's alive

Visit `your-url/health` - it should return `{"status":"ok"}` without asking for a
password. Handy for confirming a deploy worked.

---

## The files, explained

| File | What's in it |
|---|---|
| `main.py` | Every page and every form. Start reading here |
| `db.py` | All the database code and the stats calculations |
| `templates/` | The HTML pages. `base.html` is the shared shell |
| `static/style.css` | All styling. **You are not allowed to spend time here** |
| `requirements.txt` | The four libraries this needs |
| `Procfile` | Tells Railway how to start the app |
| `CLAUDE.md` | Rules for Claude Code when you edit this project |
| `later.md` | Where every shiny distraction goes to wait |

---

## Known issues (deliberate)

These are shortcuts I took on purpose, and each one is a lesson waiting for you.

1. **Single shared password, no user accounts.** This is Identity & Access
   Level 1. When you hit Level 2 on that ladder, come back and replace it with
   proper sessions. That's the assignment.
2. **No tests.** Add them when you start Testing on your own.
3. **No edit/delete on most records.** Add it yourself - it's a good first
   Claude Code exercise on this codebase.
4. **SQLite only.** Fine for one user forever. Move to Postgres only if you
   somehow need to.

---

## Your first three tasks with this app

1. **Deploy it.** Get the URL. Log today's entry.
2. **Read `main.py` top to bottom.** Ask Claude Code to explain any line you
   don't understand, in plain English. This is your first diff-reading rep.
3. **Add one small feature yourself** - a delete button on the daily log is a
   good one. Use the build loop from your process doc.
