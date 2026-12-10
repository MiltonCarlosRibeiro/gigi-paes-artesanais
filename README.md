# 🍞 GIGI Pães Artesanais — vitrine + pedidos 100% PIX

Site leve em **Python (FastAPI)** para vender pães artesanais por encomenda,
com pagamento **somente via PIX** (QR Code estático BR Code, sem API de gateway),
página **Nossa História**, painel **admin** simples e **automação de posts** para Instagram.

Feito para rodar **grátis** no Render (ou similar) sem banco pago.

---

## ▶️ Rodar localmente (desenvolvimento)

```bash
cd gigi_app
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env           # edite: sua chave PIX e WhatsApp
python scripts/gerar_imagens.py  # gera as imagens placeholder da vitrine
python app.py                    # sobe em http://localhost:8000
```

Abra http://localhost:8000 — vitrine, história, checkout com PIX e admin em `/admin` (senha padrão `gigi123`, troque no `.env`).

## 🌐 Publicar GRÁTIS (Render + banco persistente Turso)

O plano grátis do Render apaga o disco a cada restart, então usamos o **Turso**
(SQLite serverless, plano free: 1 GB) como banco persistente. Tudo continua SQLite.

1. **Crie o banco no Turso (grátis):** [turso.tech](https://turso.tech) → crie conta → `turso db create gigi` →
   copie `TURSO_DATABASE_URL` (libsql://...) e gere um token (`turso db tokens create gigi`).
2. **Crie a conta no Render:** [render.com](https://render.com) → New **Web Service** → conecte seu repositório GitHub.
3. Configure:
   - Root Directory: `gigi_app`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
   - Environment (variáveis de ambiente): cole as do seu `.env` (`PIX_CHAVE`, `PIX_NOME`, `PIX_CIDADE`, `WHATSAPP_NUMERO`, `ADMIN_SENHA`, `SITE_URL=https://gigi-paes-artesanais.onrender.com`, `TURSO_DATABASE_URL`, `TURSO_AUTH_TOKEN`)
   - Plano **Free**.
4. **Ative o libsql** no `requirements.txt` (remova o `#` da linha `libsql-experimental`) e faça redeploy.
5. Acesse `https://gigi-paes-artesanais.onrender.com` — pronto. Admin em `/admin`.

> Alternativa ainda mais simples (disco persistente grátis): **PythonAnywhere** (plano free, 1 app web) — basta subir a pasta `gigi_app`, criar o web app com FastAPI/WSGI apontando para `app:app` e usar só o SQLite local (sem Turso).

## 💳 Como funciona o PIX (sem gateway)

O próprio servidor monta o payload **BR Code (EMV)** com CRC16 e gera o QR Code na hora
(`pix.py`) usando a sua chave PIX configurada. O cliente paga no app do banco dele e
confirma pelo WhatsApp com o código do pedido (ex: `GIGI-A3F9`). Você confere o pagamento
no seu banco e marca como **pago** no `/admin`.

## 🛒 Fluxo do cliente

`vitrine → carrinho (navegador) → checkout (nome/WhatsApp/endereço) → QR Code PIX → confirma no WhatsApp`

Regra da fornada (editável em `produtos.py`): pedidos até **22h** entram na fornada das **6h de amanhã**;
depois disso, na fornada seguinte.

## ✉️ E-mail da loja
`gigipaesartesanais2@gmail.com` aparece no rodapé do site (`EMAIL_CONTATO` no `.env`).
Opcional: pra receber **e-mail a cada pedido novo**, ative o 2FA no Google e gere uma **Senha de App**
em myaccount.google.com/apppasswords → coloque em `EMAIL_SMTP_USER`/`EMAIL_APP_PASSWORD` no `.env`.
**Nunca** use a senha de login do Gmail no projeto.

## 📸 Automação do Instagram

Veja `automacao/README_INSTAGRAM.md` — passo a passo para criar a conta profissional,
obter o token oficial da Meta (grátis) e postar todo dia rodando:

```bash
python automacao/gerar_post.py         # gera arte + legenda (rotaciona fotos_produtos/)
python automacao/publicar_instagram.py # publica via API oficial (ou use Meta Business Suite grátis)
```

⚠️ Não use automação com login/senha (instagrapi e similares): viola os Termos e dá banimento.

## 🗂️ Estrutura

```
gigi_app/
├── app.py                  # FastAPI: rotas, pedido, PIX, admin
├── db.py                   # SQLite local | Turso (produção) — mesma camada
├── pix.py                  # BR Code EMV + CRC16 + QR Code (offline)
├── produtos.py             # catálogo, estoque do freezer, regra do corte 22h
├── templates/              # vitrine, nossa história, checkout, acompanhar, admin
├── static/                 # css/js/img (logo SVG, fontes Fraunces+Outfit, GSAP/Lenis/Alpine)
├── fotos_produtos/         # 👈 coloque suas fotos reais aqui (nome = slug do produto)
├── automacao/              # gerar_post.py, publicar_instagram.py, legendas, guia
├── scripts/                # gerar imagens placeholder + logo PNG
└── data/                   # banco SQLite local + QRCodes dos pedidos
```

## 📘 Manuais em PowerPoint (na pasta `manuais/`)

- **Manual_Plataforma_GIGI.pptx** (17 slides) — como usar o site: vitrine, pedidos, PIX, admin, estoque, deploy grátis no Render, rotina diária.
- **Manual_Automatizador_Posts.pptx** (16 slides) — como usar o robô de posts: criar conta profissional, token da API oficial, gerar post diário, agendar às 7h, Meta Business Suite, solução de problemas.

Para regenerar os manuais (após editar textos): `pip install python-pptx` e `python scripts/gerar_manuais.py`

## 🎨 Identidade visual

Paleta **italiano claro**: creme `#FAF6EF`, tinta quente `#2B2118`, verde `#234E36`,
terracota `#B4432F`, dourado `#C9A227`. Tipografia **Fraunces** (display serif) + **Outfit**.
Logo em `static/img/logo.svg` / `logo-simbolo.svg`; gere PNG p/ Instagram com `python scripts/gerar_logo_png.py`.
