---
name: threads-publisher
description: Create, list and delete posts on Threads through the official Meta API (Graph API). Use when the user asks to post, publish, list or delete Threads posts, with text or an image by URL. Includes auth.py to refresh the OAuth token.
---

# Threads Publisher

Skill to publish on Threads through the official Meta API using the `post.py` in this folder.
Credentials live in `.env` next to the scripts (copy `.env.example` to `.env` and fill it in).
See the [README.md](README.md) for setup, troubleshooting and token refresh details.

## Tone of voice (IMPORTANT)

Before writing any post, read [voice.md](voice.md) in this folder and follow those guidelines:
natural, warm language, no corporate jargon and no em dashes. Confirm the final text with the
account owner before publishing.

**Emoji rule:** at most **1 emoji per post**. Never use 2 or more emojis in the same post
(counts for the whole post, not per line).

## Prerequisite (one time)

```powershell
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in the credentials. With a valid long-lived token
(~60 days) in `.env`, just use `post.py` directly. If the token expires or you get an auth
error, run `python auth.py` (needs an HTTPS tunnel, see README).

## Publish text

With emoji/special characters, pass the text from a file (never a shell escape like
`$'\U0001f4aa'`, which comes out broken):

```powershell
python post.py create-post --text "$(cat post.txt)"
```

Without emoji, you can pass it inline normally:

```powershell
python post.py create-post --text "Post text"
```

Limit: 500 UTF-8 bytes. The script auto-decodes literal escapes and, if the API rejects it,
republishes without emoji automatically.

## Publish with an image (public URL)

```powershell
python post.py create-post --text "Post with image" --image-url "https://example.com/image.jpg"
```

## Publish with a local image (auto-uploads to WordPress)

Threads only accepts images by public URL. With `--image` the script uploads the local file to
a WordPress media library (via REST API + Application Password), takes the `source_url` and uses
it as `image_url`. No need to delete it afterwards: WP stays as a permanent host.

```powershell
python post.py create-post --text "$(cat post.txt)" --image "C:\path\image.png"
```

Prerequisite (one time): fill in `WP_URL`, `WP_USER` and `WP_APP_PASSWORD` in `.env`.
Generate the App Password in **WP Admin > Users > Profile > Application Passwords**. Use `--image`
OR `--image-url`, not both.

## List recent posts

```powershell
python post.py list-posts
```

## Delete a post

Uses the `media_id` returned when publishing (or the `id` from `list-posts`):

```powershell
python post.py delete-post --post-id 1234567890123456
```

Requires the `threads_delete` permission on the token. If you get a permission error, add
`threads_delete` to `THREADS_SCOPES` in `.env` and run `python auth.py` again (see README).
Limit: 100 deletes/day per account.

## Notes

- Always run the commands from the skill folder (the scripts read the `.env` next to them).
- Do not expose the contents of `.env` in answers or commits.
