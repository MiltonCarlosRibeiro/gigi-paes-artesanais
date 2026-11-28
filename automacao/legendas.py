"""Banco de legendas rotativas para os posts da GIGI.

O script escolhe uma por dia, rotacionando. Edite à vontade!
Variáveis: {nome} {preco} {peso} {link}
"""

LINK = "gigipaesartesanais.vercel.app"  # troque pela URL real depois do deploy

LEGENDAS = [
    "Fornada das 6h saindo agora 🍞 {nome} a R$ {preco} ({peso}). Peça até 22h pelo link na bio — só aceitamos PIX, porque artesanal de verdade não paga taxa de app. {link}",
    "{nome} feito à mão por Milton e Camila, com a receita de família italiana. R$ {preco}. sai quentinho na fornada das 6h de amanhã! ⏰ {link}",
    "Crocante por fora, macio por dentro. Isso é {nome} da GIGI — R$ {preco} ({peso}). Pagamento só no PIX e pedido pelo link na bio: {link}",
    "Aquele cheirinho de padaria às 6h da manhã... é a fornada da GIGI saindo do forno. Hoje tem {nome} por R$ {preco}. Corre que o estoque do freezer é limitado! {link}",
    "Crustoli da vó, pão de fermentação natural, focaccia de alecrim... o que vai ser o seu de amanhã? Só PIX, só artesanal. {link}",
    "Feito com fermentação natural de 24h e muito carinho (e um pouco da memória da nonna). {nome} — R$ {preco}. Peça pelo link na bio {link}",
    "Sem app no meio, sem taxa escondida: aqui você paga no PIX direto pra quem amassa. Hoje na fornada: {nome} R$ {preco} ({peso}). {link}",
    "Pão de verdade não tem atalho: 24h de levain, forno às 6h, entrega quentinha. {nome} a R$ {preco} no link da bio. {link}",
]

HASHTAGS = """
#paoartesanal #fermentacaonatural #padariaartesanal #paodeverdade #levain #fornada #paode6h #artesanal #semtaxa #pix #gigipaesartesanais #paoquente #comidadeverdade #bakery #homemadebread
"""


def legenda_completa(indice: int, produto: dict) -> str:
    base = LEGENDAS[indice % len(LEGENDAS)]
    texto = base.format(
        nome=produto["nome"],
        preco=f"{produto['preco']:.2f}".replace(".", ","),
        peso=produto.get("peso", ""),
        link=LINK,
    )
    return texto + HASHTAGS
