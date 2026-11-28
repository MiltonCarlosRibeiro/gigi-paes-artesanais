"""Gera todas as artes do perfil do Instagram @gigipaesartesanais:
  automacao/out/perfil/
    perfil_instagram.png      1080x1080 — foto de perfil (logo)
    capa_cardapio.png         1080x1350 — capa do destaque Cardápio
    capa_nossa_historia.png   1080x1350 — capa do destaque Nossa História
    capa_como_pedir.png       1080x1350 — capa do destaque Como Pedir
    capa_avaliacoes.png       1080x1350 — capa do destaque Avaliações
    post_fixado_cardapio.png  1080x1080 — post para fixar no topo do perfil

Rode: python scripts/gerar_perfil_instagram.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
from scripts.gerar_imagens import (desenhar_trigo, fonte, gradiente,  # noqa: E402
                                   CREAM, CREAM_DEEP, INK, VERDE, TERRACOTA, OURO)

OUT = BASE / "automacao" / "out" / "perfil"
OUT.mkdir(parents=True, exist_ok=True)
BRANCO = (255, 255, 255)


def centro(d, W, y, texto, f, cor):
    bbox = d.textbbox((0, 0), texto, font=f)
    d.text(((W - (bbox[2] - bbox[0])) / 2 - bbox[0], y), texto, font=f, fill=cor)


def perfil() -> None:
    S = 1080
    img = Image.new("RGB", (S, S), VERDE)
    d = ImageDraw.Draw(img)
    d.rectangle([28, 28, S - 28, S - 28], outline=OURO, width=10)
    desenhar_trigo(img, S // 2, S // 2 - 110, 6.4, CREAM)
    centro(d, S, S - 320, "GIGI", fonte(170), CREAM)
    centro(d, S, S - 160, "PÃES ARTESANAIS", fonte(46, serif=False), OURO)
    img.save(OUT / "perfil_instagram.png")
    print("ok perfil_instagram.png")


def capa(nome_arquivo: str, titulo: str, sub: str, emoji: str = "") -> None:
    W, H = 1080, 1350
    img = gradiente(W, H, CREAM, CREAM_DEEP)
    d = ImageDraw.Draw(img)
    d.rectangle([30, 30, W - 30, H - 30], outline=OURO, width=8)
    desenhar_trigo(img, W // 2, 430, 5.0, VERDE)
    if emoji:
        centro(d, W, 720, emoji, fonte(110, serif=False), INK)
    centro(d, W, 880, titulo, fonte(96), VERDE)
    centro(d, W, 1010, sub, fonte(38, serif=False), TERRACOTA)
    centro(d, W, H - 130, "@gigipaesartesanais", fonte(34, serif=False), INK)
    img.save(OUT / nome_arquivo)
    print("ok", nome_arquivo)


def post_fixado() -> None:
    """Post 1080x1080 para fixar no topo do perfil: apresenta a loja."""
    S = 1080
    img = Image.new("RGB", (S, S), VERDE)
    d = ImageDraw.Draw(img)
    d.rectangle([26, 26, S - 26, S - 26], outline=OURO, width=8)
    desenhar_trigo(img, S // 2, 330, 4.6, CREAM)
    centro(d, S, 560, "GIGI", fonte(150), CREAM)
    centro(d, S, 700, "PÃES ARTESANAIS", fonte(44, serif=False), OURO)
    centro(d, S, 800, "Fornada todos os dias às 6h · só PIX", fonte(36, serif=False), BRANCO)
    centro(d, S, S - 120, "Peça pelo link na bio 👆", fonte(40, serif=False), BRANCO)
    img.save(OUT / "post_fixado_cardapio.png")
    print("ok post_fixado_cardapio.png")


if __name__ == "__main__":
    perfil()
    capa("capa_cardapio.png", "CARDÁPIO", "toque para ver a fornada", "📋")
    capa("capa_nossa_historia.png", "NOSSA HISTÓRIA", "da nonna para a sua mesa", "📖")
    capa("capa_como_pedir.png", "COMO PEDIR", "3 passos simples", "🛒")
    capa("capa_avaliacoes.png", "AVALIAÇÕES", "o que dizem nossos clientes", "⭐")
    post_fixado()
    print("\nArtes do perfil em:", OUT)
