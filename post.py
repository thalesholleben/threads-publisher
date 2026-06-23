#!/usr/bin/env python3
"""
Publica no Threads via API oficial.

Modos:
  create-post --text "..."                      post de texto
  create-post --text "..." --image-url URL      post com imagem remota (URL ja publica)
  create-post --text "..." --image PATH         sobe a imagem local no WordPress e posta
  list-posts                                    lista posts recentes do usuario
  delete-post --post-id ID                      apaga um post (requer permissao threads_delete)

Uso:
  python post.py create-post --text "Teste via API"
  python post.py create-post --text "Imagem" --image-url "https://exemplo.com/imagem.jpg"
  python post.py create-post --text "Imagem" --image "C:\\caminho\\imagem.png"
  python post.py list-posts
  python post.py delete-post --post-id 1234567890123456

Pre-requisito: rodar antes `python auth.py` para preencher token e user_id no .env.
Para delete: incluir threads_delete em THREADS_SCOPES no .env e reautenticar.
Para --image (upload no WordPress): preencher WP_URL, WP_USER e WP_APP_PASSWORD no .env.
Requer: requests (pip install -r requirements.txt)
"""
import argparse
import re
import sys
import time
from pathlib import Path

import requests

# Console do Windows e cp1252; forca UTF-8 pra nao quebrar ao imprimir emoji/acentos.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

API_BASE = "https://graph.threads.net/v1.0"


_ESCAPE_RE = re.compile(r"\\U[0-9a-fA-F]{8}|\\u[0-9a-fA-F]{4}|\\x[0-9a-fA-F]{2}")
_EMOJI_RE = re.compile(
    "["
    "\U0001F000-\U0001FAFF"   # emojis e pictogramas suplementares
    "\U00002600-\U000027BF"   # simbolos diversos e dingbats
    "\U00002B00-\U00002BFF"   # setas e simbolos
    "\U0001F1E6-\U0001F1FF"   # bandeiras (regional indicators)
    "\U0000FE00-\U0000FE0F"   # variation selectors
    "\U0000200D"              # zero width joiner
    "]+"
)


def decode_literal_escapes(text: str) -> str:
    """Se o shell passou um emoji como escape literal (ex: \\U0001F4AA), converte de
    volta pro caractere real, pra nao publicar o codigo cru no lugar do emoji."""
    def repl(match):
        token = match.group(0)
        try:
            return token.encode("ascii").decode("unicode_escape")
        except Exception:
            return token
    return _ESCAPE_RE.sub(repl, text)


def strip_emoji(text: str) -> str:
    """Remove emojis/simbolos (preserva acentos). Fallback quando a API recusa o post."""
    cleaned = _EMOJI_RE.sub("", text)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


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


def access_token(env: dict) -> str:
    token = env.get("THREADS_ACCESS_TOKEN")
    if not token:
        sys.exit("Falta THREADS_ACCESS_TOKEN no .env (rode auth.py primeiro).")
    return token


def user_id(env: dict) -> str:
    value = env.get("THREADS_USER_ID")
    if not value:
        sys.exit("Falta THREADS_USER_ID no .env (rode auth.py primeiro).")
    return value


def get_json(url: str, params: dict) -> dict:
    resp = requests.get(url, params=params, timeout=30)
    if resp.status_code >= 400:
        sys.exit(f"Erro {resp.status_code}: {resp.text}")
    return resp.json()


def post_form(url: str, data: dict) -> dict:
    resp = requests.post(url, data=data, timeout=60)
    if resp.status_code >= 400:
        sys.exit(f"Erro {resp.status_code}: {resp.text}")
    return resp.json()


_MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
}


def guess_media_type(path: Path) -> str:
    return _MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream")


def upload_to_wordpress(env: dict, file_path: str) -> str:
    """Sobe uma imagem local pra biblioteca de midia do WordPress (REST API + Application
    Password) e devolve a URL publica (source_url). Essa URL e usada como image_url no
    Threads, que baixa a imagem pro CDN dele na hora de publicar. Como o WP fica de host
    permanente, nao precisa deletar nada depois.

    Precisa no .env: WP_URL (ex: https://meusite.com), WP_USER, WP_APP_PASSWORD."""
    wp_url = (env.get("WP_URL") or "").rstrip("/")
    wp_user = env.get("WP_USER")
    wp_pass = env.get("WP_APP_PASSWORD")
    missing = [k for k, v in (("WP_URL", wp_url), ("WP_USER", wp_user), ("WP_APP_PASSWORD", wp_pass)) if not v]
    if missing:
        sys.exit("Faltam credenciais do WordPress no .env: " + ", ".join(missing))

    path = Path(file_path)
    if not path.exists():
        sys.exit(f"Imagem nao encontrada: {file_path}")

    endpoint = f"{wp_url}/wp-json/wp/v2/media"
    headers = {
        "Content-Disposition": f'attachment; filename="{path.name}"',
        "Content-Type": guess_media_type(path),
    }
    # Application Password vai como Basic Auth (o WP aceita com ou sem os espacos).
    resp = requests.post(
        endpoint,
        headers=headers,
        data=path.read_bytes(),
        auth=(wp_user, wp_pass),
        timeout=120,
    )
    if resp.status_code >= 400:
        hint = ""
        if resp.status_code in (401, 403):
            hint = ("\nDica: confira WP_USER e WP_APP_PASSWORD (Application Password, gerado em "
                    "Usuarios > Perfil > Senhas de aplicativo) e se a REST API nao esta bloqueada.")
        sys.exit(f"Erro {resp.status_code} ao subir no WordPress: {resp.text[:500]}{hint}")

    data = resp.json()
    source_url = data.get("source_url")
    if not source_url:
        sys.exit(f"Upload no WordPress sem source_url na resposta: {data}")
    print(f"Imagem hospedada no WordPress: {source_url} (media id {data.get('id')})")
    return source_url


def create_container(env: dict, text: str, image_url: str | None) -> str:
    text = decode_literal_escapes(text)
    if len(text.encode("utf-8")) > 500:
        # Emoji pesa varios bytes; tenta caber removendo emoji antes de desistir.
        stripped = strip_emoji(text)
        if stripped and len(stripped.encode("utf-8")) <= 500:
            print("Aviso: texto passou de 500 bytes; removendo emoji pra caber.", file=sys.stderr)
            text = stripped
        else:
            sys.exit("O texto excede 500 bytes UTF-8, que e o limite documentado do Threads.")

    def build(t: str) -> dict:
        p = {
            "media_type": "IMAGE" if image_url else "TEXT",
            "text": t,
            "access_token": access_token(env),
        }
        if image_url:
            p["image_url"] = image_url
        return p

    url = f"{API_BASE}/{user_id(env)}/threads"
    resp = requests.post(url, data=build(text), timeout=60)
    if resp.status_code >= 400:
        # Fallback: tenta de novo sem emoji pra nao falhar/sair quebrado.
        fallback = strip_emoji(text)
        if fallback and fallback != text:
            print(f"Aviso: erro {resp.status_code} ao criar container. Tentando sem emoji...", file=sys.stderr)
            resp = requests.post(url, data=build(fallback), timeout=60)
        if resp.status_code >= 400:
            sys.exit(f"Erro {resp.status_code}: {resp.text}")

    data = resp.json()
    container_id = data.get("id")
    if not container_id:
        sys.exit(f"Resposta inesperada ao criar container: {data}")
    return container_id


def publish_container(env: dict, creation_id: str) -> str:
    data = post_form(
        f"{API_BASE}/{user_id(env)}/threads_publish",
        {
            "creation_id": creation_id,
            "access_token": access_token(env),
        },
    )
    media_id = data.get("id")
    if not media_id:
        sys.exit(f"Resposta inesperada ao publicar container: {data}")
    return media_id


def list_posts(env: dict, limit: int = 10) -> list[dict]:
    data = get_json(
        f"{API_BASE}/{user_id(env)}/threads",
        {
            "fields": "id,media_type,text,permalink,timestamp,username",
            "limit": limit,
            "access_token": access_token(env),
        },
    )
    return data.get("data", [])


def create_post(env: dict, text: str, image_url: str | None, wait_seconds: int | None) -> None:
    container_id = create_container(env, text, image_url)
    if wait_seconds is None:
        wait_seconds = 30 if image_url else 0
    if wait_seconds > 0:
        print(f"Aguardando {wait_seconds}s para publicar o container...")
        time.sleep(wait_seconds)

    media_id = publish_container(env, container_id)
    print(f"Publicado. media_id={media_id}")

    posts = list_posts(env, limit=10)
    matched = next((post for post in posts if post.get('id') == media_id), None)
    if matched:
        print(f"Permalink: {matched.get('permalink', '(nao retornado)')}")
        print(f"Username: @{matched.get('username', '')}")
    else:
        print("Publicado, mas o post ainda nao apareceu na listagem recente.")


def delete_post(env: dict, post_id: str) -> None:
    """Apaga um post do usuario autenticado. Requer a permissao threads_delete no token."""
    resp = requests.delete(
        f"{API_BASE}/{post_id}",
        params={"access_token": access_token(env)},
        timeout=30,
    )
    if resp.status_code >= 400:
        hint = ""
        if resp.status_code in (400, 403) and "threads_delete" not in env.get("THREADS_SCOPES", ""):
            hint = ("\nDica: o token atual pode nao ter a permissao threads_delete. "
                    "Adicione threads_delete em THREADS_SCOPES no .env e rode auth.py de novo.")
        sys.exit(f"Erro {resp.status_code}: {resp.text}{hint}")
    data = resp.json()
    print(f"Deletado={data.get('success')} id={data.get('deleted_id', post_id)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Threads API")
    sub = parser.add_subparsers(dest="mode", required=True)

    p_create = sub.add_parser("create-post")
    p_create.add_argument("--text", required=True)
    p_create.add_argument("--image-url", default=None, help="URL publica de uma imagem ja hospedada")
    p_create.add_argument("--image", default=None, help="caminho de imagem local (sobe no WordPress e usa a URL)")
    p_create.add_argument("--wait-seconds", type=int, default=None, help="espera antes do publish")

    p_list = sub.add_parser("list-posts")
    p_list.add_argument("--limit", type=int, default=10)

    p_delete = sub.add_parser("delete-post")
    p_delete.add_argument("--post-id", required=True, help="media id do post (o media_id retornado ao publicar)")

    args = parser.parse_args()
    env = load_env(Path(__file__).resolve().parent / ".env")

    if args.mode == "create-post":
        if args.image and args.image_url:
            sys.exit("Use --image (arquivo local) OU --image-url (URL pronta), nao os dois.")
        image_url = args.image_url
        if args.image:
            image_url = upload_to_wordpress(env, args.image)
        create_post(env, args.text, image_url, args.wait_seconds)
    elif args.mode == "list-posts":
        for post in list_posts(env, limit=args.limit):
            print(f"{post.get('id')} | {post.get('media_type')} | {post.get('timestamp')} | {post.get('permalink')}")
            if post.get("text"):
                print(post["text"])
                print()
    elif args.mode == "delete-post":
        delete_post(env, args.post_id)


if __name__ == "__main__":
    main()
