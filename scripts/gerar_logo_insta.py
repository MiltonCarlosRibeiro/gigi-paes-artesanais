"""Gera static/img/logo_insta.png (1024x1024) para o Instagram.

Espiga + arco (gigi_logo.py, igual ao logo-simbolo.svg) + nome GIGI
na Fraunces-900 (a fonte display do site), sobre o creme do site.
Desenha em 2048 e reduz para 1024 (anti-aliasing).
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw, ImageFont
from gigi_logo import desenhar_logo

CREAM = (250, 246, 239)   # #FAF6EF (fundo do site)
INK = (43, 33, 24)        # #2B2118 (tinta do site)
VERDE = (35, 78, 54)
TERRACOTA = (180, 67, 47)
OURO = (201, 162, 39)

S = 2048  # canvas de trabalho (2x), reduzido no fim
img = Image.new("RGB", (S, S), CREAM)

# logo: espiga+arco ~58 unidades de altura -> escala 11.5 (~667px), centrado em x, parte de cima
escala = 11.5
desenhar_logo(img, S // 2, 430, escala, cor_graos=VERDE, cor_folhas=TERRACOTA, cor_arco=OURO)

# GIGI na Fraunces-900 (fonte display do site)
fonte = ImageFont.truetype("static/fonts/Fraunces-900.ttf", 430)
d = ImageDraw.Draw(img)
bbox = d.textbbox((0, 0), "GIGI", font=fonte)
tw = bbox[2] - bbox[0]
d.text(((S - tw) / 2 - bbox[0], 700), "GIGI", font=fonte, fill=INK)

# reduz para 1024 (suaviza) e salva
img = img.resize((1024, 1024), Image.LANCZOS)
img.save("static/img/logo_insta.png", optimize=True)
print("ok: static/img/logo_insta.png")
