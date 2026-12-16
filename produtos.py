"""Catalogo da GIGI Pães Artesanais + configuracoes padrao.

A logica de "fornada do dia" vem do modelo operacional do Milton:
os paes ficam no freezer (pre-assados) e sao finalizados as 6h.
Pedidos ate 22h entram na fornada de amanha; depois disso, de depois de amanha.
"""

HORA_CORTE = 22          # pedidos ate 22h -> fornada de amanha as 6h
HORA_FORNADA = "6h"

PRODUTOS = [
    {
        "slug": "pao-fermentacao-natural",
        "nome": "Pão Artesanal da Casa (Mini)",
        "descricao": "Massa sovada à mão e assada às 6h. Casca crocante, miolo macio e sabor de padaria de verdade.",
        "preco": 4.50, "peso": "40g", "tag": "Mais vendido", "estoque": 40, "ordem": 1,
    },
    {
        "slug": "pao-italiano-da-vovo",
        "nome": "Pão Italiano da Vó Amélia",
        "descricao": "A receita da vó Amélia (vó Mélia), passada de geração em geração: massa macia, casca dourada e cheiro de padaria.",
        "preco": 12.00, "peso": "450g", "tag": "Receita de família", "estoque": 20, "ordem": 2,
    },
    {
        "slug": "crustoli",
        "nome": "Crustoli da Vó",
        "descricao": "Massa frita dourada, polvilhada com açúcar e canela. A receita da vó Amélia (vó Mélia), do jeitinho dela. Venda mínima: embalagem com 8 und.",
        "preco": 1.80, "peso": "0,015g bandeja de 8 und ≈ 0,120g", "tag": "Embalagem com 8 un · R$ 1,80/un (ilustrativo)", "estoque": 80, "ordem": 3, "multiplo": 8,
    },
    {
        "slug": "rosca-hungara",
        "nome": "Rosca Húngara",
        "descricao": "Rosca doce macia, com toque de baunilha e raspas de limão. Feita à mão, como a receita húngara da família.",
        "preco": 6.00, "peso": "60g bandeja com 6 und ≈ 360g", "tag": "Bandeja com 6 un", "estoque": 40, "ordem": 4, "multiplo": 6,
    },
    {
        # card economico: copia da rosca hungara em bandeja de 2 un (2 x R$ 6,00 = R$ 12,00)
        "slug": "rosca-hungara-economica",
        "nome": "Rosca Húngara Econômica",
        "descricao": "Rosca doce macia, com toque de baunilha e raspas de limão. Feita à mão, como a receita húngara da família.",
        "preco": 6.00, "peso": "60g bandeja com 2 und ≈ 120g", "tag": "Bandeja com 2 un", "estoque": 40, "ordem": 5, "multiplo": 2,
    },
]

CONFIG_PADRAO = {
    "site_nome": "GIGI Pães Artesanais",
    "aviso_pix": ("Artesanal de verdade aceita somente PIX: você paga direto para a gente, "
                  "sem taxa de aplicativo — e o pão sai mais em conta."),
    "endereco_retirada": "Rua Vitória Giubina Scomparin, 45 — Santa Bárbara d'Oeste/SP — CEP 13455-697",
}
