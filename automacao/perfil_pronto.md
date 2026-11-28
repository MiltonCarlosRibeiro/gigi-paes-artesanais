# 📸 Perfil pronto para o @gigipaesartesanais

Todas as imagens estão em `automacao/out/perfil/` (gere com `python scripts/gerar_perfil_instagram.py`).

## 1) Foto de perfil (2 minutos no app)
Instagram → Perfil → **Editar perfil** → **Alterar foto do perfil** → escolha `perfil_instagram.png`.

## 2) Bio (copie e cole no campo "Bio")
```
🍞 Pães artesanais de fermentação natural
👨‍🍳 Milton & Camila — receita de família italiana
⏰ Fornada todo dia às 6h (pedidos até 22h)
💳 Pagamento SOMENTE via PIX — sem taxa de app
👇 Cardápio e pedidos no link abaixo
```
- **Nome de exibição:** `GIGI Pães Artesanais`
- **Link:** cole a URL do site depois do deploy (ex: `https://gigi-paes-artesanais.onrender.com`) — se ainda não tiver domínio, pode usar um Linktree grátis com o link do site + WhatsApp.
- **Categoria:** Padaria / Loja de alimentos

## 3) Destaques (criar na ordem, com as capas prontas)
| Destaque | Capa pronta | O que colocar dentro |
|---|---|---|
| 📋 Cardápio | `capa_cardapio.png` | Stories com foto de cada pão + preço (o robô gera essas fotos; ou prints do site) |
| 📖 Nossa História | `capa_nossa_historia.png` | Foto da vó/cozinha + texto da página Nossa História |
| 🛒 Como Pedir | `capa_como_pedir.png` | Passo a passo: 1) entra no link da bio 2) escolhe os pães 3) paga no PIX 4) confirma no WhatsApp |
| ⭐ Avaliações | `capa_avaliacoes.png` | Prints de mensagens de clientes satisfeitos |

## 4) Post fixado no topo
Publique `post_fixado_cardapio.png` e **fixe** no perfil (3 pontinhos → Fixar no perfil).

## 5) Automático (quando tiver o token da API oficial)
O script `automacao/tunar_perfil.py` atualiza a **bio via API oficial** com o token.
Rode: `python automacao/tunar_perfil.py` (precisa de IG_ACCESS_TOKEN com permissão `instagram_manage_profile` / `pages_show_list` + conta profissional vinculada).

> Lembrete: NUNCA use a senha da conta em scripts. O vínculo oficial é pelo token
> (developers.facebook.com → Graph API Explorer), que você gera uma vez e não expira como senha.
