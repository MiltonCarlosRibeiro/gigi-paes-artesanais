# 🧹 DESLIGAR.md — passo a passo pra encerrar tudo com segurança

Caso você decida não seguir com a loja, siga esta ordem (do mais sensível pro mais simples).
Nada disso cobra multa — tudo que criamos tem plano grátis.

---

## 1. Render (hospedagem do site) — nada fica no ar
1. render.com → seu serviço `gigi-paes-artesanais` → **Settings** → no fim da página → **Delete Web Service** → confirme.
2. O site sai do ar na hora (`gigi-paes-artesanais.onrender.com` deixa de responder).
3. Se tiver criado **projeto** vazio em volta, delete o projeto também (Projects → Settings → Delete).

## 2. Turso (banco de dados) — apaga os dados
1. turso.tech → org `milton` → banco `gigi` → **Settings** → **Delete Database** → confirme.
2. Antes de apagar, se quiser guardar os pedidos: rode `python scripts/testar_turso.py` (só lê) ou exporte via painel (Connect → copy data). Depois apaga.
3. Revogue os tokens: aba **Tokens** → revogue todos.

## 3. UptimeRobot (monitor)
1. uptimerobot.com → selecione o monitor "GIGI site vivo" → **Delete** (ícone lixeira).

## 4. Meta for Developers (app GIGI Posts)
1. developers.facebook.com/apps → abra **GIGI Posts** → **Settings → Basic** → no fim: **Delete App** → confirme.
2. Revogue os tokens: Graph API Explorer → Access Token Tool → revogue o token gerado.
3. Se quiser, em **Ações necessárias / permissões**, remova o acesso do app à sua conta.

## 5. Página do Facebook "GIGI Pães Artesanais"
1. facebook.com → abra a página → **Configurações da Página** → **Geral** → no fim: **Excluir página** (pode levar 14 dias pra concluir; se quiser, só remova você de administrador e arquive).

## 6. Instagram @gigipaesartesanais
1. App → Configurações → **Conta** → **Mudar para conta pessoal** (se quiser manter a conta só sua).
2. Ou excluir de vez: Configurações → **Central de contas** → **Informações pessoais** → **Desativar ou excluir** → Excluir conta.
3. Antes de excluir: baixe seus dados (Privacidade → Baixar dados) se quiser.

## 7. GitHub (repositório)
1. github.com/MiltonCarlosRibeiro/gigi-paes-artesanais → **Settings** → **Danger Zone** → **Delete this repository**.
2. O histórico já está limpo (sem chaves/senhas), mas apagar remove tudo.

## 8. Chaves e senhas (OBRIGATÓRIO)
1. **Chave PIX (CPF)**: se cadastrou só pra loja, pode remover em "Minhas chaves" no app do banco. Se usa o CPF em outros lugares, mantenha.
2. **Senha do Gmail** `gigipaesartesanais@gmail.com`: trocar + manter 2FA. Se for abandonar o e-mail, exclua a conta Google depois de migrar o que precisar.
3. **Tokens** (Turso, Meta): já revogados nos passos 2 e 4.
4. **Celular**: nada fica instalado — os scripts rodavam local, sem acesso a senhas.

## 9. Arquivos locais (opcional)
- A pasta `Gigi_paes_artesanal/gigi_app` pode ficar no seu PC como backup (o `.env` dentro tem suas chaves — se for apagar a pasta, apague o `.env` junto ou guarde em local seguro).

## ✅ Resumo da ordem
Render → Turso → UptimeRobot → App Meta → Página FB → Instagram → GitHub → trocar senhas/chaves

Qualquer dúvida na hora, volte aqui. Boa sorte com os pães! 🍞
