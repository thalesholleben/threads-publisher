#!/usr/bin/env python3
"""
OAuth 2.0 do Threads API com callback local.

Fluxo:
  1. abre o navegador na tela de consentimento do Threads;
  2. captura o ?code= em um servidor local no REDIRECT_URI;
  3. troca o code por access token short-lived;
  4. tenta trocar por token long-lived;
  5. busca o perfil via /me;
  6. grava token e user_id no .env.

Pre-requisitos no .env:
  THREADS_APP_ID
  THREADS_APP_SECRET
  THREADS_REDIRECT_URI

Uso:
  python auth.py
"""
import secrets
import sys
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import requests

ENV_PATH = Path(__file__).resolve().parent / ".env"
AUTH_URL = "https://threads.net/oauth/authorize"
TOKEN_URL = "https://graph.threads.net/oauth/access_token"
EXCHANGE_URL = "https://graph.threads.net/access_token"
ME_URL = "https://graph.threads.net/v1.0/me"


def load_env(path: Path) -> dict:
    env = {}
    if path.exists():
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            env[key.strip()] = value.strip()
    return env


def update_env(path: Path, updates: dict) -> None:
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    remaining = dict(updates)
    out = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in remaining:
                out.append(f"{key}={remaining.pop(key)}")
                continue
        out.append(line)
    for key, value in remaining.items():
        out.append(f"{key}={value}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


class CallbackHandler(BaseHTTPRequestHandler):
    code = None
    state = None
    error = None

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        CallbackHandler.code = (params.get("code") or [None])[0]
        CallbackHandler.state = (params.get("state") or [None])[0]
        CallbackHandler.error = (params.get("error_description") or params.get("error") or [None])[0]

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        message = "Erro: " + CallbackHandler.error if CallbackHandler.error else "Autenticado. Pode fechar esta aba."
        self.wfile.write(f"<html><body><h2>{message}</h2></body></html>".encode("utf-8"))

    def log_message(self, *args):
        pass


def fetch_me(access_token: str) -> dict:
    for fields in ("id,username,name", "id,username"):
        resp = requests.get(
            ME_URL,
            params={"fields": fields, "access_token": access_token},
            timeout=30,
        )
        if resp.status_code < 400:
            return resp.json()
    sys.exit(f"Erro ao consultar /me: {resp.status_code} {resp.text}")


def main() -> None:
    env = load_env(ENV_PATH)
    app_id = env.get("THREADS_APP_ID")
    app_secret = env.get("THREADS_APP_SECRET")
    redirect_uri = env.get("THREADS_REDIRECT_URI")
    scopes = env.get("THREADS_SCOPES", "threads_basic,threads_content_publish")
    if not app_id or not app_secret or not redirect_uri:
        sys.exit("Faltam THREADS_APP_ID, THREADS_APP_SECRET ou THREADS_REDIRECT_URI no .env")

    parsed = urllib.parse.urlparse(redirect_uri)
    public_host = parsed.hostname or "localhost"
    public_port = parsed.port
    if public_host in {"localhost", "127.0.0.1", "::1"}:
        bind_host = public_host
        if public_port:
            bind_port = public_port
        elif parsed.scheme == "https":
            bind_port = 443
        else:
            bind_port = 80
    else:
        bind_host = env.get("THREADS_CALLBACK_BIND_HOST", "127.0.0.1")
        bind_port = int(env.get("THREADS_CALLBACK_BIND_PORT", "3000"))
    state = secrets.token_urlsafe(16)

    auth_url = AUTH_URL + "?" + urllib.parse.urlencode(
        {
            "client_id": app_id,
            "redirect_uri": redirect_uri,
            "scope": scopes,
            "response_type": "code",
            "state": state,
        }
    )

    print("Abrindo o navegador para autorizar...")
    print("Se nao abrir, acesse manualmente:\n" + auth_url + "\n")
    webbrowser.open(auth_url)

    server = HTTPServer((bind_host, bind_port), CallbackHandler)
    print(f"Aguardando callback publico em {redirect_uri} ...")
    print(f"Listener local em http://{bind_host}:{bind_port}{parsed.path or '/'}")
    while CallbackHandler.code is None and CallbackHandler.error is None:
        server.handle_request()

    if CallbackHandler.error:
        sys.exit("Erro na autorizacao: " + CallbackHandler.error)
    if CallbackHandler.state != state:
        sys.exit("State divergente (possivel CSRF). Abortado.")

    token_resp = requests.post(
        TOKEN_URL,
        data={
            "client_id": app_id,
            "client_secret": app_secret,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
            "code": CallbackHandler.code,
        },
        timeout=30,
    )
    if token_resp.status_code >= 400:
        sys.exit(f"Erro {token_resp.status_code} ao trocar code: {token_resp.text}")

    token_data = token_resp.json()
    short_token = token_data["access_token"]
    access_token = short_token
    token_kind = "short_lived"
    expires_in = token_data.get("expires_in", "")

    exchange_resp = requests.get(
        EXCHANGE_URL,
        params={
            "grant_type": "th_exchange_token",
            "client_secret": app_secret,
            "access_token": short_token,
        },
        timeout=30,
    )
    if exchange_resp.status_code < 400:
        exchange_data = exchange_resp.json()
        access_token = exchange_data["access_token"]
        token_kind = "long_lived"
        expires_in = exchange_data.get("expires_in", expires_in)
        print("Token long-lived obtido com sucesso.")
    else:
        print("Aviso: nao foi possivel trocar por token long-lived.")
        print(f"Continuando com token short-lived: {exchange_resp.status_code} {exchange_resp.text}")

    me = fetch_me(access_token)
    user_id = me.get("id", "")
    username = me.get("username", "")
    if not user_id:
        sys.exit("A resposta de /me nao retornou id.")

    update_env(
        ENV_PATH,
        {
            "THREADS_ACCESS_TOKEN": access_token,
            "THREADS_USER_ID": user_id,
            "THREADS_USERNAME": username,
            "THREADS_TOKEN_KIND": token_kind,
            "THREADS_TOKEN_EXPIRES_IN": str(expires_in),
        },
    )

    print("OK. Token e user_id gravados no .env.")
    print(f"USER_ID={user_id}")
    if username:
        print(f"USERNAME=@{username}")


if __name__ == "__main__":
    main()
