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
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

# console do Windows (cp932/cp1252) nao aguenta emoji/acento: imprime com fallback
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from automacao.legendas import legenda_completa  # noqa: E402
from gigi_logo import desenhar_logo  # noqa: E402  (logomarca = logo-simbolo.svg)
import db  # noqa: E402  (usado em escolher_produto/gerar)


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


FONTES_DIR = BASE / "static" / "fonts"  # fontes do projeto (funcionam no Windows e no Linux/Render)


def fonte(tamanho: int, serif: bool = True) -> ImageFont.FreeTypeFont:
    candidatos = [
        str(FONTES_DIR / ("Fraunces-600.ttf" if serif else "Outfit-600.ttf")),
        str(FONTES_DIR / ("Fraunces-900.ttf" if serif else "Outfit-700.ttf")),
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


def foto_post(slug: str, w: int, h: int) -> Image.Image:
    """Foto real (fotos_produtos) se existir; senao, arte limpa com a logomarca
    (sem nome nem marca duplicados — o texto fica só na faixa de baixo)."""
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        p = BASE / "fotos_produtos" / f"{slug}{ext}"
        if p.exists():
            foto = Image.open(p).convert("RGB")
            # center-crop (igual ao object-cover do card do site): preenche
            # 1080x1080 sem distorcer fotos que nao sao quadradas
            fw, fh = foto.size
            escala = max(w / fw, h / fh)
            foto = foto.resize((round(fw * escala), round(fh * escala)),
                               Image.LANCZOS)
            x = (foto.width - w) // 2
            y = (foto.height - h) // 2
            return foto.crop((x, y, x + w, y + h))
    # arte limpa: gradiente creme suave + logomarca central
    img = Image.new("RGB", (w, h), CREAM)
    dd = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        cor = tuple(int(CREAM[i] + (238 - CREAM[i]) * t * 0.55) for i in range(3))
        dd.line([(0, y), (w, y)], fill=cor)
    esc = (min(w, h) * 0.30) / 29  # arco com ~30% da menor dimensão (com respiro)
    desenhar_logo(img, w // 2, h // 2, esc)
    return img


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
    """Logomarca da GIGI (espiga igual ao logo-simbolo.svg) — aqui em 'cor'
    (creme) sobre a faixa verde, com folhas douradas e sem o arco."""
    desenhar_logo(img, cx, cy, escala, cor_graos=cor, cor_folhas=OURO, com_arco=False)


def _ultimo_postado() -> tuple[str, str]:
    """Último produto postado COM SUCESSO, lendo o histórico de posts no banco
    (config 'post_historico', gravado pelo app a cada publicação).
    Retorna (slug, nome) — ("", "") se ainda não há histórico."""
    try:
        hist = json.loads(db.get_config("post_historico", "[]"))
    except Exception:
        return "", ""
    if not isinstance(hist, list):
        return "", ""
    for entry in hist:
        if isinstance(entry, dict) and entry.get("ok"):
            return str(entry.get("slug") or ""), str(entry.get("produto") or "")
    return "", ""


def escolher_produto() -> tuple[dict, str, list, int]:
    """Avanca a rotacao e escolhe um produto que AINDA NAO postou hoje (BRT)
    e que NAO e o ultimo postado com sucesso (historico) — assim nao repete o
    post anterior. Se todos os ativos ja postaram hoje (ou so ha 1 produto),
    repete o da rotacao."""
    produtos = produtos_do_banco()
    n = len(produtos)
    idx = rotacao()  # ja avanca e persiste
    hoje = (datetime.now(timezone.utc) - timedelta(hours=3)).strftime("%Y-%m-%d")
    try:
        feitos = json.loads(db.get_config(f"post_produtos_{hoje}", "[]"))
    except Exception:
        feitos = []
    if not isinstance(feitos, list):
        feitos = []
    ultimo_slug, ultimo_nome = _ultimo_postado()

    def bloqueado(p: dict) -> bool:
        if p["slug"] in feitos:
            return True
        if ultimo_slug and p["slug"] == ultimo_slug:
            return True
        if ultimo_nome and p.get("nome") == ultimo_nome:
            return True
        return False

    for k in range(n):
        cand = produtos[(idx + k) % n]
        if not bloqueado(cand):
            if k > 0:
                db.set_rotacao((idx + k) % n)
                idx = (idx + k) % n
            return cand, hoje, feitos, idx
    return produtos[idx % n], hoje, feitos, idx


def gerar() -> tuple[Path, Path, dict]:
    produto, hoje, feitos, idx = escolher_produto()
    slug = produto["slug"]
    feitos = list(feitos)
    if slug not in feitos:
        feitos.append(slug)
    db.set_config(f"post_produtos_{hoje}", json.dumps(feitos))

    S = 1080
    img = Image.new("RGB", (S, S), CREAM)
    d = ImageDraw.Draw(img)

    # borda fina dourada
    d.rectangle([18, 18, S - 18, S - 18], outline=OURO, width=4)

    # foto do produto (parte de cima, com respiro)
    fw, fh = S - 96, int((S - 96) * 0.74)
    foto = foto_post(slug, fw, fh)
    foto = arredondar(foto, 36).convert("RGB")
    img.paste(foto, (48, 48))

    # faixa inferior — mais alta, com respiro nas laterais e entre as linhas
    base_y = 48 + fh + 24
    faixa_h = S - 48 - base_y
    d.rounded_rectangle([48, base_y, S - 48, S - 48], radius=30, fill=VERDE)
    cy_faixa = base_y + faixa_h // 2

    # espiguinha da marca, centrada verticalmente na faixa
    desenhar_trigo_pequeno(img, 124, cy_faixa, 2.0, CREAM)

    # linha 1: nome (com 48px de folga à direita)
    nome = produto["nome"]
    f_nome = fonte(52)
    if d.textlength(nome, font=f_nome) > (S - 48) - 200 - 48:
        f_nome = fonte(42)
    d.text((200, base_y + 26), nome, font=f_nome, fill=CREAM)

    # linha 2: preço à esquerda + CTA à direita, na MESMA linha
    # (a linha do nome termina antes desta — nunca há sobreposição)
    y2 = base_y + 112
    from automacao.legendas import preco_exibicao
    preco_txt = f"R$ {preco_exibicao(produto):.2f}".replace(".", ",")
    d.text((200, y2), preco_txt, font=fonte_legivel(40), fill=OURO)
    f_cta = fonte_legivel(30)
    cta = "Peça pelo link na bio · SÓ PIX"
    # recuo de 48px da borda da faixa (longe do raio de 30 do canto)
    d.text((S - 96 - d.textlength(cta, font=f_cta), y2 + 6), cta, font=f_cta, fill=CREAM)

    # selo "artesanal" no canto da foto (com margem de 24px dentro dela)
    f_selo = fonte_legivel(28)
    selo = "100% ARTESANAL"
    sw = d.textlength(selo, font=f_selo) + 36
    d.rounded_rectangle([S - 48 - 24 - sw, 72, S - 48 - 24, 122], radius=25, fill=TERRACOTA)
    d.text((S - 48 - 24 - sw + 18, 82), selo, font=f_selo, fill=(255, 255, 255))

    # carimbo UNGICO (hora de Brasilia) usado por imagem E legenda: os dois arquivos
    # do mesmo post carregam a mesma data+hora — nunca dessincronizam
    agora_br = datetime.now(timezone.utc) - timedelta(hours=3)
    hoje = agora_br.strftime("%Y%m%d")
    horamin = agora_br.strftime("%H%M%S")  # com segundos: mesmo produto 2x no mesmo dia nao colide
    # nome unico por post (varios posts no mesmo dia nao se sobrescrevem)
    nome_img = f"post_{hoje}_{horamin}_{slug}.jpg"
    img_path = OUT / nome_img
    img.save(img_path, quality=92)
    img.save(OUT / "post_hoje.jpg", quality=92)
    img.save(POSTS_STATIC / nome_img, quality=92)   # nome unico: cada post tem sua imagem publica
    img.save(POSTS_STATIC / "post_hoje.jpg", quality=92)

    # guarda a imagem no banco tambem: no Render o disco e efemero e a Meta
    # precisa baixar de uma URL publica estavel (servida por /midia/{nome})
    import io
    import db as _db
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    _db.salvar_imagem_post(nome_img, buf.getvalue())

    legenda = legenda_completa(idx, produto)
    # nome unico por post (igual ao da imagem): varios posts no mesmo dia
    # NAO se sobrescrevem — cada post guarda a propria legenda
    leg_path = OUT / f"legenda_{hoje}_{horamin}_{slug}.txt"
    leg_path.write_text(legenda, encoding="utf-8")
    (OUT / "legenda_hoje.txt").write_text(legenda, encoding="utf-8")

    print(f"✅ Post gerado: {img_path.name}  (produto: {produto['nome']})")
    print(f"📝 Legenda pronta: {leg_path.name}")
    return img_path, leg_path, produto


if __name__ == "__main__":
    gerar()
