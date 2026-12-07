"""Banco de legendas rotativas para os posts da GIGI.

O script escolhe uma por dia, rotacionando. Edite à vontade!
Variáveis: {nome} {preco} {peso} {link}
"""

LINK = "gigi-paes-artesanais.onrender.com"  # URL real do site no Render

LEGENDAS = [
    "Fornada das 6h saindo agora 🍞 {nome} a R$ {preco} ({peso}). Peça até 22h pelo link na bio — só aceitamos PIX, porque artesanal de verdade não paga taxa de app. {link}",
    "{nome} feito à mão por netos de italianos, com a receita da vó Amélia e da mãe Gizá. R$ {preco}. sai na fornada das 6h de amanhã — crocante por fora, macio por dentro! ⏰ {link}",
    "Crocante por fora, macio por dentro. Isso é {nome} da GIGI — R$ {preco} ({peso}). Pagamento só no PIX e pedido pelo link na bio: {link}",
    "Aquele cheirinho de padaria às 6h da manhã... é a fornada da GIGI saindo do forno. Hoje tem {nome} por R$ {preco}. Corre que o estoque da fornada é limitado! {link}",
    "Crustoli da vó Amélia, pão da casa, focaccia de alecrim... o que vai ser o seu de amanhã? Só PIX, só artesanal. {link}",
    "Feito à mão, com muito carinho (e um pouco da memória da vó Amélia). {nome} — R$ {preco}. Peça pelo link na bio {link}",
    "Sem app no meio, sem taxa escondida: aqui você paga no PIX direto pra quem amassa. Hoje na fornada: {nome} R$ {preco} ({peso}). {link}",
    "Pão de verdade não tem atalho: feito à mão, forno às 6h, entrega na sua porta com casca crocante. {nome} a R$ {preco} no link da bio. {link}",
]

HASHTAGS = """
#paoartesanal #padariaartesanal #paodeverdade #fornada #paodes6h #feitoamao #artesanal #semtaxa #pix #gigipaesartesanais #cascacrocante #comidadeverdade #bakery #homemadebread
"""


def preco_exibicao(produto: dict) -> float:
    """Preco que aparece no post/legenda: valor da bandeja quando vende em lote (ja com desconto)."""
    mult = int(produto.get("multiplo") or 1)
    preco = max(0.0, float(produto.get("preco") or 0) - float(produto.get("desconto") or 0))
    return round(preco * mult if mult > 1 else preco, 2)


def legenda_completa(indice: int, produto: dict) -> str:
    base = LEGENDAS[indice % len(LEGENDAS)]
    texto = base.format(
        nome=produto["nome"],
        preco=f"{preco_exibicao(produto):.2f}".replace(".", ","),
        peso=produto.get("peso", ""),
        link=LINK,
    )
    return texto + HASHTAGS
