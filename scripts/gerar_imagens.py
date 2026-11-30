"""Gera imagens placeholder elegantes para a vitrine (hero, produtos, historia).

Quando voce colocar fotos reais em fotos_produtos/{slug}.jpg, o site passa a
usar elas automaticamente (ver app.foto_produto). rode: python scripts/gerar_imagens.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
STATIC = BASE / "static" / "img"
PRODUTOS_DIR = STATIC / "produtos"
PRODUTOS_DIR.mkdir(parents=True, exist_ok=True)

CREAM = (250, 246, 239)
CREAM_DEEP = (243, 236, 223)
INK = (43, 33, 24)
VERDE = (35, 78, 54)
TERRACOTA = (180, 67, 47)
OURO = (201, 162, 39)


def fonte(tamanho: int, serif: bool = True) -> ImageFont.FreeTypeFont:
    candidatos = [
        r"C:\Windows\Fonts\georgiab.ttf" if serif else r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\georgia.ttf" if serif else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\times.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    for c in candidatos:
        if Path(c).exists():
            return ImageFont.truetype(c, tamanho)
    return ImageFont.load_default()


def gradiente(w: int, h: int, topo, base) -> Image.Image:
    img = Image.new("RGB", (w, h))
    for y in range(h):
        t = y / max(1, h - 1)
        cor = tuple(int(topo[i] + (base[i] - topo[i]) * t) for i in range(3))
        ImageDraw.Draw(img).line([(0, y), (w, y)], fill=cor)
    return img


def desenhar_trigo(img: Image.Image, cx: int, cy: int, escala: float, cor) -> None:
    """Desenha uma espiga de trigo coesa e simétrica (estilo igual ao logo SVG do header)."""
    d = ImageDraw.Draw(img)
    # haste central
    d.line([(cx, cy + int(48 * escala)), (cx, cy - int(14 * escala))],
           fill=cor, width=max(2, int(3 * escala)))
    # grão do topo (vertical)
    d.ellipse([cx - 3.6*escala, cy - 16*escala, cx + 3.6*escala, cy - 4*escala], fill=cor)
    # pares de graos simétricos descendo
    graos = [
        (-5.5, 2, -28), (5.5, 2, 28),
        (-6.5, 11, -32), (6.5, 11, 32),
        (-6.0, 20, -36), (6.0, 20, 36),
        (-5.0, 29, -40), (5.0, 29, 40),
    ]
    for dx, dy, ang in graos:
        g = Image.new("RGBA", (int(16 * escala), int(30 * escala)), (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        gd.ellipse([3 * escala, 3 * escala, 13 * escala, 27 * escala], fill=cor + (255,))
        g = g.rotate(ang, resample=Image.BICUBIC, center=(8 * escala, 15 * escala))
        img.paste(g, (int(cx + dx * escala - 8 * escala), int(cy + dy * escala - 15 * escala)), g)
    # folhas terracota na base (curva única coesa)
    for lado in (-1, 1):
        folha = Image.new("RGBA", (int(46 * escala), int(34 * escala)), (0, 0, 0, 0))
        fd = ImageDraw.Draw(folha)
        fd.polygon([(23 * escala, 32 * escala), (3 * escala, 8 * escala), (43 * escala, 3 * escala)],
                   fill=TERRACOTA + (255,))
        folha = folha.rotate(16 * lado, resample=Image.BICUBIC)
        img.paste(folha, (int(cx + lado * 18 * escala - 23 * escala), int(cy + 30 * escala)), folha)


def texto_centralizado(d: ImageDraw.ImageDraw, img_w: int, y: int, texto: str,
                       fonte_: ImageFont.FreeTypeFont, cor) -> None:
    bbox = d.textbbox((0, 0), texto, font=fonte_)
    w = bbox[2] - bbox[0]
    d.text(((img_w - w) / 2, y), texto, font=fonte_, fill=cor)


def wrap(d: ImageDraw.ImageDraw, texto: str, fonte_, largura_max: int):
    palavras = texto.split()
    linhas, atual = [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if d.textlength(teste, font=fonte_) <= largura_max:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


def card_produto(slug: str, nome: str, preco: float = 0.0, peso: str = "", tag: str = "") -> None:
    """Card do produto: SOMENTE nome + logo + tag. Preco/peso ficam so no texto do card (embaixo)."""
    W, H = 1200, 900
    img = gradiente(W, H, CREAM, CREAM_DEEP)
    d = ImageDraw.Draw(img)
    # circulo dourado decorativo
    d.ellipse([W // 2 - 260, 90, W // 2 + 260, 610], outline=OURO, width=6)
    # trigo no centro do circulo
    desenhar_trigo(img, W // 2, 300, 3.2, VERDE)
    # nome
    f_nome = fonte(64)
    linhas = wrap(d, nome, f_nome, W - 160)
    y = 640
    for ln in linhas:
        texto_centralizado(d, W, y, ln, f_nome, INK)
        y += 74
    # (sem preco/peso na imagem — o valor fica so embaixo no texto do card do site)
    # tag
    if tag:
        f_tag = fonte(30, serif=False)
        bbox = d.textbbox((0, 0), tag.upper(), font=f_tag)
        tw = bbox[2] - bbox[0] + 48
        d.rounded_rectangle([W // 2 - tw // 2, 40, W // 2 + tw // 2, 92], radius=26, fill=VERDE)
        d.text((W // 2 - (bbox[2] - bbox[0]) / 2 - bbox[0], 56 - bbox[1]), tag.upper(), font=f_tag, fill=CREAM)
    # marca d'água
    f_marca = fonte(26, serif=False)
    texto_centralizado(d, W, H - 52, "GIGI · PÃES ARTESANAIS · SÓ PIX", f_marca, VERDE)
    img.save(PRODUTOS_DIR / f"{slug}.jpg", quality=88)


def hero() -> None:
    W, H = 1920, 1080
    img = gradiente(W, H, (250, 246, 239), (238, 229, 212))
    d = ImageDraw.Draw(img)
    # circulos decorativos grandes em tons claros
    for i, r in enumerate((520, 400, 280)):
        cor = OURO if i == 0 else (35, 78, 54)
        d.ellipse([W // 2 - r, H // 2 - r, W // 2 + r, H // 2 + r],
                  outline=cor, width=4 if i == 0 else 2)
    desenhar_trigo(img, W // 2, H // 2 - 60, 5.5, VERDE)
    f = fonte(40, serif=False)
    texto_centralizado(d, W, H - 110, "GIGI · PÃES ARTESANAIS · FORNADA DAS 6H", f, INK)
    img.save(STATIC / "hero.jpg", quality=90)


def historia_img() -> None:
    W, H = 1200, 750
    img = gradiente(W, H, CREAM_DEEP, (232, 220, 200))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([60, 60, W - 60, H - 60], radius=40, outline=OURO, width=5)
    desenhar_trigo(img, W // 2 - 180, H // 2 - 40, 4.2, VERDE)
    f1 = fonte(58)
    texto_centralizado(d, W, 120, "A COZINHA DA VÓ", f1, INK)
    f2 = fonte(34, serif=False)
    texto_centralizado(d, W, H - 150, "ovos · farinha · memória · fornada às 6h", f2, TERRACOTA)
    img.save(STATIC / "historia.jpg", quality=90)


def main() -> None:
    """Gera os cards lendo os produtos do BANCO (reflete edições do admin)."""
    import db
    db.init_db(seed=True)
    for p in db.listar_produtos(ativos_apenas=False):
        card_produto(p["slug"], p["nome"], p["preco"], p.get("peso", ""), p.get("tag", ""))
        print("ok", p["slug"])
    hero()
    historia_img()
    print("imagens geradas em", STATIC)


if __name__ == "__main__":
    main()
