# Política de Segurança

Este projeto lida com credenciais de API (tokens OAuth, App Secret, App Password do WordPress).
Trate com cuidado.

## Boas práticas

- Nunca commite o arquivo `.env`. Só o `.env.example` (com placeholders) vai pro repositório.
- O `.gitignore` já ignora `.env`, `__pycache__/` e `*.pyc`.
- Se um token vazar, revogue/rotacione imediatamente no painel do provedor (Meta for Developers).
- Não cole o conteúdo do `.env` em issues, logs ou prints.

## Reportar uma vulnerabilidade

Se encontrar uma falha de segurança, **não abra uma issue pública**. Use os
[Security Advisories privados do GitHub](https://docs.github.com/code-security/security-advisories)
deste repositório (aba **Security > Report a vulnerability**). Resposta esperada em alguns dias.

## Escopo

Em escopo: o código deste repositório (`post.py`, `auth.py`). Fora de escopo: as APIs de
terceiros (Threads/Meta) e suas políticas.
