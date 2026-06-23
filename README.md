# Threads Publisher

Create, list and delete posts on Threads through the official Meta API (Graph API).

- Base: `https://graph.threads.net/v1.0`
- Product: Threads API (Meta for Developers)

## Tone of voice

Before writing any post, **read `voice.md`** in this folder and follow those guidelines:
natural, warm language, no corporate jargon and no em dashes. Always confirm the text with the
account owner before publishing.

**Emoji rule:** at most **1 emoji per post**. Never use 2 or more emojis in the same post
(counts for the whole post, not per line).

## Files

- `post.py`: creates, lists and deletes posts (`create-post`, `list-posts`, `delete-post`); with `--image` it uploads the image to WordPress and uses the URL.
- `auth.py`: runs the OAuth flow, exchanges for a long-lived token and writes token/user_id to `.env`.
- `.env.example`: credentials template. Copy it to `.env` and fill it in. The real `.env` **must not be committed**.
- `voice.md`: tone of voice guidelines.
- `requirements.txt`: dependency (`requests`).

## Setup

```powershell
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill it in. With a valid long-lived token (~60 days) in
`.env`, just use `post.py` directly.

## Usage

Publish text (limit 500 UTF-8 bytes):

```powershell
python post.py create-post --text "Test via Threads API"
```

Publish with an image by public URL:

```powershell
python post.py create-post --text "Post with image" --image-url "https://example.com/image.jpg"
```

Publish with a **local** image (auto-uploads to WordPress and uses the URL):

```powershell
python post.py create-post --text "Post with image" --image "C:\path\image.png"
```

`--image` uploads the file to a WordPress media library (REST API
`POST /wp-json/wp/v2/media` + Application Password via Basic Auth), takes the `source_url` and
passes it to Threads as `image_url`. Threads downloads the image to its own CDN when publishing,
so the post stays intact even if the image later leaves WordPress (no need to delete it, WP is
the host). Accepts png/jpg/jpeg/gif/webp. Use `--image` OR `--image-url`, never both.

List recent posts:

```powershell
python post.py list-posts
```

Delete a post (uses the `media_id` returned when publishing, or the `id` from `list-posts`):

```powershell
python post.py delete-post --post-id 1234567890123456
```

## Configure WordPress (one time, for `--image`)

Fill in `.env`:

| Key | Value |
|---|---|
| `WP_URL` | Site base URL, no trailing slash. Ex: `https://mysite.com` |
| `WP_USER` | your WordPress username (login) |
| `WP_APP_PASSWORD` | an **Application Password** (not your normal password) |

Generate the Application Password in **WP Admin > Users > Profile > Application Passwords**
(available in WordPress 5.6+, over HTTPS). You can paste it with or without spaces. The user
needs media upload permission (Author or above). If the REST API is blocked by a security
plugin, allow the `/wp-json/wp/v2/media` endpoint.

## Deleting posts (threads_delete permission)

The Threads API supports deleting the user's own posts:

- Endpoint: `DELETE https://graph.threads.net/v1.0/{media-id}?access_token=...`
- Requires the **`threads_delete`** permission (besides `threads_basic`).
- Limit: **100 deletes/day** per account.

If the token was issued without `threads_delete`, to enable delete:

1. Make sure `threads_delete` is in `THREADS_SCOPES` in `.env` (`threads_basic,threads_content_publish,threads_delete`).
2. Make sure the app on Meta for Developers has the `threads_delete` permission available/approved.
3. Run `python auth.py` again (see "Refresh token") to mint a token with the new scope.

Without re-authenticating, `delete-post` returns a permission error (the script warns about this in its output).

## Emoji and special characters (IMPORTANT)

To keep emojis from coming out broken (e.g. a literal `\U0001F4AA` in the post), **pass the
text from a file**, never via shell escaping:

```powershell
python post.py create-post --text "$(cat post.txt)"
```

`post.py` also has two automatic safeguards:

- **Auto-decode:** if the text arrives with a literal escape (`\U0001F4AA`, `\uXXXX`, `\xXX`),
  it converts it back to the real character before publishing.
- **Emoji fallback:** if the API rejects the post (or the text exceeds 500 bytes), it
  automatically retries with the emojis removed (accents are preserved) and warns on stderr.

## Refresh token (auth.py)

Threads OAuth **requires an HTTPS callback** (it does not accept `http://localhost`). To refresh:

1. Bring up an HTTPS tunnel to `127.0.0.1:3000`, for example:
   ```powershell
   ssh -o StrictHostKeyChecking=no -R 80:127.0.0.1:3000 nokey@localhost.run
   ```
2. Update the generated public URL in two places:
   - `THREADS_REDIRECT_URI` in `.env` (with the path `/auth/threads/callback`)
   - "Valid OAuth Redirect URIs" in the app panel at Meta for Developers > Threads > OAuth
3. Run:
   ```powershell
   python auth.py
   ```

The tunnel URL is temporary; if it expires, repeat the steps.

## Known gotchas

- `1349187`: insecure login blocked, the callback must be HTTPS.
- `1349245`: the test user did not accept the app invite.
- An app owned by a Business on Meta requires granting access via Business Manager.
- `localtunnel`/`loca.lt` was unstable (502/503). `localhost.run` over SSH worked.

## Security

Do not expose the contents of `.env` in answers, logs or commits. See [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). © 2026 Thales Gomes.
