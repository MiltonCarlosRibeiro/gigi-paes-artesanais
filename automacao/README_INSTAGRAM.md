# 📸 Automação de posts no Instagram — GIGI Pães Artesanais

## ⚠️ Antes de tudo: o jeito certo (e grátis) de automatizar

**NÃO use automação com login e senha** (bibliotecas como `instagrapi`, scripts de navegador
automatizado etc.). Isso **viola os Termos de Uso do Instagram** e a Meta bloqueia/bane a conta —
perdendo seguidores e histórico. Já vi loja perder a conta inteira assim.

Os **2 caminhos oficiais e gratuitos**:

| Caminho | O que faz | Melhor para |
|---|---|---|
| **A. API oficial (este projeto)** | `gerar_post.py` cria a arte + legenda; `publicar_instagram.py` posta via Graph API | postar todo dia rodando 1 comando, sem tocar no celular |
| **B. Meta Business Suite (grátis)** | agenda os posts em studio.facebook.com | agendar a semana inteira de uma vez |

Aqui embaixo está o passo a passo dos dois. O nosso script já entrega a **arte pronta + legenda pronta**,
então mesmo no caminho B você só anexa o arquivo e cola o texto.

---

## 1️⃣ A conta já existe: @gigipaesartesanais

Conta: **https://www.instagram.com/gigi_paes_artesanais/**

⚠️ **Segurança:** se a senha da conta foi compartilhada em algum lugar (chat, email, planilha),
**troque a senha agora e ative o 2FA**. Nunca coloque a senha em scripts ou no `.env` —
a automação oficial usa **token da API**, não senha.

### Tunando o perfil (tudo pronto, só aplicar):
1. Rode `python scripts/gerar_perfil_instagram.py` → gera em `automacao/out/perfil/`:
   - `perfil_instagram.png` (foto de perfil 1080×1080)
   - 4 capas de destaque (Cardápio, Nossa História, Como Pedir, Avaliações)
   - `post_fixado_cardapio.png` (post para fixar no topo)
2. Aplique no app: Editar perfil → foto; bio pronta em `automacao/perfil_pronto.md`; crie os 4 destaques com as capas.
3. Com o token da API, `python automacao/tunar_perfil.py` atualiza a bio sozinha.

Bio sugerida (também em `perfil_pronto.md`, pronta pra copiar):

```
🍞 Pães artesanais de fermentação natural
👨‍🍳 Milton & Camila — receita de família italiana
⏰ Fornada todos os dias às 6h
💳 Pagamento SOMENTE via PIX (sem taxa de app)
👇 Faça seu pedido no link abaixo
```

4. Destaques sugeridos: `Cardápio`, `Nossa História`, `Como Pedir`, `Avaliações`.

## 2️⃣ Converter para conta PROFISSIONAL (obrigatório para a API — é grátis)

Instagram → Configurações → Conta → **"Mudar para conta profissional"** → escolha **"Empresa"** → categoria "Padaria".

## 3️⃣ Conectar a uma Página do Facebook (grátis)

A API oficial exige uma Página do Facebook vinculada:
1. Crie uma página no Facebook: facebook.com/pages/create → nome **"GIGI Pães Artesanais"**.
2. No Instagram: Configurações → Conta → **Página vinculada** → selecione a página criada.

## 4️⃣ Obter o token de acesso (Graph API)

1. Acesse [developers.facebook.com](https://developers.facebook.com) → **Meus Apps** → **Criar App** → tipo **"Negócios"** (ou "Outro") → nome "GIGI Posts".
2. Adicione o produto **Instagram Graph API** (ou "Instagram" → "Instagram API with Instagram Login" conforme o fluxo atual).
3. Em **Graph API Explorer** (developers.facebook.com/tools/explorer):
   - selecione seu app;
   - em "Permissões do usuário" adicione: `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`;
   - gere o **token de acesso de usuário** e troque por um **token de longa duração (60 dias)**: clique em "i" ao lado do token → "Open in Access Token Tool" → **Generate Access Token** (válido por 60 dias; renove a cada 2 meses ou use token de Página, que não expira da mesma forma).
4. Pegue o **ID da conta profissional**: no Graph API Explorer rode `GET /me/accounts` → ache a página → depois `GET /{page-id}?fields=instagram_business_account` → anote o `id` (esse é o `IG_USER_ID`).
5. Coloque no `.env` do projeto:

```
IG_USER_ID=17841xxxxxxxxxx
IG_ACCESS_TOKEN=EAAGxxxxxxxxxxxx
SITE_URL=https://seu-site.onrender.com
```

> Dica: para não expirar, use o **token de acesso da Página** (Page Access Token) com `instagram_content_publish` — tokens de página não expiram enquanto a página estiver ativa.

## 5️⃣ Rodar a automação todos os dias

Depois do deploy do site (Render), rode na sua máquina (ou agende no Windows):

```bash
cd gigi_app
python automacao/gerar_post.py        # gera arte 1080x1080 + legenda rotacionando as fotos
python automacao/publicar_instagram.py # posta via API oficial
```

### Agendar automático no Windows (Tarefa Agendada, 1x/dia às 7h)

1. Abra o **Agendador de Tarefas** → Criar tarefa → nome "GIGI Post Diário".
2. Gatilho: **Diariamente às 07:00**.
3. Ação: Iniciar programa:
   - Programa: `C:\Users\SEU_USUARIO\AppData\Local\Python\pythoncore-3.13-64\python.exe` (ajuste o seu)
   - Argumentos: `automacao\gerar_post.py` e depois outra ação com `automacao\publicar_instagram.py`
   - Iniciar em: `C:\Users\milto\Desktop\Gigi_paes_artesanal\gigi_app`

### Agendar no Linux/Mac (cron)

```bash
crontab -e
# post todo dia às 7h
0 7 * * * cd /caminho/gigi_app && python automacao/gerar_post.py && python automacao/publicar_instagram.py
```

## 6️⃣ Colocar as fotos reais

Jogue as fotos dos pães em `fotos_produtos/` com o nome do slug do produto:
`pao-fermentacao-natural.jpg`, `ciabatta.jpg`, `focaccia.jpg`, `pao-italiano-da-vovo.jpg`, `crustoli.jpg`, `pao-de-alho.jpg`, `brioche.jpg`, `cesta-gigi.jpg` e `hero.jpg`.
O site e os posts passam a usar elas automaticamente (rotação em ordem).

## 7️⃣ Caminho B — agendar grátis no Meta Business Suite (sem código)

1. Acesse [business.facebook.com](https://business.facebook.com) (Meta Business Suite) com a conta da Página.
2. Conecte o Instagram profissional.
3. **Criador de conteúdo → Criar publicação** → anexe `automacao/out/post_hoje.jpg` → cole `legenda_hoje.txt` → **Agendar** (escolha data/hora).
4. Pronto: a semana inteira agendada em minutos, 100% oficial e grátis.
