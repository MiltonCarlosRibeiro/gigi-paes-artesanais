# 🤖 COMO_FUNCIONA.md — o automatizador de posts do Instagram da GIGI

> Status atual: **a parte de GERAR arte + legenda funciona 100%** (testado).
> Falta só o **token da Meta** pra publicar automático — passo a passo no fim deste arquivo.

## Painel admin (mais fácil): /admin/posts

- O botão **✨ Criar e postar agora** **cria e já publica** no Instagram na hora
  (gera arte + legenda e chama a API da Meta — não precisa baixar arquivo nenhum).
- Os **horários salvos** também criam e postam sozinhos: no Render o
  `.github/workflows/post-instagram.yml` chama o endpoint a cada 15 min; localmente,
  agende `automacao\postar_agendado.bat` no Agendador de Tarefas a cada 15 min
  (ele usa a mesma lógica: `automacao/postar_agendado.py`).
- A rotação **não repete o último postado** (lê o histórico salvo no banco) e, após
  cada publicação, os arquivos dos posts antigos são apagados automaticamente —
  o histórico dos últimos 20 posts fica no banco e aparece no painel.

## O que o robô faz (todo dia, 1 comando)

```
python automacao/gerar_post.py          → gera a arte + legenda do dia
python automacao/publicar_instagram.py  → publica no Instagram via API oficial (se tiver token)
```

### 1. `gerar_post.py` — gera o post
- Pega o **próximo produto da rotação** (salva o índice no banco — nunca repete na sequência)
- Usa a **foto real** de `fotos_produtos/{slug}.jpg` se existir; senão, o card placeholder de `static/img/produtos/{slug}.jpg`
- Compõe um card **1080×1080**: foto com borda arredondada, faixa verde embaixo com nome + preço, selo "100% ARTESANAL", texto "Peça pelo link na bio · SÓ PIX", logo
- Escolhe uma **legenda** de `automacao/legendas.py` (8 textos rotativos com nome/preço/link + hashtags)
- Salva em:
  - `automacao/out/post_hoje.jpg` (e `post_YYYYMMDD.jpg`)
  - `automacao/out/legenda_hoje.txt`
  - `static/img/posts/post_hoje.jpg` (pra ficar acessível pela URL pública do site — a API da Meta exige URL pública da imagem)

### 2. `publicar_instagram.py` — publica (precisa do token)
- Lê `IG_USER_ID` + `IG_ACCESS_TOKEN` + `SITE_URL` do `.env`
- Envia a imagem pela URL pública (`{SITE_URL}/static/img/posts/post_hoje.jpg`) pra API da Meta (Graph API): cria o "media container" → espera processar → publica com a legenda
- Se não tiver token configurado, ele só mostra onde estão os arquivos prontos (postar manual)

### 3. `tunar_perfil.py` — atualiza a bio via API (precisa do token)

## ⚠️ Regra de ouro
Nunca use automação com **login e senha** (instagrapi etc.) — viola os Termos e a conta é banida. O vínculo oficial é pelo **token da Graph API**.

## Como retomar o token (quando quiser) — ~10 min
1. App **GIGI Posts** já existe em developers.facebook.com/apps (ID `1490935666296774`), caso de uso "Gerenciar mensagens e conteúdo no Instagram" ✅
2. Graph API Explorer (developers.facebook.com/tools/explorer) → app GIGI Posts → dropdown "Obter token" → **"Obter token de acesso do usuário"**
3. Clica **Generate Instagram Access Token** → login @gigipaesartesanais → na tela de consentimento **marca todas as opções** → permitir
   - Se pedir permissão antes no Explorer: no dropdown "Adicionar uma permissão" adiciona `instagram_basic` e `instagram_content_publish` (só essas — `pages_*` dá erro nesse fluxo)
4. Token gerado → copia (dura 60 dias; renova no Access Token Tool)
5. Query `me?fields=id,name` → Enviar → copia o `id` = **IG_USER_ID**
6. Cola no `.env` local (NUNCA no chat):
   ```
   IG_USER_ID=<id>
   IG_ACCESS_TOKEN=<token>
   SITE_URL=https://gigi-paes-artesanais.onrender.com
   ```
7. Testa: `python automacao/gerar_post.py && python automacao/publicar_instagram.py`

## Agendar automático (depois do token)
- **Windows**: Agendador de Tarefas → tarefa diária 07:00 → programa `.venv\Scripts\python.exe` → argumentos `automacao\gerar_post.py` (e outra ação com `publicar_instagram.py`) → "Iniciar em" = pasta `gigi_app`
- **Linux/Mac (cron)**: `0 7 * * * cd /caminho/gigi_app && python automacao/gerar_post.py && python automacao/publicar_instagram.py`

## Sem token: agendar grátis no Meta Business Suite
business.facebook.com → conecta a Página + Instagram profissional → Criador de conteúdo → anexa `post_hoje.jpg` → cola `legenda_hoje.txt` → **Agendar**. 100% oficial e grátis.

## Arquivos importantes
| Arquivo | O que é |
|---|---|
| `automacao/gerar_post.py` | gera arte + legenda do dia (rotação) |
| `automacao/publicar_instagram.py` | publica via API oficial |
| `automacao/legendas.py` | banco de legendas (edite à vontade) |
| `automacao/tunar_perfil.py` | atualiza a bio via API |
| `automacao/perfil_pronto.md` | bio + artes do perfil prontas |
| `fotos_produtos/` | fotos reais (nome = slug do produto) |
| `scripts/gerar_perfil_instagram.py` | gera logo de perfil + capas de destaque |
| `manuais/Manual_Automatizador_Posts.pptx` | manual visual completo |
