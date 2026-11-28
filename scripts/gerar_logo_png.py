"""Gera o PNG da logo (1080x1080) para usar como foto de perfil do Instagram
 e a versao horizontal para destaques/capa. rode: python scripts/gerar_logo_png.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
from scripts.gerar_imagens import desenhar_trigo, fonte, CREAM, INK, VERDE, OURO, TERRACOTA  # noqa

OUT = BASE / "automacao" / "out"
OUT.mkdir(parents=True, exist_ok=True)


def logo_quadrada() -> None:
    S = 1080
    img = Image.new("RGB", (S, S), VERDE)
    d = ImageDraw.Draw(img)
    d.rectangle([30, 30, S - 30, S - 30], outline=OURO, width=8)
    desenhar_trigo(img, S // 2, S // 2 - 90, 6.2, CREAM)
    f = fonte(150)
    t = "GIGI"
    bbox = d.textbbox((0, 0), t, font=f)
    d.text(((S - (bbox[2] - bbox[0])) / 2 - bbox[0], S - 300), t, font=f, fill=CREAM)
    f2 = fonte(44, serif=False)
    t2 = "PÃES ARTESANAIS"
    bbox = d.textbbox((0, 0), t2, font=f2)
    d.text(((S - (bbox[2] - bbox[0])) / 2 - bbox[0], S - 150), t2, font=f2, fill=OURO)
    img.save(OUT / "logo_gigi.png", quality=95)
    print("ok", OUT / "logo_gigi.png")


def logo_horizontal() -> None:
    W, H = 1600, 630
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([24, 24, W - 24, H - 24], radius=48, outline=OURO, width=6)
    desenhar_trigo(img, 250, H // 2 - 40, 5.2, VERDE)
    d.text((480, H // 2 - 150), "GIGI", font=fonte(220), fill=INK)
    d.text((486, H // 2 + 70), "PÃES ARTESANAIS", font=fonte(64, serif=False), fill=VERDE)
    img.save(OUT / "logo_gigi_horizontal.png", quality=95)
    print("ok", OUT / "logo_gigi_horizontal.png")


if __name__ == "__main__":
    logo_quadrada()
    logo_horizontal()
