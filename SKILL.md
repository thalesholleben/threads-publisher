---
name: threads-publisher
description: Publica, lista e deleta posts no Threads via API oficial da Meta (Graph API). Use quando o usuário pedir para postar, publicar, listar ou apagar publicações no Threads, com texto ou imagem por URL. Inclui auth.py para renovar o token OAuth.
---

# Threads Publisher

Skill para publicar no Threads via API oficial da Meta usando o `post.py` desta pasta.
As credenciais ficam no `.env` ao lado dos scripts (copie o `.env.example` para `.env` e
preencha). Veja o [README.md](README.md) para detalhes de setup, troubleshooting e renovação
de token.

## Tom de voz (IMPORTANTE)

Antes de escrever qualquer post, leia o [tom-voz.md](tom-voz.md) desta pasta e siga aquelas
diretrizes: linguagem natural, calorosa, sem corporativês e sem travessão. Confirme o texto
final com a pessoa dona da conta antes de publicar.

**Regra de emoji:** no máximo **1 emoji por publicação**. Nunca usar 2 ou mais emojis na
mesma publicação (vale o post inteiro, não por linha).

## Pré-requisito (uma vez)

```powershell
pip install -r requirements.txt
```

Copie o `.env.example` para `.env` e preencha as credenciais. Com um token long-lived válido
(~60 dias) no `.env`, basta usar o `post.py` direto. Se o token expirar ou der erro de
autenticação, rode `python auth.py` (precisa de túnel HTTPS, ver README).

## Publicar texto

Com emoji/caracteres especiais, passe o texto por arquivo (nunca escape de shell tipo
`$'\U0001f4aa'`, que sai quebrado):

```powershell
python post.py create-post --text "$(cat post.txt)"
```

Sem emoji, pode passar inline normalmente:

```powershell
python post.py create-post --text "Texto do post"
```

Limite: 500 bytes UTF-8. O script auto-decodifica escapes literais e, se a API recusar,
republica sem emoji automaticamente.

## Publicar com imagem (URL pública)

```powershell
python post.py create-post --text "Post com imagem" --image-url "https://exemplo.com/imagem.jpg"
```

## Publicar com imagem local (sobe no WordPress automático)

O Threads só aceita imagem por URL pública. Com `--image` o script sobe o arquivo local na
biblioteca de mídia de um WordPress (via REST API + Application Password), pega o `source_url`
e usa como `image_url`. Não precisa deletar depois: o WP fica de host permanente.

```powershell
python post.py create-post --text "$(cat post.txt)" --image "C:\caminho\imagem.png"
```

Pré-requisito (uma vez): preencher no `.env` os campos `WP_URL`, `WP_USER` e `WP_APP_PASSWORD`.
A App Password se gera em **WP Admin > Usuários > Perfil > Senhas de aplicativo**. Use `--image`
OU `--image-url`, não os dois.

## Listar posts recentes

```powershell
python post.py list-posts
```

## Deletar post

Usa o `media_id` retornado ao publicar (ou o `id` do `list-posts`):

```powershell
python post.py delete-post --post-id 1234567890123456
```

Exige a permissão `threads_delete` no token. Se der erro de permissão, adicione
`threads_delete` em `THREADS_SCOPES` no `.env` e rode `python auth.py` de novo (ver README).
Limite: 100 deletes/dia por conta.

## Notas

- Sempre rode os comandos a partir da pasta da skill (os scripts leem o `.env` ao lado deles).
- Não exponha o conteúdo do `.env` em respostas nem em commits.
