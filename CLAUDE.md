# Project Rules

## How to talk to me

I am not a professional developer. Explain everything in plain English, define
technical terms the first time you use them, and keep paragraphs to 3 sentences.

After every change, end with:

**What I did:** (plain sentences, no jargon)
**Why:** (what problem it solves)
**How to test it:** (exact steps)
**Flags:** (risks or shortcuts, or "nothing")

## Stack - DO NOT CHANGE OR ADD TO

- Python + FastAPI
- SQLite via the built-in `sqlite3` module. **No ORM.**
- Jinja2 templates, plain HTML, one CSS file
- No JavaScript frameworks, no build step, no Docker, no CI/CD
- No new dependencies without asking me first and explaining why in one sentence

## Working style

- Work directly on `main`. Commit with short messages. **Never create branches
  or pull requests.**
- Make ONE change at a time. Stop and let me test before moving on.
- If a task needs more than ~100 lines of new code, stop and propose a plan first.
- Never refactor or "improve" code I did not ask you to touch.
- Prefer the boring, obvious solution over the clever one.
- Keep the comments in the code. They are there so I can learn from them.

## What this project is

A personal 90-day tracker with three goals: become an expert, ship projects,
get paid. It tracks a daily log, projects, four skill ladders, client outreach,
and weekly reflections.

## Hard scope limit

This app is DONE. It is a tracker, not a project. Do not suggest new features.
If I ask for a feature, it must be finishable in under an hour, or say no.
