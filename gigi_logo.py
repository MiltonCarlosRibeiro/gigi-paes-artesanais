"""Logomarca da GIGI desenhada em PIL — IGUAL ao static/img/logo-simbolo.svg.

viewBox 64x64: arco dourado tracejado (sol da nonna) + espiga de trigo
(haste, grao do topo, pares de graos com arestas) + folhas terracota curvas.

Use assim (cx/cy = centro do desenho, escala = pixels por unidade do viewBox):
    from gigi_logo import desenhar_logo
    desenhar_logo(img, cx, cy, escala, cor_graos=VERDE)
"""
from PIL import Image, ImageDraw

# graos: (cx, cy, rx, ry, angulo) — mesmas medidas do logo-simbolo.svg
GRAOS = [
    (32.0, 10.0, 3.6, 6.0, 0),
    (26.5, 18.0, 3.1, 6.2, -28), (37.5, 18.0, 3.1, 6.2, 28),
    (25.5, 27.0, 3.1, 6.2, -32), (38.5, 27.0, 3.1, 6.2, 32),
    (26.0, 36.0, 3.0, 6.0, -36), (38.0, 36.0, 3.0, 6.0, 36),
    (27.0, 45.0, 2.9, 5.8, -40), (37.0, 45.0, 2.9, 5.8, 40),
]
ARESTAS = [(24, 14, 20, 8), (40, 14, 44, 8), (23, 23, 19, 18), (41, 23, 45, 18)]
FOLHA_ESQ = [(32, 54), (24, 51), (19, 45), (18.5, 38), (26, 41), (30.5, 47), (32, 54)]
FOLHA_DIR = [(32, 54), (40, 51), (45, 45), (45.5, 38), (38, 41), (33.5, 47), (32, 54)]


def _cubic(p0, p1, p2, p3, n=28):
    """Pontos de uma curva de Bezier cubica (pra folhas curvas como no SVG)."""
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def desenhar_logo(img, cx, cy, escala, cor_graos=(35, 78, 54),
                  cor_folhas=(180, 67, 47), cor_arco=(201, 162, 39),
                  com_arco=True, com_arestas=True):
    """Desenha a logomarca (espiga + arco) centrada em (cx, cy).

    escala = pixels por unidade do viewBox 64x64 do logo-simbolo.svg
    (espiga completa ~54*escala de altura; com arco, ~58*escala).
    """
    d = ImageDraw.Draw(img)

    def P(x, y):
        return (cx + (x - 32) * escala, cy + (y - 32) * escala)

    # arco dourado tracejado (sol da nonna): dash de 136 numa circunferencia
    # de ~182 -> ~268 graus, girado -45 graus (igual ao SVG)
    if com_arco:
        r = 29 * escala
        d.arc([cx - r, cy - r, cx + r, cy + r], start=-45, end=224,
              fill=cor_arco, width=max(1, int(2 * escala)))

    # haste central
    d.line([P(32, 58), P(32, 14)], fill=cor_graos,
           width=max(1, int(2.6 * escala)))

    # graos (elipses rotacionadas, pares simétricos descendo)
    for gx, gy, rx, ry, ang in GRAOS:
        w, h = int(2 * rx * escala) + 2, int(2 * ry * escala) + 2
        g = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse([1, 1, w - 2, h - 2], fill=cor_graos + (255,))
        g = g.rotate(ang, resample=Image.BICUBIC, center=(w / 2, h / 2))
        px, py = P(gx, gy)
        img.paste(g, (int(px - w / 2), int(py - h / 2)), g)

    # arestas (pequenas linhas saindo dos graos)
    if com_arestas:
        for x1, y1, x2, y2 in ARESTAS:
            d.line([P(x1, y1), P(x2, y2)], fill=cor_graos,
                   width=max(1, int(1 * escala)))

    # folhas terracota curvas na base (Bezier, mesma curva do SVG)
    for pts in (FOLHA_ESQ, FOLHA_DIR):
        seq = _cubic(*pts[0:4]) + _cubic(*pts[3:7])
        d.polygon([P(x, y) for x, y in seq], fill=cor_folhas)
