# 🔍 Deep search — referências usadas no projeto

## Cardápio digital / modelo de negócio (PT-BR)
- Cardápio digital: 7 opções com plano grátis (Goomer até 30 pedidos/mês grátis, Consumer grátis até 200 pedidos) — https://nacao.digital/blog/cardapio-digital/
- Consumer (link que você enviou) — cardápio digital grátis sem taxa por pedido, integração WhatsApp — https://consumer.com.br/cardapio-digital
- Cardápio digital com pagamento no próprio fluxo (link/QR → pedido → PIX) — https://brendi.com.br/blog/cardapio-digital-pagamento-2026/
- Cardápio digital para WhatsApp (Anota AI) — pedido fecha direto no WhatsApp com pagamento — https://anota.ai/blog/cardapio-digital-no-whatsapp/
- Proyectos open source de cardápio para padaria em Vercel/Next (vitrine → pedido → código de 5 letras → "Pago" quando cai o PIX) — https://github.com/Vitor776123/Modelo-padaria- e https://github.com/lucasalbuquerque09/loukasnexus-cardapio-online

## PIX estático (copia e cola) sem gateway — 100% offline
- Estrutura do payload EMV/BR Code (TLV + CRC16) — https://www.tabnews.com.br/usrbinenv/entendendo-o-payload-do-pix-copia-e-cola-e-gerando-um-qr-code-e
- Validador/gerador BR Code (manual BC v2.10) — https://brazilian-utils.com.br/pt-br/utils/pix-payload/
- Implementação do zero em Python — https://github.com/fbguimaraes/pix-por-dentro
- (nosso `pix.py` implementa isso: TLV + CRC16-CCITT, sem nenhuma API)

## Instagram — automação oficial (login/senha = banimento)
- Content Publishing oficial (conta profissional) — https://developers.facebook.com/docs/instagram-platform/content-publishing/
- Graph API 2026: criar media container com URL pública → publicar — https://www.upload-post.com/instagram-api/
- Agendamento grátis oficial: Meta Business Suite (studio.facebook.com); Buffer/Later pagos — estudo Buffer: 3–5 posts/semana dobra crescimento — https://creatorflow.so/blog/how-to-schedule-instagram-posts/

## Deploy grátis
- Render free tier (Python/FastAPI): spin down após 15 min ocioso; disco efêmero → usar Turso (SQLite serverless, free 1 GB) p/ persistência — https://render.com/docs/free e https://render.com/hosting/fastapi
- Alternativa com disco persistente grátis: PythonAnywhere (1 web app free)

## Design / branding (padaria artesanal, 2025–2026)
- Padrões: tons quentes creme, serif display grande, foto grande, scroll suave, Luxo rústico — https://colorlib.com/wp/bakery-websites-design/ e Awwwards (ex: Bernice Bakery) — https://www.awwwards.com/sites/bernice-bakery
- Branding padaria artesanal (cores naturais: creme, verde escuro, terracota, dourado) — http://massamadreblog.com.br/know-how/manual-de-identidade-um-guia-de-branding-para-sua-padaria/
- Checkout de alta conversão: menos campos (nome, WhatsApp, endereço), 1 página, pagamento PIX — https://herospark.com/guias/checkout-que-converte e https://www.oficinamartech.com/blog/checkout-em-uma-pagina-como-reduzir-friccao-sem-perder-dados
