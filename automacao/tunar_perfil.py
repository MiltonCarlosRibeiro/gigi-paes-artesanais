"""Tuna o perfil do Instagram via API OFICIAL (Graph API) — sem senha, só com token.

O que faz com o token (conta profissional vinculada):
  - atualiza a BIO (biography) do perfil
  - lista a conta profissional vinculada (IG_USER_ID)

O que NAO faz (a Meta nao deixa / nao e seguro):
  - trocar foto de perfil por API na conta pessoal — use perfil_instagram.png no app (30s)
  - qualquer coisa com login/senha — NUNCA (banimento)

Config no .env:
  IG_ACCESS_TOKEN=EAAG...   (token longo de pagina/usuario com instagram_manage_profile)
  IG_USER_ID=17841...       (opcional; se vazio, descobre via /me/accounts)

Rode: python automacao/tunar_perfil.py
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

BIO = """🍞 Pães artesanais de fermentação natural
👨‍🍳 Milton & Camila — receita de família italiana
⏰ Fornada todo dia às 6h (pedidos até 22h)
💳 Pagamento SOMENTE via PIX — sem taxa de app
👇 Cardápio e pedidos no link abaixo"""


def carregar_env() -> None:
    env = BASE / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def http(url: str, data: dict | None = None, method: str | None = None):
    if data is not None:
        data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=data, method=method or ("POST" if data else "GET"))
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def main() -> None:
    carregar_env()
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    if not token:
        print("⚠️  IG_ACCESS_TOKEN vazio no .env — gere no Graph API Explorer (veja README_INSTAGRAM.md, passo 4).")
        print("   Nada foi alterado. A bio pronta para copiar está em automacao/perfil_pronto.md")
        return

    ig_user = os.getenv("IG_USER_ID", "").strip()
    if not ig_user:
        contas = http(f"https://graph.facebook.com/v21.0/me/accounts?fields=instagram_business_account&access_token={token}")
        try:
            ig_user = contas["data"][0]["instagram_business_account"]["id"]
            print(f"🔎 Conta profissional descoberta: {ig_user}")
        except Exception:
            print("❌ Não achei conta profissional vinculada. Vincule uma Página do Facebook à conta profissional primeiro.")
            print(json.dumps(contas, indent=2)[:600])
            return

    # atualiza a bio
    r = http(f"https://graph.facebook.com/v21.0/{ig_user}", {
        "biography": BIO,
        "access_token": token,
    }, method="POST")
    if r.get("success"):
        print("✅ Bio atualizada via API oficial!")
    else:
        print("❌ Falha ao atualizar bio:", r)

    print("\n📌 Próximos passos manuais (30s no app):")
    print("   1. Foto de perfil: automacao/out/perfil/")
    print("      → perfil_instagram.png (gere com: python scripts/gerar_perfil_instagram.py)")
    print("   2. Destaques com as capas: capa_cardapio.png, capa_nossa_historia.png,")
    print("      capa_como_pedir.png, capa_avaliacoes.png")
    print("   3. Fixe o post: post_fixado_cardapio.png")


if __name__ == "__main__":
    main()
