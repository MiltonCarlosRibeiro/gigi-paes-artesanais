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
        "nome": "Pão Artesanal da Casa",
        "descricao": "Massa sovada à mão e assada às 6h. Casca crocante, miolo macio e sabor de padaria de verdade.",
        "preco": 18.00, "peso": "800g", "tag": "Mais vendido", "estoque": 20, "ordem": 1,
    },
    {
        "slug": "ciabatta",
        "nome": "Ciabatta Artesanal",
        "descricao": "Massa italiana de alta hidratação, assada em pedra. Crocante por fora, úmida por dentro.",
        "preco": 14.00, "peso": "500g", "tag": "", "estoque": 15, "ordem": 2,
    },
    {
        "slug": "focaccia",
        "nome": "Focaccia de Alecrim",
        "descricao": "Coberta com azeite extravirgem, alecrim fresco e flor de sal. Perfeita para dividir (ou não).",
        "preco": 16.00, "peso": "400g", "tag": "", "estoque": 18, "ordem": 3,
    },
    {
        "slug": "pao-italiano-da-vovo",
        "nome": "Pão Italiano da Vó Amélia",
        "descricao": "A receita da vó Amélia (vó Mélia), passada de geração em geração: massa macia, casca dourada e cheiro de padaria.",
        "preco": 15.00, "peso": "700g", "tag": "Receita de família", "estoque": 12, "ordem": 4,
    },
    {
        "slug": "crustoli",
        "nome": "Crustoli da Vó",
        "descricao": "Massa frita dourada, polvilhada com açúcar e canela. A receita da vó Amélia (vó Mélia), do jeitinho dela.",
        "preco": 12.00, "peso": "6 unidades", "tag": "Doce da vó Amélia", "estoque": 30, "ordem": 5,
    },
    {
        "slug": "pao-de-alho",
        "nome": "Pão de Alho Assado",
        "descricao": "Cabeças inteiras de alho assadas junto com a massa. Sabor marcante e aroma que invade a casa.",
        "preco": 16.00, "peso": "600g", "tag": "", "estoque": 15, "ordem": 6,
    },
    {
        "slug": "brioche",
        "nome": "Brioche Artesanal",
        "descricao": "Massa amanteigada e dourada, com um toque de baunilha. Do café da manhã ao lanche da tarde.",
        "preco": 14.00, "peso": "500g", "tag": "", "estoque": 15, "ordem": 7,
    },
    {
        "slug": "cesta-gigi",
        "nome": "Cesta GIGI",
        "descricao": "Mix de 4 pães sortidos da fornada do dia, na embalagem kraft — presente lindo para quem você ama.",
        "preco": 55.00, "peso": "4 pães", "tag": "Presenteável", "estoque": 8, "ordem": 8,
    },
]

CONFIG_PADRAO = {
    "site_nome": "GIGI Pães Artesanais",
    "aviso_pix": ("Artesanal de verdade aceita somente PIX: você paga direto para a gente, "
                  "sem taxa de aplicativo — e o pão sai mais em conta."),
    "endereco_retirada": "Rua Vitória Giubina Scomparin, 45 — Santa Bárbara d'Oeste/SP — CEP 13455-697",
}
