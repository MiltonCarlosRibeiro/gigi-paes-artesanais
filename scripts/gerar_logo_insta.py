"""Gera static/img/logo_insta.png (1024x1024) para o Instagram.

Espiga + arco (gigi_logo.py, igual ao logo-simbolo.svg) + nome GIGI
na Fraunces-900 (a fonte display do site), sobre o creme do site.
Desenha em 2048, RECORTA pela caixa do conteudo e CENTRALIZA na tela final.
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

# logo: espiga+arco ~58 unidades de altura -> escala 11.5 (~667px), centrado em x
escala = 11.5
desenhar_logo(img, S // 2, 430, escala, cor_graos=VERDE, cor_folhas=TERRACOTA, cor_arco=OURO)

# GIGI na Fraunces-900 (fonte display do site)
fonte = ImageFont.truetype("static/fonts/Fraunces-900.ttf", 430)
d = ImageDraw.Draw(img)
bbox = d.textbbox((0, 0), "GIGI", font=fonte)
tw = bbox[2] - bbox[0]
d.text(((S - tw) / 2 - bbox[0], 700), "GIGI", font=fonte, fill=INK)

# recorta pela caixa do conteudo desenhado (ignorando o fundo) e centraliza 1024x1024
a = img.load()
CREAM_S = 30  # tolerancia: pixel "fundo" se dista < S do creme
W, H = img.size
min_x, min_y, max_x, max_y = W, H, 0, 0
for y in range(H):
    for x in range(W):
        r, g, b = a[x, y][:3]
        if abs(r - CREAM[0]) + abs(g - CREAM[1]) + abs(b - CREAM[2]) > CREAM_S:
            min_x = min(min_x, x); max_x = max(max_x, x)
            min_y = min(min_y, y); max_y = max(max_y, y)
if max_x <= min_x or max_y <= min_y:
    min_x, min_y, max_x, max_y = 0, 0, W, H
conteudo = img.crop((min_x, min_y, max_x + 1, max_y + 1))

# margem confortavel: conteudo ocupa ~62% da tela (corte circular do Instagram nao corta)
final = Image.new("RGB", (1024, 1024), CREAM)
ALVO = 640  # maior lado do conteudo em pixels
cw, ch = conteudo.size
fator = min(ALVO / cw, ALVO / ch, 1.0)
if fator < 1.0:
    conteudo = conteudo.resize((round(cw * fator), round(ch * fator)), Image.LANCZOS)
    cw, ch = conteudo.size
final.paste(conteudo, ((1024 - cw) // 2, (1024 - ch) // 2))
final.save("static/img/logo_insta.png", optimize=True)
print(f"ok: conteudo {cw}x{ch} centralizado em static/img/logo_insta.png")