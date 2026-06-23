# Threads Publisher

Publica, lista e deleta posts no Threads via API oficial da Meta (Graph API).

- Base: `https://graph.threads.net/v1.0`
- Produto: Threads API (Meta for Developers)

## Tom de voz

Antes de redigir qualquer post, **leia o `tom-voz.md`** desta pasta e siga aquelas diretrizes:
linguagem natural, calorosa, sem corporativês e sem travessão. Sempre confirme o texto com a
pessoa dona da conta antes de publicar.

**Regra de emoji:** no máximo **1 emoji por publicação**. Nunca usar 2 ou mais emojis na
mesma publicação (vale o post inteiro, não por linha).

## Arquivos

- `post.py`: cria, lista e deleta posts (`create-post`, `list-posts`, `delete-post`); com `--image` sobe a imagem no WordPress e usa a URL.
- `auth.py`: faz o OAuth, troca por token long-lived e grava token/user_id no `.env`.
- `.env.example`: modelo das credenciais. Copie para `.env` e preencha. O `.env` real **não deve ser commitado**.
- `tom-voz.md`: diretrizes de tom de voz.
- `requirements.txt`: dependência `requests`.

## Setup

```powershell
pip install -r requirements.txt
```

Copie o `.env.example` para `.env` e preencha. Com um token long-lived (validade ~60 dias /
5184000s) no `.env`, basta usar o `post.py` direto.

## Uso

Publicar texto (limite 500 bytes UTF-8):

```powershell
python post.py create-post --text "Teste via Threads API"
```

Publicar com imagem por URL pública:

```powershell
python post.py create-post --text "Post com imagem" --image-url "https://exemplo.com/imagem.jpg"
```

Publicar com imagem **local** (sobe sozinho no WordPress e usa a URL):

```powershell
python post.py create-post --text "Post com imagem" --image "C:\caminho\imagem.png"
```

O `--image` faz upload do arquivo na biblioteca de mídia de um WordPress (REST API
`POST /wp-json/wp/v2/media` + Application Password em Basic Auth), pega o `source_url` e passa
pro Threads como `image_url`. O Threads baixa a imagem pro CDN dele ao publicar, então o post
fica intacto mesmo que a imagem saia do WP depois (mas não precisa deletar, o WP é o host).
Aceita png/jpg/jpeg/gif/webp. Use `--image` OU `--image-url`, nunca os dois juntos.

Listar posts recentes:

```powershell
python post.py list-posts
```

Deletar um post (usa o `media_id` retornado ao publicar, ou o `id` do `list-posts`):

```powershell
python post.py delete-post --post-id 1234567890123456
```

## Configurar o WordPress (uma vez, para `--image`)

Preencha no `.env`:

| Chave | Valor |
|---|---|
| `WP_URL` | URL base do site, sem barra no fim. Ex: `https://meusite.com` |
| `WP_USER` | seu usuário (login) do WordPress |
| `WP_APP_PASSWORD` | uma **Application Password** (não a senha normal) |

A Application Password se gera em **WP Admin > Usuários > Perfil > Senhas de aplicativo**
(disponível no WordPress 5.6+, sob HTTPS). Pode colar com ou sem os espaços. O usuário precisa
ter permissão de upload de mídia (Autor ou acima). Se a REST API estiver bloqueada por plugin
de segurança, libere o endpoint `/wp-json/wp/v2/media`.

## Deletar posts (permissão threads_delete)

A Threads API suporta deletar posts do próprio usuário:

- Endpoint: `DELETE https://graph.threads.net/v1.0/{media-id}?access_token=...`
- Exige a permissão **`threads_delete`** (além de `threads_basic`).
- Limite: **100 deletes/dia** por conta.

Se o token foi emitido sem `threads_delete`, para habilitar o delete:

1. Garanta que `threads_delete` está em `THREADS_SCOPES` no `.env` (`threads_basic,threads_content_publish,threads_delete`).
2. Garanta que o app no Meta for Developers tem a permissão `threads_delete` disponível/aprovada.
3. Rode `python auth.py` de novo (ver seção "Renovar token") pra gerar um token com o novo escopo.

Sem reautenticar, o `delete-post` retorna erro de permissão (o script avisa isso no output).

## Emoji e caracteres especiais (IMPORTANTE)

Para evitar que o emoji saia quebrado (ex.: `\U0001F4AA` literal no post), **passe o texto
por arquivo**, nunca com escape de shell:

```powershell
python post.py create-post --text "$(cat post.txt)"
```

O `post.py` ainda tem duas proteções automáticas:

- **Auto-decode:** se o texto chegar com escape literal (`\U0001F4AA`, `\uXXXX`, `\xXX`),
  ele converte de volta pro caractere real antes de publicar.
- **Fallback sem emoji:** se a API recusar o post (ou o texto passar de 500 bytes), ele tenta
  de novo automaticamente removendo os emojis (acentos são preservados) e avisa no stderr.

## Renovar token (auth.py)

O OAuth do Threads **exige callback HTTPS** (não aceita `http://localhost`). Para renovar:

1. Suba um túnel HTTPS para `127.0.0.1:3000`, por exemplo:
   ```powershell
   ssh -o StrictHostKeyChecking=no -R 80:127.0.0.1:3000 nokey@localhost.run
   ```
2. Atualize a URL pública gerada em dois lugares:
   - `THREADS_REDIRECT_URI` no `.env` (com o path `/auth/threads/callback`)
   - "Valid OAuth Redirect URIs" no painel do app em Meta for Developers > Threads > OAuth
3. Rode:
   ```powershell
   python auth.py
   ```

A URL do túnel é temporária; se expirar, repita os passos.

## Gotchas conhecidos

- `1349187`: login não seguro bloqueado, o callback precisa ser HTTPS.
- `1349245`: o usuário de teste não aceitou o convite do app.
- App pertencente a Business no Meta exige atribuir acesso pelo Business Manager.
- `localtunnel`/`loca.lt` foi instável (502/503). `localhost.run` via SSH funcionou.

## Segurança

Não exponha o conteúdo do `.env` em respostas, logs ou commits. Veja [SECURITY.md](SECURITY.md).

## Licença

[MIT](LICENSE). © 2026 Thales Gomes.
