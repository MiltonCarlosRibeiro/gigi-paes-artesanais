"""Gerador automático de post diário para o Instagram da GIGI.

Rode 1x por dia (ex: todo dia às 7h):
    python automacao/gerar_post.py

Ele:
  1. pega o próximo produto/foto da base (rotação salva no banco/arquivo);
  2. compõe um card 1080x1080 (foto + nome + preço + selo "SÓ PIX" + logo);
  3. gera a legenda pronta;
  4. salva em automacao/out/post_hoje.jpg + legenda_hoje.txt
     e copia a imagem para static/img/posts/ (para poder publicar via API com URL pública).

Fotos reais: coloque em fotos_produtos/{slug}.jpg (ex: fotos_produtos/ciabatta.jpg)
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from automacao.legendas import legenda_completa  # noqa: E402


def produtos_do_banco() -> list:
    """Produtos vivos lidos do banco (reflete edições feitas no /admin)."""
    try:
        import db
        db.init_db(seed=False)
        ativos = db.listar_produtos(ativos_apenas=True)
        if ativos:
            return ativos
    except Exception:
        pass
    from produtos import PRODUTOS  # fallback
    return PRODUTOS

OUT = BASE / "automacao" / "out"
OUT.mkdir(parents=True, exist_ok=True)
POSTS_STATIC = BASE / "static" / "img" / "posts"
POSTS_STATIC.mkdir(parents=True, exist_ok=True)

CREAM = (250, 246, 239)
INK = (43, 33, 24)
VERDE = (35, 78, 54)
VERDE_ESC = (26, 58, 41)
TERRACOTA = (180, 67, 47)
OURO = (201, 162, 39)


def fonte(tamanho: int, serif: bool = True) -> ImageFont.FreeTypeFont:
    candidatos = [
        r"C:\Windows\Fonts\georgiab.ttf" if serif else r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\georgia.ttf" if serif else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\times.ttf", r"C:\Windows\Fonts\arial.ttf",
    ]
    for c in candidatos:
        if Path(c).exists():
            return ImageFont.truetype(c, tamanho)
    return ImageFont.load_default()


def fonte_legivel(tamanho: int) -> ImageFont.FreeTypeFont:
    return fonte(tamanho, serif=False)


def rotacao() -> int:
    """Índice persistente da rotação (banco se existir, senão arquivo local)."""
    produtos = produtos_do_banco()
    n = len(produtos)
    try:
        import db
        db.init_db(seed=False)
        i = db.get_rotacao()
        nxt = (i + 1) % n
        db.set_rotacao(nxt)
        return nxt
    except Exception:
        arq = OUT / "rotacao.txt"
        try:
            i = int(arq.read_text().strip())
        except Exception:
            i = -1
        nxt = (i + 1) % n
        arq.write_text(str(nxt))
        return nxt


def foto_do_produto(slug: str) -> Path:
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        p = BASE / "fotos_produtos" / f"{slug}{ext}"
        if p.exists():
            return p
    return BASE / "static" / "img" / "produtos" / f"{slug}.jpg"


def arredondar(img: Image.Image, raio: int) -> Image.Image:
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.size[0], img.size[1]], radius=raio, fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def texto_central(d, W, y, texto, f, cor):
    bbox = d.textbbox((0, 0), texto, font=f)
    d.text(((W - (bbox[2] - bbox[0])) / 2 - bbox[0], y), texto, font=f, fill=cor)


def wrap(d, texto, f, max_w):
    linhas, atual = [], ""
    for p in texto.split():
        t = (atual + " " + p).strip()
        if d.textlength(t, font=f) <= max_w:
            atual = t
        else:
            if atual:
                linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


def desenhar_trigo_pequeno(img, cx, cy, escala, cor):
    d = ImageDraw.Draw(img)
    d.line([(cx, cy + int(30 * escala)), (cx, cy - int(8 * escala))], fill=cor, width=max(2, int(2.4 * escala)))
    for dx, dy, ang in [(0, -13, 0), (-6, -8, -30), (6, -8, 30), (-7, -1, -33), (7, -1, 33), (-6, 6, -36), (6, 6, 36)]:
        g = Image.new("RGBA", (int(10 * escala), int(18 * escala)), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse([escala, escala, 9 * escala, 17 * escala], fill=cor + (255,))
        g = g.rotate(ang, resample=Image.BICUBIC)
        img.paste(g, (int(cx + dx * escala - 5 * escala), int(cy + dy * escala - 9 * escala)), g)


def gerar() -> tuple[Path, Path, dict]:
    idx = rotacao()
    produto = produtos_do_banco()[idx]
    slug = produto["slug"]

    S = 1080
    img = Image.new("RGB", (S, S), CREAM)
    d = ImageDraw.Draw(img)

    # borda fina dourada
    d.rectangle([18, 18, S - 18, S - 18], outline=OURO, width=4)

    # foto do produto (parte de cima, com respiro)
    foto = Image.open(foto_do_produto(slug)).convert("RGB")
    foto = foto.resize((S - 96, int((S - 96) * 0.82)))
    foto = arredondar(foto, 36).convert("RGB")
    img.paste(foto, (48, 48))

    # faixa inferior
    base_y = 48 + foto.size[1] + 26
    d.rounded_rectangle([48, base_y, S - 48, S - 48], radius=30, fill=VERDE)
    # trigo + nome
    desenhar_trigo_pequeno(img, 108, base_y + 78, 1.15, CREAM)
    f_nome = fonte(52)
    nome = produto["nome"]
    if d.textlength(nome, font=f_nome) > S - 260:
        f_nome = fonte(42)
    d.text((170, base_y + 34), nome, font=f_nome, fill=CREAM)
    f_preco = fonte_legivel(44)
    preco_txt = f"R$ {produto['preco']:.2f}".replace(".", ",")
    d.text((170, base_y + 100), preco_txt, font=f_preco, fill=OURO)
    f_cta = fonte_legivel(30)
    cta = "Peça pelo link na bio · SÓ PIX"
    d.text((S - 48 - d.textlength(cta, font=f_cta), base_y + 66), cta, font=f_cta, fill=CREAM)

    # selo "artesanal" no canto da foto
    f_selo = fonte_legivel(28)
    selo = "100% ARTESANAL"
    sw = d.textlength(selo, font=f_selo) + 36
    d.rounded_rectangle([S - 48 - sw, 72, S - 48, 122], radius=25, fill=TERRACOTA)
    d.text((S - 48 - sw + 18, 82), selo, font=f_selo, fill=(255, 255, 255))

    hoje = time.strftime("%Y%m%d")
    img_path = OUT / f"post_{hoje}.jpg"
    img.save(img_path, quality=92)
    img.save(OUT / "post_hoje.jpg", quality=92)
    img.save(POSTS_STATIC / "post_hoje.jpg", quality=92)

    legenda = legenda_completa(idx, produto)
    leg_path = OUT / f"legenda_{hoje}.txt"
    leg_path.write_text(legenda, encoding="utf-8")
    (OUT / "legenda_hoje.txt").write_text(legenda, encoding="utf-8")

    print(f"✅ Post gerado: {img_path.name}  (produto: {produto['nome']})")
    print(f"📝 Legenda pronta: {leg_path.name}")
    return img_path, leg_path, produto


if __name__ == "__main__":
    gerar()
