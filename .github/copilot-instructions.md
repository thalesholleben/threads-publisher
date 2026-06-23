# Copilot Instructions

Use `AGENTS.md` as the source of truth for repository structure, validation commands,
style rules, and security constraints.

Minimum validation after code changes:

```powershell
python -m py_compile post.py auth.py
```

Never commit `.env`, OAuth tokens, app secrets, WordPress credentials, or application
passwords. Only `.env.example` with placeholders belongs in the repository.
