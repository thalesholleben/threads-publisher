# AGENTS.md

Operational guide for any coding agent working in this repository. Short and stable.

## What it is

A Python CLI that creates, lists and deletes posts on Threads through the official Meta API
(Graph API). A single script (`post.py`) with subcommands, plus an OAuth helper (`auth.py`).

## Layout

- `post.py`: entrypoint. Subcommands `create-post`, `list-posts`, `delete-post`. With `--image` it uploads the image to a WordPress and uses the URL.
- `auth.py`: OAuth flow, exchanges for a long-lived token and writes token/user_id to `.env`.
- `.env.example`: credentials template. Copy to `.env` and fill in. The real `.env` is never committed.
- `voice.md`: tone of voice guidelines for writing posts.
- `SKILL.md`: skill manifest (use by agents).
- `requirements.txt`: dependency (`requests`).

## Setup and run

```
pip install -r requirements.txt
cp .env.example .env   # fill in credentials
python post.py create-post --text "..."
```

## Rules (do not break)

- Never commit `.env`, tokens, secrets or App Passwords. Only `.env.example` with placeholders.
- Do not print the contents of `.env` in logs or output.
- Post text follows `voice.md`: no em dashes, at most 1 emoji per post.
- Do not add heavy dependencies; the project uses only `requests`.
- User-facing strings and comments in `post.py`/`auth.py` are in Portuguese by design; keep them in Portuguese unless asked otherwise.

## Validation

- `python -m py_compile post.py auth.py` to check syntax.
- Test with a test account before publishing for real.
