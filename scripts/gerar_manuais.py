"""Gera os dois manuais em PPTX com a identidade visual da GIGI:
  manuais/Manual_Plataforma_GIGI.pptx        — como usar o site (vitrine, pedidos, PIX, admin, deploy)
  manuais/Manual_Automatizador_Posts.pptx    — como usar o automatizador de posts do Instagram

Rode:  python scripts/gerar_manuais.py
Fontes usadas: Georgia (titulos) e Segoe UI (texto) — presentes no Windows/PowerPoint.
"""
from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

MANUAIS = BASE / "manuais"
MANUAIS.mkdir(exist_ok=True)

# ---------- paleta ----------
CREAM = RGBColor(0xFA, 0xF6, 0xEF)
CREAM_DEEP = RGBColor(0xF3, 0xEC, 0xDF)
INK = RGBColor(0x2B, 0x21, 0x18)
INK_SOFT = RGBColor(0x5C, 0x50, 0x44)
VERDE = RGBColor(0x23, 0x4E, 0x36)
VERDE_ESC = RGBColor(0x1A, 0x3A, 0x29)
TERRACOTA = RGBColor(0xB4, 0x43, 0x2F)
OURO = RGBColor(0xC9, 0xA2, 0x27)
BRANCO = RGBColor(0xFF, 0xFF, 0xFF)

F_TITULO = "Georgia"
F_TEXTO = "Segoe UI"

SW, SH = Inches(13.333), Inches(7.5)  # 16:9


# ---------- helpers de design ----------
def _sem_borda(shape):
    shape.line.fill.background()


def fundo(slide, cor=CREAM):
    r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH)
    r.fill.solid(); r.fill.fore_color.rgb = cor
    _sem_borda(r)
    r.shadow.inherit = False
    return r


def retangulo(slide, x, y, w, h, cor, raio=None):
    tipo = MSO_SHAPE.ROUNDED_RECTANGLE if raio else MSO_SHAPE.RECTANGLE
    r = slide.shapes.add_shape(tipo, x, y, w, h)
    if raio:
        try:
            r.adjustments[0] = raio
        except Exception:
            pass
    r.fill.solid(); r.fill.fore_color.rgb = cor
    _sem_borda(r)
    r.shadow.inherit = False
    return r


def texto(slide, x, y, w, h, conteudo, tamanho=18, cor=INK, fonte=F_TEXTO,
          negrito=False, italico=False, alinhamento=PP_ALIGN.LEFT, espacamento=1.0,
          ancora=MSO_ANCHOR.TOP):
    """conteudo: str ou lista de (texto, dict-overrides) ou lista de paragrafos."""
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancora
    if isinstance(conteudo, str):
        conteudo = [(conteudo, {})]
    primeiro = True
    for item in conteudo:
        if isinstance(item, str):
            item = (item, {})
        txt, ov = item
        p = tf.paragraphs[0] if primeiro else tf.add_paragraph()
        primeiro = False
        p.alignment = ov.get("alinhamento", alinhamento)
        p.line_spacing = ov.get("espacamento", espacamento)
        p.space_after = Pt(ov.get("espaco_apos", 6))
        run = p.add_run()
        run.text = txt
        f = run.font
        f.size = Pt(ov.get("tamanho", tamanho))
        f.bold = ov.get("negrito", negrito)
        f.italic = ov.get("italico", italico)
        f.name = ov.get("fonte", fonte)
        f.color.rgb = ov.get("cor", cor)
    return tb


def barra_topo(slide, titulo_slide=None):
    retangulo(slide, 0, 0, SW, Inches(0.10), OURO)
    retangulo(slide, 0, Inches(0.10), Inches(0.28), SH - Inches(0.10), VERDE)
    texto(slide, Inches(0.55), Inches(0.28), Inches(6), Inches(0.4),
          "GIGI · PÃES ARTESANAIS", tamanho=11, cor=VERDE, negrito=True)


def rodape(slide, num, total, tema):
    texto(slide, Inches(0.55), SH - Inches(0.42), Inches(9), Inches(0.3),
          f"{tema}  ·  GIGI Pães Artesanais", tamanho=9, cor=INK_SOFT)
    texto(slide, SW - Inches(1.3), SH - Inches(0.42), Inches(0.9), Inches(0.3),
          f"{num} / {total}", tamanho=9, cor=INK_SOFT, alinhamento=PP_ALIGN.RIGHT)


def titulo_slide(slide, titulo, subtitulo=None):
    texto(slide, Inches(0.7), Inches(0.55), Inches(11.9), Inches(0.9),
          titulo, tamanho=32, cor=VERDE, fonte=F_TITULO, negrito=True)
    retangulo(slide, Inches(0.72), Inches(1.38), Inches(1.6), Inches(0.045), TERRACOTA)
    if subtitulo:
        texto(slide, Inches(0.7), Inches(1.55), Inches(11.9), Inches(0.5),
              subtitulo, tamanho=15, cor=INK_SOFT, italico=True)


def novo_slide(prs, cor_fundo=CREAM):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # em branco
    fundo(slide, cor_fundo)
    return slide


def capa(prs, tema, titulo, subtitulo, logo_png):
    s = novo_slide(prs, VERDE_ESC)
    retangulo(s, 0, 0, SW, Inches(0.14), OURO)
    retangulo(s, 0, SH - Inches(0.14), SW, Inches(0.14), OURO)
    # logo central
    from PIL import Image
    im = Image.open(logo_png)
    lado = Inches(2.1)
    s.shapes.add_picture(str(logo_png), (SW - lado) / 2, Inches(1.15), lado, lado)
    texto(s, Inches(1), Inches(3.55), SW - Inches(2), Inches(0.6),
          tema.upper(), tamanho=15, cor=OURO, negrito=True, alinhamento=PP_ALIGN.CENTER)
    texto(s, Inches(1), Inches(4.05), SW - Inches(2), Inches(1.3),
          titulo, tamanho=44, cor=BRANCO, fonte=F_TITULO, negrito=True, alinhamento=PP_ALIGN.CENTER)
    texto(s, Inches(1.6), Inches(5.35), SW - Inches(3.2), Inches(0.9),
          subtitulo, tamanho=17, cor=RGBColor(0xE8, 0xE0, 0xD2), alinhamento=PP_ALIGN.CENTER, italico=True)
    return s


def slide_bullets(prs, tema, total, num, titulo, subtitulo, itens, tamanho=16):
    """itens: lista de (texto, nivel) ou str; nivel 0 = topico, 1 = subitem."""
    s = novo_slide(prs)
    barra_topo(s)
    titulo_slide(s, titulo, subtitulo)
    paragrafos = []
    for it in itens:
        if isinstance(it, str):
            it = (it, 0)
        txt, nivel = it
        if nivel == 0:
            paragrafos.append(("▪  " + txt, {"tamanho": tamanho, "cor": INK, "negrito": False, "espaco_apos": 10}))
        else:
            paragrafos.append(("      –  " + txt, {"tamanho": tamanho - 2, "cor": INK_SOFT, "espaco_apos": 6}))
    texto(s, Inches(0.75), Inches(2.05), Inches(11.9), Inches(4.9), paragrafos, espacamento=1.05)
    rodape(s, num, total, tema)
    return s


def slide_passos(prs, tema, total, num, titulo, subtitulo, passos, colunas=2):
    """passos: lista de (numero, titulo, descricao). Renderiza como cartoes numerados."""
    s = novo_slide(prs)
    barra_topo(s)
    titulo_slide(s, titulo, subtitulo)
    import math
    n = len(passos)
    gap = Inches(0.22)
    largura = (SW - Inches(1.5) - gap * (colunas - 1)) / colunas
    inicio_y = Inches(2.05)
    n_linhas = math.ceil(n / colunas)
    altura = min(Inches(2.0), (SH - inicio_y - Inches(0.62) - gap * (n_linhas - 1)) / n_linhas)
    fonte_desc = 12.5 if altura >= Inches(1.7) else 10.5
    fonte_tit = 16 if altura >= Inches(1.7) else 13.5
    for i, (nro, t, d) in enumerate(passos):
        col, lin = i % colunas, i // colunas
        x = Inches(0.75) + col * (largura + gap)
        y = inicio_y + lin * (altura + gap)
        retangulo(s, x, y, largura, altura, BRANCO, raio=0.08)
        retangulo(s, x, y, Inches(0.09), altura, TERRACOTA if i % 2 == 0 else VERDE)
        tam_circ = min(Inches(0.55), altura - Inches(0.3))
        circ = s.shapes.add_shape(MSO_SHAPE.OVAL, x + Inches(0.22), y + (altura - tam_circ) / 2, tam_circ, tam_circ)
        circ.fill.solid(); circ.fill.fore_color.rgb = OURO
        _sem_borda(circ); circ.shadow.inherit = False
        tf = circ.text_frame; tf.word_wrap = False
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = str(nro); r.font.size = Pt(18 if tam_circ >= Inches(0.5) else 14); r.font.bold = True
        r.font.color.rgb = INK; r.font.name = F_TEXTO
        texto(s, x + Inches(0.22) + tam_circ + Inches(0.15), y + Inches(0.10), largura - tam_circ - Inches(0.55), Inches(0.45),
              t, tamanho=fonte_tit, cor=VERDE, negrito=True, fonte=F_TITULO)
        texto(s, x + Inches(0.22) + tam_circ + Inches(0.15), y + Inches(0.10) + Inches(0.42), largura - tam_circ - Inches(0.55), altura - Inches(0.62),
              d, tamanho=fonte_desc, cor=INK_SOFT, espacamento=1.0)
    rodape(s, num, total, tema)
    return s


def slide_tabela(prs, tema, total, num, titulo, subtitulo, cabecalho, linhas, larguras=None, tamanho=13):
    s = novo_slide(prs)
    barra_topo(s)
    titulo_slide(s, titulo, subtitulo)
    n_lin = len(linhas) + 1
    tabela = s.shapes.add_table(n_lin, len(cabecalho), Inches(0.75), Inches(2.05),
                                Inches(11.85), Inches(0.5) * n_lin).table
    if larguras:
        for i, w in enumerate(larguras):
            tabela.columns[i].width = Inches(w)
    for j, cab in enumerate(cabecalho):
        c = tabela.cell(0, j)
        c.fill.solid(); c.fill.fore_color.rgb = VERDE
        c.text = cab
        p = c.text_frame.paragraphs[0]
        p.runs[0].font.size = Pt(tamanho + 1); p.runs[0].font.bold = True
        p.runs[0].font.color.rgb = BRANCO; p.runs[0].font.name = F_TEXTO
    for i, linha in enumerate(linhas):
        for j, val in enumerate(linha):
            c = tabela.cell(i + 1, j)
            c.fill.solid()
            c.fill.fore_color.rgb = BRANCO if i % 2 == 0 else CREAM_DEEP
            c.text = str(val)
            p = c.text_frame.paragraphs[0]
            p.runs[0].font.size = Pt(tamanho); p.runs[0].font.name = F_TEXTO
            p.runs[0].font.color.rgb = INK
    rodape(s, num, total, tema)
    return s


def slide_aviso(prs, tema, total, num, titulo, corpo, cor_destaque=TERRACOTA):
    s = novo_slide(prs, CREAM)
    barra_topo(s)
    titulo_slide(s, titulo)
    retangulo(s, Inches(0.75), Inches(2.2), Inches(11.85), Inches(4.2), cor_destaque, raio=0.06)
    texto(s, Inches(1.2), Inches(2.55), Inches(11.0), Inches(3.6), corpo,
          tamanho=19, cor=BRANCO, espacamento=1.15)
    rodape(s, num, total, tema)
    return s


def slide_imagem(prs, tema, total, num, titulo, subtitulo, caminho_img, texto_lateral, lado_img="dir"):
    s = novo_slide(prs)
    barra_topo(s)
    titulo_slide(s, titulo, subtitulo)
    from PIL import Image
    im = Image.open(caminho_img)
    proporcao = im.size[1] / im.size[0]
    alt = Inches(4.4)
    larg = int(alt / proporcao)
    if larg > Inches(5.6):
        larg = Inches(5.6); alt = int(larg * proporcao)
    if lado_img == "dir":
        x_img = SW - Inches(0.8) - larg
        x_txt, w_txt = Inches(0.75), Inches(6.6)
    else:
        x_img = Inches(0.75)
        x_txt, w_txt = Inches(6.6), SW - Inches(7.4)
    s.shapes.add_picture(str(caminho_img), x_img, Inches(2.15), larg, alt)
    paragrafos = [(t, {"tamanho": 15, "cor": INK, "espaco_apos": 10}) for t in texto_lateral]
    texto(s, x_txt, Inches(2.2), w_txt, Inches(4.6), paragrafos, espacamento=1.1)
    rodape(s, num, total, tema)
    return s


def slide_fluxo(prs, tema, total, num, titulo, subtitulo, etapas):
    """etapas: lista de (rotulo, desc). Desenha setas horizontais."""
    s = novo_slide(prs)
    barra_topo(s)
    titulo_slide(s, titulo, subtitulo)
    n = len(etapas)
    gap = Inches(0.42)
    larg = (SW - Inches(1.5) - gap * (n - 1)) / n
    y = Inches(2.7)
    for i, (rot, desc) in enumerate(etapas):
        x = Inches(0.75) + i * (larg + gap)
        retangulo(s, x, y, larg, Inches(2.3), VERDE if i % 2 == 0 else VERDE_ESC, raio=0.10)
        texto(s, x + Inches(0.12), y + Inches(0.18), larg - Inches(0.24), Inches(0.6),
              f"{i+1}. {rot}", tamanho=15, cor=OURO, negrito=True, fonte=F_TITULO)
        texto(s, x + Inches(0.12), y + Inches(0.85), larg - Inches(0.24), Inches(1.3),
              desc, tamanho=11.5, cor=BRANCO, espacamento=1.05)
        if i < n - 1:
            seta = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x + larg + Inches(0.05), y + Inches(0.95),
                                      Inches(0.34), Inches(0.4))
            seta.fill.solid(); seta.fill.fore_color.rgb = TERRACOTA
            _sem_borda(seta); seta.shadow.inherit = False
    rodape(s, num, total, tema)
    return s


def quebra_secao(prs, tema, total, num, titulo, desc):
    s = novo_slide(prs, VERDE)
    retangulo(s, 0, 0, SW, Inches(0.12), OURO)
    texto(s, Inches(0.9), Inches(2.6), Inches(11.5), Inches(1.0),
          titulo, tamanho=40, cor=BRANCO, fonte=F_TITULO, negrito=True)
    retangulo(s, Inches(0.92), Inches(3.55), Inches(2.2), Inches(0.05), OURO)
    texto(s, Inches(0.9), Inches(3.8), Inches(11.3), Inches(1.2),
          desc, tamanho=17, cor=RGBColor(0xE8, 0xE0, 0xD2), italico=True)
    rodape(s, num, total, tema)
    return s


def novo_prs():
    prs = Presentation()
    prs.slide_width = SW
    prs.slide_height = SH
    return prs


# ============================================================
# DECK 1 — MANUAL DA PLATAFORMA
# ============================================================
def deck_plataforma(logo_quad, logo_h):
    prs = novo_prs()
    TEMA = "Manual da Plataforma"
    total = 18

    capa(prs, TEMA, "Manual da Plataforma", 
         "Vitrine, pedidos, pagamento PIX e painel admin — como vender seus pães todos os dias\nVersão 1.0 · Milton & Camila · GIGI Pães Artesanais", logo_quad)

    slide_fluxo(prs, TEMA, total, 2, "O fluxo do seu cliente",
                "Do primeiro clique até o pão quentinho na mão dele",
                [("Vitrine", "Cliente vê os pães, preços e estoque real do freezer no site"),
                 ("Carrinho", "Escolhe os pães e cantidades no navegador (fica salvo no celular dele)"),
                 ("Checkout", "Informa nome, WhatsApp e endereço (entrega ou retirada)"),
                 ("QR Code PIX", "Site gera na hora o PIX copia-e-cola do valor total — sem app, sem taxa"),
                 ("WhatsApp", "Cliente confirma com o código (ex: GIGI-C166) + comprovante do PIX"),
                 ("Fornada 6h", "Pedido até 22h entra na fornada das 6h de amanhã")])

    slide_tabela(prs, TEMA, total, 3, "Acessando o site", "URLs principais da plataforma",
                 ["Endereço", "Para que serve", "Quem acessa"],
                 [["seu-site.onrender.com", "Site público: vitrine, nossa história, checkout", "Clientes"],
                  ["/nossa-historia", "Página com a história da família (nonna, ovos e farinha)", "Clientes"],
                  ["/checkout", "Finalizar pedido (carrinho + dados + PIX)", "Clientes"],
                  ["/acompanhar/GIGI-XXXX", "Acompanhar status do pedido pelo código", "Clientes"],
                  ["/admin", "Painel admin: pedidos, estoque, chave PIX (com senha)", "Só você"],
                  ["localhost:8000", "Versão local de desenvolvimento no seu computador", "Só você"]],
                 larguras=[3.6, 5.6, 2.6])

    slide_bullets(prs, TEMA, total, 4, "A vitrine e a regra da fornada",
                  "O que o cliente vê — e a lógica que organiza sua produção",
                  [("8 produtos no cardápio", 0),
                   ("Pão da casa, ciabatta, focaccia, pão italiano da vó, crustoli, pão de alho, brioche e cesta GIGI", 1),
                   ("Estoque real: o número que aparece é o que tem no freezer — quando zera, o botão vira 'Esgotado'", 0),
                   ("Regra do corte: pedidos até 22h entram na fornada das 6h de amanhã; depois das 22h, vai para a fornada seguinte", 0),
                   ("O site mostra isso automaticamente: 'Fornada de amanhã às 6h' no topo", 0),
                   ("Só aceitamos PIX — fica evidente no site inteiro (e é seu diferencial: sem taxa de app)", 0)])

    slide_passos(prs, TEMA, total, 5, "Fazendo um pedido (teste você mesmo)",
                 "Simule uma compra completa em 2 minutos",
                 [(1, "Abra o site", "Entre na página inicial pelo celular ou computador"),
                  (2, "Escolha os pães", "Clique em '+ Quero' nos produtos — o carrinho abre na lateral"),
                  (3, "Ajuste as quantidades", "Use + e − no carrinho; o total aparece embaixo"),
                  (4, "Finalize o pedido", "Clique em 'Finalizar pedido' e preencha nome, WhatsApp e endereço"),
                  (5, "Pague o PIX", "Aponte a câmera no QR Code ou use 'Copiar' no código copia-e-cola"),
                  (6, "Confirme no WhatsApp", "Clique no botão verde — abre o WhatsApp com o pedido pronto; anexe o comprovante")])

    slide_bullets(prs, TEMA, total, 6, "Pagamento: somente PIX",
                  "Como o dinheiro cai direto na sua conta, sem intermediário",
                  [("O site gera o BR Code (padrão do Banco Central) na hora, com o valor exato do pedido", 0),
                   ("O cliente paga no app do banco dele escaneando o QR ou colando o código", 0),
                   ("Cada pedido tem um código único (ex: GIGI-C166) usado como referência do PIX", 0),
                   ("Você recebe o valor na hora na sua conta/chave PIX configurada", 0),
                   ("Depois de receber, você marca o pedido como 'pago' no painel admin", 0),
                   ("Por que só PIX: artesanal não paga taxa de marketplace — o lucro fica com você e o preço fica menor pro cliente", 0)])

    slide_bullets(prs, TEMA, total, 7, "Acompanhando o pedido",
                  "O cliente e você enxergam o mesmo status",
                  [("Depois de pagar, o cliente recebe o link: /acompanhar/GIGI-XXXX", 0),
                   ("A página mostra o resumo do pedido, total, endereço e o status atual", 0),
                   ("Status possíveis: aguardando pagamento → pago → em produção → saiu para entrega → entregue (ou cancelado)", 0),
                   ("O QR Code do PIX continua disponível na página enquanto o status for 'aguardando pagamento'", 0),
                   ("Você muda o status pelo painel admin assim que confirmar o PIX no seu banco", 0)])

    quebra_secao(prs, TEMA, total, 8, "Painel Admin", "O seu controle diário: pedidos, estoque e configurações — em /admin")

    slide_passos(prs, TEMA, total, 9, "Entrando no admin",
                 "Acesso protegido por senha",
                 [(1, "Acesse /admin", "No navegador: seu-site.onrender.com/admin"),
                  (2, "Digite a senha", "A senha está na variável ADMIN_SENHA do arquivo .env (padrão de fábrica: gigi123 — TROQUE!)"),
                  (3, "Pronto", "Você cai na lista de pedidos; a sessão dura 7 dias")])

    slide_bullets(prs, TEMA, total, 10, "Admin — gerenciando pedidos",
                  "O que fazer quando chega um pedido novo",
                  [("Cada pedido aparece com código, nome, valor, data e status (etiqueta colorida)", 0),
                   ("Clique no pedido para ver WhatsApp, endereço, itens e observações", 0),
                   ("Quando o PIX cair na sua conta, clique em 'pago' no pedido", 0),
                   ("Fluxo sugerido: aguardando pagamento → pago → em produção (6h) → saiu para entrega → entregue", 0),
                   ("Abra o WhatsApp do cliente direto pelo link verde dentro do pedido", 0)])

    slide_bullets(prs, TEMA, total, 11, "Admin — estoque do freezer",
                  "Reponha o estoque a cada fornada nova",
                  [("Na seção 'Estoque do freezer' você vê todos os produtos com a quantidade atual", 0),
                   ("Altere o número e clique em Salvar — o site passa a vender essa quantidade na hora", 0),
                   ("Quando o estoque zera, o produto vira 'Esgotado' automaticamente no site", 0),
                   ("Dica: después de cada fornada das 6h, atualize os números com o que entrou no freezer", 0)])

    slide_bullets(prs, TEMA, total, 12, "Admin — chave PIX e WhatsApp",
                  "Configure uma vez, use sempre",
                  [("Na seção 'Configurações' informe sua chave PIX (CPF, CNPJ, e-mail ou aleatória)", 0),
                   ("Informe também o WhatsApp com DDI+DDD (ex: 5511999998888) — é para onde vão os links de confirmação", 0),
                   ("Esses dados alimentam o QR Code PIX e o botão de WhatsApp de todos os pedidos", 0),
                   ("Também dá para configurar pelo arquivo .env (PIX_CHAVE, WHATSAPP_NUMERO)", 0)])

    slide_passos(prs, TEMA, total, 13, "Publicando GRÁTIS na internet",
                 "Render (hospedagem) + Turso (banco persistente) — R$ 0",
                 [(1, "Banco no Turso", "turso.tech → crie conta → 'turso db create gigi' → copie URL e token"),
                  (2, "Conta no Render", "render.com → New Web Service → conecte o repositório do projeto"),
                  (3, "Config do serviço", "Root: gigi_app · Build: pip install -r requirements.txt · Start: uvicorn app:app --host 0.0.0.0 --port $PORT"),
                  (4, "Variáveis de ambiente", "Cole PIX_CHAVE, WHATSAPP_NUMERO, ADMIN_SENHA, SITE_URL, TURSO_DATABASE_URL, TURSO_AUTH_TOKEN"),
                  (5, "Ative o banco remoto", "Descomente a linha libsql-experimental no requirements.txt e redeploy"),
                  (6, "Pronto!", "Seu site fica no ar em https://seu-app.onrender.com — plano Free")])

    slide_tabela(prs, TEMA, total, 14, "Editando produtos, preços e fotos", "Onde fica cada coisa no código",
                 ["O que mudar", "Arquivo", "Como"],
                 [["Nome, descrição, preço, estoque", "produtos.py", "Edite a lista PRODUTOS e reinicie o servidor"],
                  ["Fotos dos pães", "fotos_produtos/", "Coloque a foto com o nome do slug: ex ciabatta.jpg"],
                  ["Foto grande do topo", "fotos_produtos/hero.jpg", "Substitua o hero.jpg"],
                  ["Foto da Nossa História", "fotos_produtos/historia.jpg", "Substitua o historia.jpg"],
                  ["Regra do corte (22h)", "produtos.py", "Variável HORA_CORTE"],
                  ["Chave PIX / WhatsApp", "/admin ou .env", "Seção configurações do admin"]],
                 larguras=[3.9, 3.2, 4.7])

    slide_passos(prs, TEMA, total, 15, "Sua rotina diária sugerida",
                 "~15 minutos por dia cuidando da segunda renda",
                 [(1, "6h — fornada", "Tire do freezer, finalize no forno, atualize o estoque no /admin"),
                  (2, "7h — post no Instagram", "Rode o automatizador (veja o Manual do Automatizador)"),
                  (3, "Manhã — confira pedidos", "Veja o /admin, confirme os PIXs recebidos e marque 'pago'"),
                  (4, "Entregas", "Separe os pedidos pagos e faça a rota da manhã"),
                  (5, "Noite — corte 22h", "Pedidos feitos até 22h entram na fornada de amanhã")])

    slide_aviso(prs, TEMA, total, 16, "Segurança e backup",
                 "⚠  TROQUE a senha padrão do admin (ADMIN_SENHA no .env) antes de publicar.\n\n"
                 "⚠  Faça backup do banco: copie o arquivo data/gigi.db (ou exporte no Turso) 1x por semana.\n\n"
                 "⚠  Nunca compartilhe o arquivo .env — ele tem sua chave PIX e senhas.\n\n"
                 "Em caso de dúvida, volte a este manual ou chame o suporte técnico.")

    slide_bullets(prs, TEMA, total, 17, "Admin — produtos (CRUD completo)",
                  "Gerencie os cards direto no navegador, sem mexer em código — /admin → Produtos",
                  [("Criar produto: nome, preço, peso, tag, estoque e descrição → botão Criar", 0),
                   ("Editar qualquer campo do card: nome, preço, descrição, tag, estoque e ordem de exibição", 0),
                   ("Tirar da tela na hora: desmarque 'Aparece no site' (volta quando marcar de novo)", 0),
                   ("Trocar a foto do card: envie a imagem pelo admin → vira fotos_produtos/{slug}.jpg e o site usa na hora", 0),
                   ("Excluir definitivamente: botão Excluir (com confirmação) apaga o card do site e do banco", 0),
                   ("Dica: para editar em massa (vários preços), ainda dá pra editar produtos.py + git push (redeploy automático)", 0)])

    slide_bullets(prs, TEMA, total, 18, "Resumo rápido",
                  "Cole no seu caderno",
                  [("Site público: seu-site.onrender.com", 0),
                   ("Admin: seu-site.onrender.com/admin (senha no .env)", 0),
                   ("Pedido chega → confirme o PIX → marque 'pago' no admin → produza às 6h", 0),
                   ("Estoque zera sozinho no site quando acaba no freezer", 0),
                   ("Fotos reais em fotos_produtos/ (nome = slug do produto)", 0),
                   ("Só PIX, sempre — e o site já deixa isso claro pro cliente", 0)])

    caminho = MANUAIS / "Manual_Plataforma_GIGI.pptx"
    prs.save(caminho)
    return caminho


# ============================================================
# DECK 2 — MANUAL DO AUTOMATIZADOR DE POSTS
# ============================================================
def deck_automatizador(logo_quad, logo_h, post_exemplo):
    prs = novo_prs()
    TEMA = "Manual do Automatizador"
    total = 16

    capa(prs, TEMA, "Automatizador de Posts", 
         "Instagram da GIGI no automático: 1 comando por dia gera a arte, a legenda e publica\nVersão 1.0 · Milton & Camila · GIGI Pães Artesanais", logo_quad)

    slide_fluxo(prs, TEMA, total, 2, "O que o robô faz",
                "Você roda 1x por dia e ele cuida do resto",
                [("Escolhe a foto", "Pega a próxima foto da pasta fotos_produtos/ (rotação automática, nunca repete em sequência)"),
                 ("Gera a arte", "Compõe um card 1080×1080 com foto, nome do pão, preço, selo '100% artesanal' e 'só PIX'"),
                 ("Escreve a legenda", "Escolhe uma legenda pronta da rotación + hashtags"),
                 ("Entrega pronto", "Salva em automacao/out/post_hoje.jpg e legenda_hoje.txt"),
                 ("Publica (opcional)", "Se configurou a API oficial, posta direto no Instagram na hora")])

    slide_aviso(prs, TEMA, total, 3, "⚠  AVISO IMPORTANTE",
                 "NUNCA use automação com login e senha do Instagram (bibliotecas como instagrapi,\n"
                 "scripts de navegador automatizado, etc.).\n\n"
                 "Isso VIOLA os Termos de Uso do Instagram e a Meta bloqueia/bane a conta —\n"
                 "você pode perder seguidores e todo o histórico da loja.\n\n"
                 "Os 2 caminhos corretos e GRÁTIS: (A) API oficial da Meta, que este projeto já usa,\n"
                 "e (B) agendar no Meta Business Suite. Ambos neste manual.")

    slide_passos(prs, TEMA, total, 4, "1) Criando a conta do Instagram",
                 "Nome sugerido: @gigipaesartesanais",
                 [(1, "Crie a conta", "No app do Instagram, crie a conta com e-mail/telefone da loja"),
                  (2, "Foto de perfil", "Rode: python scripts/gerar_logo_png.py → use automacao/out/logo_gigi.png"),
                  (3, "Bio pronta", "Cole no perfil o texto do próximo slide"),
                  (4, "Destaques", "Crie pastas: Cardápio · Nossa História · Como Pedir · Avaliações")])

    slide_bullets(prs, TEMA, total, 5, "Bio pronta para copiar",
                  "Texto sugerido para o perfil",
                  [("🍞 Pães artesanais feitos à mão", 0),
                   ("👨‍🍳 Milton & Camila — receita de família italiana", 0),
                   ("⏰ Fornada todos os dias às 6h (corte de pedidos 22h)", 0),
                   ("💳 Pagamento SOMENTE via PIX — sem taxa de app", 0),
                   ("👇 Peça pelo link abaixo", 0),
                   ("Link: cole a URL do seu site (ex: https://seu-app.onrender.com)", 0)])

    slide_passos(prs, TEMA, total, 6, "2) Conta PROFISSIONAL (grátis, obrigatório p/ API)",
                 "Instagram → Configurações → Conta → Mudar para conta profissional → Empresa → 'Padaria'",
                 [(1, "Converta a conta", "É grátis e não muda nada pro cliente — só libera a API"),
                  (2, "Crie uma Página no Facebook", "facebook.com/pages/create → nome 'GIGI Pães Artesanais'"),
                  (3, "Vincule", "No Instagram: Configurações → Conta → Página vinculada → selecione a página"),
                  (4, "Pronto", "Agora a conta está elegível para publicar via API oficial")])

    slide_passos(prs, TEMA, total, 7, "3) Pegando o token da API oficial (Graph API)",
                 "Grátis, em developers.facebook.com — leva ~10 minutos",
                 [(1, "Crie o app", "developers.facebook.com → Meus Apps → Criar App → tipo 'Negócios' → nome 'GIGI Posts'"),
                  (2, "Adicione o produto", "Instagram Graph API / Instagram API with Instagram Login"),
                  (3, "Graph API Explorer", "App GIGI Posts → dropdown 'Obter token' → 'Obter token de acesso do USUÁRIO'"),
                  (4, "Permissões", "Só instagram_basic + instagram_content_publish (pages_* dá erro nesse fluxo)"),
                  (5, "Generate Instagram Access Token", "Login @gigipaesartesanais → na tela de consentimento marque TODAS as opções → permitir"),
                  (6, "IG_USER_ID", "Query me?fields=id,name → Enviar → copia o id. Token dura 60 dias (renova no Access Token Tool)")])

    slide_tabela(prs, TEMA, total, 8, "4) Configurando o .env",
                  "Arquivo .env na pasta gigi_app",
                  ["Variável", "O que é", "Exemplo"],
                  [["IG_USER_ID", "ID da conta profissional do Instagram", "17841xxxxxxxxxx"],
                   ["IG_ACCESS_TOKEN", "Token longo (página ou usuário)", "EAAGxxxxxxxx..."],
                   ["SITE_URL", "URL pública do site (onde a imagem do post fica hospedada)", "https://seu-app.onrender.com"]],
                  larguras=[3.0, 5.3, 3.5])

    slide_tabela(prs, TEMA, total, 9, "5) Colocando as fotos reais",
                  "Jogue as fotos em fotos_produtos/ com estes nomes exatos",
                  ["Arquivo", "Usado em"],
                  [["hero.jpg", "Foto grande do topo do site"],
                   ["historia.jpg", "Página Nossa História"],
                   ["pao-fermentacao-natural.jpg", "Post + vitrine: Pão Artesanal da Casa"],
                   ["ciabatta.jpg / focaccia.jpg / brioche.jpg", "Posts + vitrine"],
                   ["pao-italiano-da-vovo.jpg / crustoli.jpg", "Posts + vitrine"],
                   ["pao-de-alho.jpg / cesta-gigi.jpg", "Posts + vitrine"]],
                  larguras=[5.2, 6.6], tamanho=12.5)

    slide_imagem(prs, TEMA, total, 10, "6) Gerando o post do dia",
                 "Comando:  python automacao/gerar_post.py",
                 post_exemplo,
                 ["Rode 1x por dia (ex: às 7h, depois da fornada)",
                  "Ele escolhe a próxima foto da rotação (nunca repete na sequência)",
                  "Gera automacao/out/post_hoje.jpg (1080×1080) e legenda_hoje.txt",
                  "A imagem também fica disponível no seu site: /static/img/posts/post_hoje.jpg",
                  "Se não tiver foto real do produto, usa o card placeholder gerado"], lado_img="dir")

    slide_bullets(prs, TEMA, total, 11, "7) Publicando automaticamente (API oficial)",
                  "Comando:  python automacao/publicar_instagram.py",
                  [("Lê o post_hoje.jpg e a legenda_hoje.txt gerados", 0),
                   ("Envia a imagem para a Meta pela URL pública do seu site (SITE_URL)", 0),
                   ("Publica no Instagram profissional na hora", 0),
                   ("Se IG_USER_ID/IG_ACCESS_TOKEN não estiverem configurados, ele só mostra onde estão os arquivos prontos (postar manual)", 0),
                   ("Dá para rodar os dois comandos juntos: gerar_post.py && publicar_instagram.py", 0)])

    slide_passos(prs, TEMA, total, 12, "8) Agendando automático no Windows (7h todo dia)",
                 "Agendador de Tarefas — o PC precisa estar ligado às 7h",
                 [(1, "Abra o Agendador de Tarefas", "Iniciar → 'Agendador de Tarefas' → Criar tarefa → nome 'GIGI Post Diário'"),
                  (2, "Gatilho", "Diariamente às 07:00"),
                  (3, "Ação 1", "Programa: ...python.exe do .venv · Argumentos: automacao\\gerar_post.py · Iniciar em: pasta gigi_app"),
                  (4, "Ação 2", "Programa: mesmo python · Argumentos: automacao\\publicar_instagram.py"),
                  (5, "Teste", "Clique em 'Executar' para testar na hora")])

    slide_bullets(prs, TEMA, total, 13, "Agendar em Linux/Mac (cron)",
                  "Se rodar num servidor",
                  [("Abra o crontab: crontab -e", 0),
                   ("Adicione: 0 7 * * * cd /caminho/gigi_app && python automacao/gerar_post.py && python automacao/publicar_instagram.py", 0),
                   ("Salve — todo dia às 7h o post sai sozinho", 0)])

    slide_bullets(prs, TEMA, total, 14, "Alternativa GRÁTIS sem código: Meta Business Suite",
                  "Para agendar a semana inteira de uma vez",
                  [("Acesse business.facebook.com com a conta da Página", 0),
                   ("Conecte o Instagram profissional", 0),
                   ("Criador de conteúdo → Criar publicação", 0),
                   ("Anexe automacao/out/post_hoje.jpg e cole o texto de legenda_hoje.txt", 0),
                   ("Escolha 'Agendar' e defina data/hora — 100% oficial e grátis", 0),
                   ("Repita para os próximos dias usando os posts gerados", 0)])

    slide_bullets(prs, TEMA, total, 15, "Editando legendas, frequência e horários",
                  "Personalize no seu ritmo",
                  [("Legendas: edite automacao/legendas.py — são 8 textos rotativos com {nome}, {preco} e {link}", 0),
                   ("Frequência: 1 post por dia já é ótimo; 3–5 por semana dobra o crescimento (estudo Buffer 2025)", 0),
                   ("Melhores horários pra comida: 7h–9h (café) e 11h–13h (almoço) e 19h–21h", 0),
                   ("Stories diários com bastidores da fornada aumentam engajamento", 0),
                   ("Troque o link padrão em legendas.py (LINK) pela URL real do site após o deploy", 0)])

    slide_tabela(prs, TEMA, total, 16, "Solução de problemas",
                  "Erros comuns e a cura",
                  ["Sintoma", "Causa provável", "Solução"],
                  [["Erro 403 / 'not a professional account'", "Conta não é Business/Creator", "Converter conta + vincular página (slide 6)"],
                   ["'Image URL is not accessible'", "SITE_URL errado ou site fora do ar", "Conferir .env e testar a URL da imagem no navegador"],
                   ["Token expirado (OAuthException)", "Token de usuário de 60 dias venceu", "Gerar novo token — ou usar token da Página (não expira)"],
                   ["Post não sai no horário", "PC desligado / tarefa não criada", "Agendador de Tarefas (slide 12) ou deixar rodando num VPS"],
                   ["Foto antiga no post", "Faltou foto real na pasta", "Colocar fotos_produtos/{slug}.jpg — o robô prefere a real"]],
                  larguras=[3.7, 3.9, 4.2], tamanho=12)

    caminho = MANUAIS / "Manual_Automatizador_Posts.pptx"
    prs.save(caminho)
    return caminho


if __name__ == "__main__":
    # garante logos PNG e um post de exemplo
    from scripts.gerar_logo_png import logo_quadrada, logo_horizontal
    logo_quadrada(); logo_horizontal()
    logo_quad = BASE / "automacao" / "out" / "logo_gigi.png"
    logo_h = BASE / "automacao" / "out" / "logo_gigi_horizontal.png"

    from automacao.gerar_post import gerar
    gerar()
    post_ex = BASE / "automacao" / "out" / "post_hoje.jpg"

    c1 = deck_plataforma(logo_quad, logo_h)
    print("✅", c1)
    c2 = deck_automatizador(logo_quad, logo_h, post_ex)
    print("✅", c2)
