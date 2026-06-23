# AGENTS.md

Guia operacional para qualquer agente de código trabalhar neste repositório. Curto e estável.

## O que é

CLI em Python que publica, lista e deleta posts no Threads via API oficial da Meta (Graph API).
Um único script (`post.py`) com subcomandos, mais um utilitário de OAuth (`auth.py`).

## Estrutura

- `post.py`: entrypoint. Subcomandos `create-post`, `list-posts`, `delete-post`. Com `--image` sobe a imagem num WordPress e usa a URL.
- `auth.py`: fluxo OAuth, troca por token long-lived e grava token/user_id no `.env`.
- `.env.example`: modelo de credenciais. Copiar para `.env` e preencher. O `.env` real nunca é commitado.
- `tom-voz.md`: diretrizes de tom de voz para redigir os posts.
- `SKILL.md`: manifesto da skill (uso por agentes).
- `requirements.txt`: dependência (`requests`).

## Setup e execução

```
pip install -r requirements.txt
cp .env.example .env   # preencher credenciais
python post.py create-post --text "..."
```

## Regras (não quebrar)

- Nunca commitar `.env`, tokens, secrets ou App Passwords. Só `.env.example` com placeholders.
- Não imprimir o conteúdo do `.env` em logs nem em saídas.
- Texto dos posts segue `tom-voz.md`: sem travessão, no máximo 1 emoji por publicação.
- Não adicionar dependências pesadas; o projeto usa só `requests`.

## Validação

- `python -m py_compile post.py auth.py` para checar sintaxe.
- Testar com uma conta de teste antes de publicar de verdade.
