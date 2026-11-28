# 🍞 MEMO FINAL — GIGI Pães Artesanais (projeto encerrado nesta etapa)

**Data:** 28/11/2026 · **Responsáveis:** Milton Carlos Ribeiro & Camila Uchimura

---

## 1. O que foi entregue (tudo no ar e testado)

| Componente | Onde está | Status |
|---|---|---|
| Site/vitrine + pedidos + PIX | https://gigi-paes-artesanais.onrender.com | ✅ no ar (Render free, auto-deploy) |
| Banco de dados persistente | Turso `gigi-milton.aws-sa-east-1.turso.io` (São Paulo, free) | ✅ |
| Pagamento | PIX estático BR Code (sem gateway) — chave CPF, nome **MILTON CARLOS RIBEIRO**, cidade Santa Barbara | ✅ testado no ar |
| WhatsApp do pedido | `wa.me/5519982627086` com mensagem pronta + código do pedido | ✅ |
| Admin completo | `/admin` → Pedidos (status) · **Produtos (CRUD total: criar/editar/ordem/ativo/foto/excluir)** · Config (PIX/WhatsApp) | ✅ testado no ar |
| Página Nossa História | vó **Amélia (Melinha)** + mãe **Gizá (Gi)** | ✅ no ar |
| UptimeRobot | monitor `…/api/health` a cada 5 min → site nunca dorme | ✅ Up 100% |
| Perfil Instagram | @gigipaesartesanais — logo, bio com link, conta profissional, página FB vinculada, app GIGI Posts (ID 1490935666296774) | ✅ |
| Robô de posts | `automacao/gerar_post.py` gera arte 1080×1080 + legenda (rotação) — **funciona** | ✅ testado |
| Publicação automática | `publicar_instagram.py` — **falta só o token** (ver §4) | ⏸️ pausado |
| Manuais | `manuais/Manual_Plataforma_GIGI.pptx` (18 slides) · `Manual_Automatizador_Posts.pptx` (16 slides) | ✅ |
| Guias | `README.md`, `DEPLOY.md`, `DESLIGAR.md`, `automacao/COMO_FUNCIONA.md`, `automacao/perfil_pronto.md`, `docs/PESQUISA.md` | ✅ |
| Código | github.com/MiltonCarlosRibeiro/gigi-paes-artesanais (histórico limpo — sem chaves/senhas) | ✅ |

## 2. Identidade
Cores: creme `#FAF6EF`, verde `#234E36`, terracota `#B4432F`, dourado `#C9A227`. Fontes Fraunces + Outfit. Logo: espiga de trigo (`static/img/logo*.svg`). Copy: "feito à mão", "fornada às 6h", "só PIX" — **sem prometer "quentinho" na entrega**.

## 3. Segurança — OBRIGATÓRIO fazer
- [ ] Trocar senha do Gmail (`Mudar@123` vazou no chat) + **2FA** + gerar Senha de App se for usar notificação por e-mail
- [ ] Trocar `ADMIN_SENHA` no Render (hoje pode estar `mude-esta-senha`/`gigi123`)
- [ ] Chave PIX: CPF vazou no GitHub antes da limpeza — **opcional trocar por EVP** no banco
- [ ] Tokens/senhas nunca em chat/arquivos commitados (`.env` e `render-env.txt` são gitignored)
- [ ] Token do Turso revogado e recriado (o primeiro vazou no chat)

## 4. O que falta (única pendência grande): token do Instagram
App **GIGI Posts** já existe e tá válido. Falta só gerar o token:
1. developers.facebook.com/tools/explorer → app GIGI Posts → "Obter token de acesso do **usuário**"
2. Permissões: só `instagram_basic` + `instagram_content_publish` (pages_* dá erro nesse fluxo)
3. **Generate Instagram Access Token** → login @gigipaesartesanais → marcar **todas** as opções → permitir
4. `me?fields=id,name` → copia o id (`IG_USER_ID`)
5. Cola no `.env` local: `IG_USER_ID`, `IG_ACCESS_TOKEN` (dura 60 dias)
6. Roda: `python automacao/gerar_post.py && python automacao/publicar_instagram.py`

## 5. Rotina diária sugerida
- 6h: tira do freezer, finaliza no forno, atualiza estoque no `/admin` → Produtos
- 7h: `python automacao/gerar_post.py` (gera post) — publicar manual ou com token
- Manhã: `/admin` → Pedidos → confirma PIX → marca "pago"
- Entrega/retirada: Rua Vitória Giubina Scomparin, 45 — Santa Bárbara d'Oeste/SP — CEP 13455-697
- Pedidos até 22h → fornada das 6h de amanhã

## 6. Se for encerrar de vez
Siga **`DESLIGAR.md`** (Render → Turso → UptimeRobot → app Meta → página FB → Instagram → GitHub → trocar senhas).

---

**Contato do projeto:** gigipaesartesanais@gmail.com · WhatsApp 5519982627086
**Site:** https://gigi-paes-artesanais.onrender.com · **Admin:** …/admin
