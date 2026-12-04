"""Publica o post do dia no Instagram via API OFICIAL da Meta (Graph API).

Requisitos (gratuitos):
  - conta do Instagram PROFISSIONAL (Business/Creator) — ver README_INSTAGRAM.md
  - token de acesso de longa duração com permissão instagram_content_publish
  - a imagem precisa estar em uma URL pública (o proprio site serve: SITE_URL)

Config no .env:
  IG_USER_ID=17841...        (ID da conta profissional)
  IG_ACCESS_TOKEN=EAAG...
  SITE_URL=https://seu-site.onrender.com

Rode depois do gerar_post.py:
    python automacao/gerar_post.py
    python automacao/publicar_instagram.py

⚠️ IMPORTANTE: automação com login/senha (bibliotecas como instagrapi)
viola os Termos de Uso do Instagram e resulta em bloqueio/banimento da conta.
O caminho seguro e gratuito é este (API oficial) ou agendar grátis no
Meta Business Suite (studio.facebook.com).
"""
from __future__ import annotations

import os
import sys
import time
import urllib.parse
import urllib.request
import json
from pathlib import Path

# console do Windows (cp932/cp1252) nao aguenta emoji/acento: imprime com fallback
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))


def carregar_env() -> None:
    env = BASE / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def http(url: str, data: dict | None = None):
    if data is not None:
        data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        # inclui o corpo do erro da Meta (sem logar a URL com token)
        corpo = e.read().decode(errors="replace")[:600]
        raise RuntimeError(f"HTTP {e.code} em {url.split('?')[0]}: {corpo}") from e


def main(image_name: str = "post_hoje.jpg") -> None:
    carregar_env()
    ig_user = os.getenv("IG_USER_ID", "").strip()
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    # no Render, se SITE_URL nao estiver setada, usa a URL publica automatica
    # (RENDER_EXTERNAL_URL) — senao a Meta nao consegue baixar a imagem do post
    site = (os.getenv("SITE_URL") or os.getenv("RENDER_EXTERNAL_URL")
            or "http://localhost:8000").rstrip("/")

    img = BASE / "automacao" / "out" / "post_hoje.jpg"
    # legenda DO post que esta sendo publicado: espelha o nome da imagem
    # (post_20261204_145434_slug.jpg -> legenda_20261204_145434_slug.txt).
    # Se o arquivo unico nao existir (posts antigos), cai no legenda_hoje.txt
    stem = Path(image_name).stem
    leg = BASE / "automacao" / "out" / f"legenda_{stem[len('post_'):]}.txt" if stem.startswith("post_") else None
    if not leg or not leg.exists():
        leg = BASE / "automacao" / "out" / "legenda_hoje.txt"
    if not img.exists() or not leg.exists():
        print("❌ Rode antes: python automacao/gerar_post.py")
        return
    if not ig_user or not token:
        print("⚠️  IG_USER_ID / IG_ACCESS_TOKEN não configurados no .env")
        print("   Siga automacao/README_INSTAGRAM.md para obter o token (conta profissional).")
        print(f"   Post pronto para publicar manualmente: {img}")
        print(f"   Legenda pronta: {leg}")
        return

    # imagem servida por /midia/{nome} (vem do banco — estavel no Render)
    image_url = f"{site}/midia/{image_name}"
    print(f"🔗 image_url usada: {image_url}")
    caption = leg.read_text(encoding="utf-8")
    print(f"📤 Criando container de midia... imagem: {image_url}")

    # retry: no Render free o cold start pode fazer a Meta nao conseguir baixar
    # a imagem na primeira tentativa (erro 9004 "obter a mídia") — espera e tenta de novo
    creation_id = None
    ultimo_erro = None
    for tentativa in range(1, 4):
        try:
            r = http(f"https://graph.facebook.com/v21.0/{ig_user}/media", {
                "image_url": image_url,
                "caption": caption[:2200],
                "access_token": token,
            })
            creation_id = r.get("id")
            break
        except RuntimeError as e:
            ultimo_erro = e
            msg = str(e)
            if "9004" in msg or "midia" in msg.lower():
                print(f"   tentativa {tentativa}/3 falhou ao baixar a midia; aguardando 5s...")
                time.sleep(5)
                continue
            raise
    if not creation_id:
        print("❌ Falha ao criar midia:", ultimo_erro)
        return

    # espera o processamento
    for _ in range(20):
        info = http(f"https://graph.facebook.com/v21.0/{creation_id}?fields=status_code&access_token={token}")
        status = info.get("status_code")
        print("   status:", status)
        if status in ("FINISHED", "ERROR"):
            break
        time.sleep(3)

    r = http(f"https://graph.facebook.com/v21.0/{ig_user}/media_publish", {
        "creation_id": creation_id,
        "access_token": token,
    })
    if r.get("id"):
        print(f"✅ Publicado no Instagram! media_id={r['id']}")
        return r["id"]
    print("❌ Falha ao publicar:", r)
    return None


if __name__ == "__main__":
    main()
