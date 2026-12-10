# 🚀 Deploy GRÁTIS no Render + Turso (banco persistente) — passo a passo

Tempo total: ~15 minutos. Custo: **R$ 0**.

---

## PASSO 1 — Banco de dados grátis (Turso) — 3 min

O plano grátis do Render apaga o disco a cada restart, então os pedidos têm que
ficar num banco externo. O Turso é um SQLite serverless com plano free (1 GB).

1. Acesse **https://turso.tech** → crie conta (pode entrar com a conta Google `gigipaesartesanais2@gmail.com`).
2. No painel, clique em **+ Create Database**:
   - Name: `gigi`
   - Group: default
3. Depois de criar, clique no banco → aba **Connect** → copie a **URL** (formato: `libsql://gigi-milton.aws-sa-east-1.turso.io` — banco `gigi`, org `milton`).
4. Vá na aba **Tokens** do banco (ou `turso db tokens create gigi` no CLI) → gere um token → copie.
5. Guarde esses 2 valores — você vai colar no Render no passo 3.
6. **Teste local antes de subir** (o token fica só no seu `.env`, que é gitignored):
   ```bash
   cd gigi_app
   # edite o .env e coloque TURSO_DATABASE_URL=libsql://gigi-milton.aws-sa-east-1.turso.io e TURSO_AUTH_TOKEN=...
   .venv\Scripts\python.exe scripts/testar_turso.py
   ```
   Se imprimir "✅ Conectado! Produtos no banco: 8", está tudo certo.

## PASSO 2 — Subir o código no GitHub — 3 min

No terminal (Git Bash), dentro da pasta `gigi_app`:

```bash
cd C:\Users\milto\Desktop\Gigi_paes_artesanal\gigi_app
git remote add origin https://github.com/SEU-USUARIO/gigi-paes-artesanais.git
git branch -M main
git push -u origin main
```

(Primeiro crie o repositório vazio em github.com → New repository → nome `gigi-paes-artesanais`, sem README.)

> O `.env` **não** vai pro GitHub (está no `.gitignore`) — suas chaves ficam só no seu computador e no Render.

## PASSO 3 — Criar o serviço no Render — 5 min

1. Acesse **https://render.com** → crie conta (pode ser com o GitHub).
2. **New +** → **Web Service** → conecte sua conta GitHub → selecione o repositório `gigi-paes-artesanais`.
3. Preencha:
   - **Name:** `gigi-paes-artesanais`
   - **Root Directory:** `gigi_app`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app:app --host 0.0.0.0 --port $PORT`
   - **Plan:** **Free**
4. Em **Environment** (aba Advanced/Environment), cole as variáveis do arquivo `render-env.txt`:
   - `PIX_CHAVE`, `PIX_NOME`, `PIX_CIDADE`, `WHATSAPP_NUMERO`, `EMAIL_CONTATO`
   - `ADMIN_SENHA` → **coloque uma senha forte agora**
   - `TURSO_DATABASE_URL` e `TURSO_AUTH_TOKEN` (do passo 1)
   - `SITE_URL` → deixe `https://gigi-paes-artesanais.onrender.com` (ajuste se o Render der outro nome)
5. Clique **Create Web Service**. O primeiro build leva 2–4 min.
6. Quando ficar "Live", sua URL é `https://gigi-paes-artesanais.onrender.com`.

## PASSO 4 — Testar no ar — 2 min

1. Abra a URL → vitrine carrega com os 8 pães.
2. Faça um **pedido de teste** (seu nome + seu WhatsApp) → aparece o QR Code PIX com sua chave.
3. Abra `/admin` → entre com a senha nova → veja o pedido teste → marque como pago.
4. Apague o pedido de teste se quiser (ou deixe como exemplo).

## PASSO 5 — Ajustar a SITE_URL real

Se o Render deu outro nome de URL, volte em **Environment**, edite `SITE_URL` e salve (redeploy automático).

## ⚠️ Observações do plano Free do Render

- O serviço **dorme após 15 min sem acesso** e acorda em ~30–60s na primeira visita (normal, grátis).
- Os **pedidos persistem** porque o banco está no Turso (não no disco do Render).
- Se o Render reiniciar, nada se perde.

## 🎯 Depois do deploy (próximos passos)

1. Coloque a URL real na **bio do Instagram** (`automacao/perfil_pronto.md`).
2. Gere o **token da Graph API** (slide 7 do `Manual_Automatizador_Posts.pptx`) e coloque `IG_USER_ID`/`IG_ACCESS_TOKEN`/`SITE_URL` no `.env` local → o robô posta sozinho.
3. (Opcional) Domínio próprio: registre `gigipaesartesanais.com.br` no Registro.br (~R$ 40/ano) e aponte pro Render em Settings → Custom Domains.
