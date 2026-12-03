"""Gera as versoes preto e branco da logo GIGI (completa e simbolo).

Saidas em static/img/ e copia para Downloads/logos_gigi_preto_branco/:
  - logo-branco.png / logo-branco.svg          (logo completa branca, fundo transparente)
  - logo-preto.png / logo-preto.svg            (logo completa preta, fundo transparente)
  - logo-simbolo-branco.png / .svg             (so a espiga, branca)
  - logo-simbolo-preto.png / .svg              (so a espiga, preta)
  - preview_branco_no_verde.png / preview_preto_no_creme.png

rode: python scripts/gerar_logo_preto_branco.py
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
from gigi_logo import desenhar_logo  # noqa: E402
from scripts.gerar_imagens import fonte, CREAM, VERDE  # noqa: E402

STATIC = BASE / "static" / "img"
OUT_DOWNLOADS = Path.home() / "Downloads" / "logos_gigi_preto_branco"

BRANCO = (255, 255, 255)
PRETO = (17, 17, 17)

SVG_SIMBOLO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="29" fill="none" stroke="{COR}" stroke-width="2"
          stroke-dasharray="136 46" stroke-linecap="round" transform="rotate(-45 32 32)"/>
  <g>
    <path d="M32 58 V14" stroke="{COR}" stroke-width="2.6" stroke-linecap="round" fill="none"/>
    <ellipse cx="32" cy="10" rx="3.6" ry="6" fill="{COR}"/>
    <g fill="{COR}">
      <ellipse cx="26.5" cy="18" rx="3.1" ry="6.2" transform="rotate(-28 26.5 18)"/>
      <ellipse cx="37.5" cy="18" rx="3.1" ry="6.2" transform="rotate(28 37.5 18)"/>
      <ellipse cx="25.5" cy="27" rx="3.1" ry="6.2" transform="rotate(-32 25.5 27)"/>
      <ellipse cx="38.5" cy="27" rx="3.1" ry="6.2" transform="rotate(32 38.5 27)"/>
      <ellipse cx="26" cy="36" rx="3" ry="6" transform="rotate(-36 26 36)"/>
      <ellipse cx="38" cy="36" rx="3" ry="6" transform="rotate(36 38 36)"/>
      <ellipse cx="27" cy="45" rx="2.9" ry="5.8" transform="rotate(-40 27 45)"/>
      <ellipse cx="37" cy="45" rx="2.9" ry="5.8" transform="rotate(40 37 45)"/>
    </g>
    <g stroke="{COR}" stroke-width="1" stroke-linecap="round" opacity="0.7">
      <line x1="24" y1="14" x2="20" y2="8"/>
      <line x1="40" y1="14" x2="44" y2="8"/>
      <line x1="23" y1="23" x2="19" y2="18"/>
      <line x1="41" y1="23" x2="45" y2="18"/>
    </g>
    <path d="M32 54 C 24 51, 19 45, 18.5 38 C 26 41, 30.5 47, 32 54 Z" fill="{COR}"/>
    <path d="M32 54 C 40 51, 45 45, 45.5 38 C 38 41, 33.5 47, 32 54 Z" fill="{COR}" opacity="0.85"/>
  </g>
</svg>
"""

SVG_COMPLETA = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 120">
  <g transform="translate(14,14) scale(1.375)">
    <circle cx="32" cy="32" r="29" fill="none" stroke="{COR}" stroke-width="2"
            stroke-dasharray="136 46" stroke-linecap="round" transform="rotate(-45 32 32)"/>
    <path d="M32 56 V24" stroke="{COR}" stroke-width="2.6" stroke-linecap="round" fill="none"/>
    <g fill="{COR}">
      <ellipse cx="32" cy="13" rx="3.4" ry="6.5"/>
      <ellipse cx="24.5" cy="21" rx="3" ry="6.6" transform="rotate(-30 24.5 21)"/>
      <ellipse cx="39.5" cy="21" rx="3" ry="6.6" transform="rotate(30 39.5 21)"/>
      <ellipse cx="23.5" cy="30" rx="3" ry="6.6" transform="rotate(-33 23.5 30)"/>
      <ellipse cx="40.5" cy="30" rx="3" ry="6.6" transform="rotate(33 40.5 30)"/>
      <ellipse cx="24" cy="39" rx="3" ry="6.4" transform="rotate(-36 24 39)"/>
      <ellipse cx="40" cy="39" rx="3" ry="6.4" transform="rotate(36 40 39)"/>
    </g>
    <path d="M32 52 C 23 48, 18.5 41, 18 33.5 C 26.5 37, 31 44, 32 52 Z" fill="{COR}"/>
    <path d="M32 52 C 41 48, 45.5 41, 46 33.5 C 37.5 37, 33 44, 32 52 Z" fill="{COR}" opacity="0.85"/>
  </g>
  <text x="112" y="66" font-family="Georgia, serif" font-weight="900" font-size="52"
        fill="{COR}" letter-spacing="2">GIGI</text>
  <text x="114" y="94" font-family="Georgia, serif" font-size="15"
        fill="{COR}" letter-spacing="6">PÃES ARTESANAIS</text>
  <rect x="112" y="102" width="18" height="4" rx="2" fill="{COR}"/>
  <rect x="134" y="102" width="18" height="4" rx="2" fill="{COR}"/>
  <rect x="156" y="102" width="18" height="4" rx="2" fill="{COR}"/>
</svg>
"""


def simbolo_png(cor, caminho: Path, escala: int = 16) -> None:
    """Simbolo (espiga + arco) monocromatico, fundo transparente."""
    S = 64 * escala
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    desenhar_logo(img, S // 2, S // 2, escala,
                  cor_graos=cor, cor_folhas=cor, cor_arco=cor)
    img.save(caminho)
    print("ok", caminho)


def logo_completa_png(cor, caminho: Path, escala: int = 5) -> None:
    """Logo horizontal (espiga + GIGI + PAES ARTESANAIS + barras), transparente."""
    W, H = 420 * escala, 120 * escala
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # simbolo na esquerda (mesma posicao/escala do logo.svg: translate(14,14) scale(1.375))
    esc_simb = 1.375 * escala
    cx = 14 * escala + 32 * esc_simb
    cy = 14 * escala + 32 * esc_simb
    desenhar_logo(img, cx, cy, esc_simb,
                  cor_graos=cor, cor_folhas=cor, cor_arco=cor, com_arestas=False)

    cor4 = cor + (255,)
    # GIGI
    f1 = fonte(52 * escala, serif=True)
    d.text((112 * escala, 34 * escala), "GIGI", font=f1, fill=cor4)
    # PAES ARTESANAIS
    f2 = fonte(15 * escala, serif=False)
    d.text((114 * escala, 76 * escala), "PÃES ARTESANAIS", font=f2, fill=cor4)
    # tres barras
    for x in (112, 134, 156):
        d.rounded_rectangle([x * escala, 102 * escala,
                             (x + 18) * escala, 106 * escala],
                            radius=2 * escala, fill=cor4)
    img.save(caminho)
    print("ok", caminho)


def preview(cor, fundo, caminho: Path) -> None:
    """Logo completa sobre um fundo, para conferir o contraste."""
    W, H = 840, 240
    img = Image.new("RGB", (W, H), fundo)
    d = ImageDraw.Draw(img)
    logo = logo_completa_rgba(cor, escala=2)
    img.paste(logo, ((W - logo.width) // 2, (H - logo.height) // 2), logo)
    img.save(caminho, quality=95)
    print("ok", caminho)


def logo_completa_rgba(cor, escala: int) -> Image.Image:
    img = Image.new("RGBA", (420 * escala, 120 * escala), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    esc_simb = 1.375 * escala
    cx = 14 * escala + 32 * esc_simb
    cy = 14 * escala + 32 * esc_simb
    desenhar_logo(img, cx, cy, esc_simb,
                  cor_graos=cor, cor_folhas=cor, cor_arco=cor, com_arestas=False)
    cor4 = cor + (255,)
    f1 = fonte(52 * escala, serif=True)
    d.text((112 * escala, 34 * escala), "GIGI", font=f1, fill=cor4)
    f2 = fonte(15 * escala, serif=False)
    d.text((114 * escala, 76 * escala), "PÃES ARTESANAIS", font=f2, fill=cor4)
    for x in (112, 134, 156):
        d.rounded_rectangle([x * escala, 102 * escala,
                             (x + 18) * escala, 106 * escala],
                            radius=2 * escala, fill=cor4)
    return img


def main() -> None:
    OUT_DOWNLOADS.mkdir(parents=True, exist_ok=True)
    destinos = [STATIC, OUT_DOWNLOADS]

    for cor, nome in ((BRANCO, "branco"), (PRETO, "preto")):
        hexcor = "#FFFFFF" if cor == BRANCO else "#111111"

        # PNGs
        arquivos = [
            (STATIC / f"logo-{nome}.png", lambda p, c=cor: logo_completa_png(c, p)),
            (STATIC / f"logo-simbolo-{nome}.png", lambda p, c=cor: simbolo_png(c, p)),
        ]
        for caminho, fn in arquivos:
            fn(caminho)
            shutil.copy2(caminho, OUT_DOWNLOADS / caminho.name)

        # SVGs
        svg_completo = SVG_COMPLETA.replace("{COR}", hexcor)
        svg_simb = SVG_SIMBOLO.replace("{COR}", hexcor)
        for pasta in destinos:
            (pasta / f"logo-{nome}.svg").write_text(svg_completo, encoding="utf-8")
            (pasta / f"logo-simbolo-{nome}.svg").write_text(svg_simb, encoding="utf-8")
        print("ok", pasta / f"logo-{nome}.svg")

    # previews de contraste
    preview(BRANCO, VERDE, OUT_DOWNLOADS / "PREVIEW_logo_branca_no_verde_escuro.png")
    preview(PRETO, CREAM, OUT_DOWNLOADS / "PREVIEW_logo_preta_no_creme.png")
    print("pronto - saidas em", STATIC, "e", OUT_DOWNLOADS)


if __name__ == "__main__":
    main()
