# Security Policy

This project handles API credentials (OAuth tokens, App Secret, WordPress App Password). Treat
them with care.

## Best practices

- Never commit the `.env` file. Only `.env.example` (with placeholders) goes into the repository.
- The `.gitignore` already ignores `.env`, `__pycache__/` and `*.pyc`.
- If a token leaks, revoke/rotate it immediately in the provider panel (Meta for Developers).
- Do not paste the contents of `.env` into issues, logs or screenshots.

## Reporting a vulnerability

If you find a security issue, **do not open a public issue**. Use this repository's
[private GitHub Security Advisories](https://docs.github.com/code-security/security-advisories)
(**Security > Report a vulnerability** tab). Expect a reply within a few days.

## Scope

In scope: the code in this repository (`post.py`, `auth.py`). Out of scope: the third-party
APIs (Threads/Meta) and their policies.
