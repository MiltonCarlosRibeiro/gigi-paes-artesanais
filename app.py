"""GIGI Pães Artesanais — vitrine + pedidos com pagamento 100% PIX.

App leve em FastAPI: roda local com SQLite e sobe gratis no Render/Vercel.
Fluxo: cliente monta o carrinho no navegador -> finaliza -> recebe QR Code PIX
estatico (BR Code, sem API) -> confirma pelo WhatsApp com o codigo do pedido.
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request, Form, Response, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from itsdangerous import URLSafeSerializer, BadSignature

import db
import pix
import email_smtp
from produtos import HORA_CORTE, HORA_FORNADA

BASE_DIR = Path(__file__).resolve().parent


# ---------- .env manual (sem dependencia externa) ----------
def carregar_env() -> None:
    env = BASE_DIR / ".env"
    if not env.exists():
        return
    for linha in env.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        k, v = linha.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


carregar_env()
db.init_db(seed=True)

app = FastAPI(title="GIGI Pães Artesanais")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.mount("/fotos", StaticFiles(directory=str(BASE_DIR / "fotos_produtos")), name="fotos")

QR_DIR = BASE_DIR / "data" / "qrcodes"
QR_DIR.mkdir(parents=True, exist_ok=True)

_signer = URLSafeSerializer(os.getenv("ADMIN_SENHA", "gigi123") + "|gigi")


# ---------- helpers ----------
def config_site() -> dict:
    return {
        "pix_chave": os.getenv("PIX_CHAVE") or db.get_config("pix_chave", ""),
        "pix_nome": os.getenv("PIX_NOME", "GIGI paes artesanais"),
        "pix_cidade": os.getenv("PIX_CIDADE", "Sao Paulo"),
        "whatsapp": os.getenv("WHATSAPP_NUMERO") or db.get_config("whatsapp", ""),
        "site_url": os.getenv("SITE_URL", "http://localhost:8000").rstrip("/"),
        "aviso_pix": db.get_config("aviso_pix"),
        "endereco_retirada": db.get_config("endereco_retirada", "Rua Vitória Giubina Scomparin, 45 — Santa Bárbara d'Oeste/SP — CEP 13455-697"),
        "email_contato": os.getenv("EMAIL_CONTATO", "gigipaesartesanais@gmail.com"),
        "hora_corte": HORA_CORTE,
        "hora_fornada": HORA_FORNADA,
    }


def proxima_fornada() -> str:
    """Regra de corte: pedidos ate 22h -> fornada de amanha as 6h."""
    agora = datetime.now()
    if agora.hour < HORA_CORTE:
        return "amanhã às 6h"
    return "depois de amanhã às 6h"


def foto_produto(slug: str) -> str:
    """Usa foto real em fotos_produtos/{slug}.jpg se existir; senao, placeholder."""
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        if (BASE_DIR / "fotos_produtos" / f"{slug}{ext}").exists():
            return f"/fotos/{slug}{ext}"
    return f"/static/img/produtos/{slug}.jpg"


def context_base(request: Request) -> dict:
    cfg = config_site()
    return {
        "request": request,
        "cfg": cfg,
        "proxima_fornada": proxima_fornada(),
        "agora": datetime.now(),
    }


def admin_logado(request: Request) -> bool:
    try:
        return _signer.loads(request.cookies.get("gigi_admin", "")) == "ok"
    except BadSignature:
        return False


def so_digitos(s: str) -> str:
    return re.sub(r"\D", "", s or "")


# ---------- rotas publicas ----------
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    produtos = db.listar_produtos()
    for p in produtos:
        p["foto"] = foto_produto(p["slug"])
    ctx = context_base(request)
    ctx["produtos"] = produtos
    ctx["destaques"] = [p for p in produtos if p["tag"]][:3]
    return templates.TemplateResponse("index.html", ctx)


@app.get("/nossa-historia", response_class=HTMLResponse)
def historia(request: Request):
    return templates.TemplateResponse("historia.html", context_base(request))


@app.get("/checkout", response_class=HTMLResponse)
def checkout(request: Request):
    return templates.TemplateResponse("checkout.html", context_base(request))


@app.get("/api/produtos")
def api_produtos():
    produtos = db.listar_produtos()
    for p in produtos:
        p["foto"] = foto_produto(p["slug"])
    return {"produtos": produtos, "proxima_fornada": proxima_fornada(),
            "hora_corte": HORA_CORTE, "aviso_pix": config_site()["aviso_pix"]}


@app.post("/api/pedido")
async def api_pedido(request: Request):
    body = await request.json()
    nome = (body.get("nome") or "").strip()
    whatsapp = so_digitos(body.get("whatsapp") or "")
    tipo = body.get("tipo") or "entrega"
    endereco = (body.get("endereco") or "").strip()
    bairro = (body.get("bairro") or "").strip()
    observacao = (body.get("observacao") or "").strip()
    itens = body.get("itens") or []

    if not nome or len(whatsapp) < 10:
        return JSONResponse({"erro": "Informe nome e WhatsApp válidos."}, status_code=400)
    if not itens:
        return JSONResponse({"erro": "Seu carrinho está vazio."}, status_code=400)
    if tipo == "entrega" and not endereco:
        return JSONResponse({"erro": "Informe o endereço para entrega."}, status_code=400)

    detalhes, total = [], 0.0
    for item in itens:
        slug, qtd = item.get("slug"), int(item.get("qtd", 0))
        if qtd <= 0:
            continue
        p = db.produto_por_slug(slug)
        if not p or not p["ativo"]:
            return JSONResponse({"erro": f"Produto indisponível: {slug}"}, status_code=400)
        if qtd > p["estoque"]:
            return JSONResponse(
                {"erro": f"{p['nome']}: temos apenas {p['estoque']} unidades na fornada."},
                status_code=409)
        detalhes.append({"slug": slug, "nome": p["nome"], "preco": p["preco"], "qtd": qtd})
        total += p["preco"] * qtd

    if not detalhes:
        return JSONResponse({"erro": "Carrinho inválido."}, status_code=400)

    total = round(total, 2)
    pedido = db.criar_pedido({
        "nome": nome, "whatsapp": whatsapp, "tipo": tipo, "endereco": endereco,
        "bairro": bairro, "observacao": observacao,
        "itens_json": json.dumps(detalhes, ensure_ascii=False), "total": total,
    })
    codigo = pedido["codigo"]
    # baixa do estoque do freezer
    for d in detalhes:
        p = db.produto_por_slug(d["slug"])
        db.atualizar_estoque(d["slug"], max(0, p["estoque"] - d["qtd"]))

    # notifica o Milton por e-mail (no-op se EMAIL_APP_PASSWORD nao configurado)
    try:
        email_smtp.notificar_pedido(pedido, detalhes)
    except Exception as e:
        print(f"[email] erro ignorado: {e}")

    cfg = config_site()
    payload = pix.gerar_payload_pix(
        chave=cfg["pix_chave"] or "CHAVE_PIX_NAO_CONFIGURADA",
        nome=cfg["pix_nome"], cidade=cfg["pix_cidade"],
        valor=total, txid=codigo.replace("-", "")[:25], descricao=f"Pedido {codigo}")

    # salva QR do pedido em disco para servir de forma estatica
    qr_png = pix.gerar_qr_png(payload)
    (QR_DIR / f"{codigo}.png").write_bytes(qr_png)

    numero_wa = cfg["whatsapp"] or "5500000000000"
    msg = (f"Oi, GIGI! 👋 Fiz o pedido *{codigo}* pelo site: "
           f"{len(detalhes)} item(ns), total *R$ {total:.2f}*. "
           f"Paguei pelo PIX (comprovante em anexo). Entrega: {tipo}.")
    wa_url = f"https://wa.me/{numero_wa}?text={__import__('urllib.parse', fromlist=['quote']).quote(msg)}"

    return {
        "codigo": codigo,
        "total": total,
        "itens": detalhes,
        "pix_payload": payload,
        "pix_qr": f"/pix/qr/{codigo}.png",
        "whatsapp_url": wa_url,
        "acompanhar": f"/acompanhar/{codigo}",
        "proxima_fornada": proxima_fornada(),
    }


@app.get("/pix/qr/{codigo}.png")
def pix_qr(codigo: str):
    arq = QR_DIR / f"{codigo}.png"
    if not arq.exists():
        return Response(status_code=404)
    return FileResponse(arq, media_type="image/png",
                        headers={"Cache-Control": "public, max-age=86400"})


@app.get("/acompanhar/{codigo}", response_class=HTMLResponse)
def acompanhar(request: Request, codigo: str):
    pedido = db.buscar_pedido(codigo.upper())
    if not pedido:
        return templates.TemplateResponse("404.html", {**context_base(request), "codigo": codigo},
                                          status_code=404)
    pedido["itens_lista"] = json.loads(pedido["itens"])
    cfg = config_site()
    pix_payload = pix.gerar_payload_pix(
        chave=cfg["pix_chave"] or "CHAVE_PIX_NAO_CONFIGURADA",
        nome=cfg["pix_nome"], cidade=cfg["pix_cidade"], valor=pedido["total"],
        txid=pedido["codigo"].replace("-", "")[:25], descricao=f"Pedido {pedido['codigo']}")
    import urllib.parse
    msg = (f"Oi, GIGI! Fiz o pedido *{pedido['codigo']}* pelo site. "
           f"Total R$ {pedido['total']:.2f}. Segue o comprovante do PIX em anexo. "
           f"{pedido['tipo'].capitalize()}.")
    wa = f"https://wa.me/{cfg['whatsapp'] or '5500000000000'}?text={urllib.parse.quote(msg)}"
    ctx = context_base(request)
    ctx["pedido"] = pedido
    ctx["pix_payload"] = pix_payload
    ctx["whatsapp_url"] = wa
    return templates.TemplateResponse("acompanhar.html", ctx)


# ---------- admin ----------
@app.get("/admin", response_class=HTMLResponse)
def admin_home(request: Request):
    if admin_logado(request):
        return RedirectResponse("/admin/pedidos")
    return templates.TemplateResponse("admin/login.html", context_base(request))


@app.post("/admin/login")
def admin_login(senha: str = Form(...)):
    if senha == os.getenv("ADMIN_SENHA", "gigi123"):
        resp = RedirectResponse("/admin/pedidos")
        resp.set_cookie("gigi_admin", _signer.dumps("ok"), httponly=True, max_age=86400 * 7)
        return resp
    return RedirectResponse("/admin?erro=1")


@app.get("/admin/logout")
def admin_logout():
    resp = RedirectResponse("/admin")
    resp.delete_cookie("gigi_admin")
    return resp


@app.get("/admin/pedidos", response_class=HTMLResponse)
def admin_pedidos(request: Request):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    pedidos = db.listar_pedidos()
    for p in pedidos:
        p["itens_lista"] = json.loads(p["itens"])
    produtos = db.listar_produtos(ativos_apenas=False)
    ctx = context_base(request)
    ctx.update({"pedidos": pedidos, "produtos": produtos, "status_opcoes":
                ["aguardando_pagamento", "pago", "em_producao", "saiu_para_entrega", "entregue", "cancelado"]})
    return templates.TemplateResponse("admin/pedidos.html", ctx)


@app.post("/admin/pedido/{codigo}/status")
def admin_muda_status(request: Request, codigo: str, status: str = Form(...)):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    db.mudar_status(codigo.upper(), status)
    return RedirectResponse("/admin/pedidos#" + codigo.upper())


@app.post("/admin/produto/{slug}/estoque")
def admin_estoque(request: Request, slug: str, estoque: int = Form(...)):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    db.atualizar_estoque(slug, max(0, estoque))
    return RedirectResponse("/admin/pedidos#estoque")


@app.get("/admin/produtos", response_class=HTMLResponse)
def admin_produtos(request: Request):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    ctx = context_base(request)
    ctx["produtos"] = db.listar_produtos(ativos_apenas=False)
    return templates.TemplateResponse("admin/produtos.html", ctx)


@app.post("/admin/produto/novo")
async def admin_produto_novo(request: Request, nome: str = Form(...), descricao: str = Form(""),
                              preco: float = Form(...), peso: str = Form(""), tag: str = Form(""),
                              estoque: int = Form(0)):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    slug = db.criar_produto({"nome": nome, "descricao": descricao, "preco": preco,
                             "peso": peso, "tag": tag, "estoque": estoque})
    return RedirectResponse(f"/admin/produtos#{slug}")


@app.post("/admin/produto/{slug}/editar")
async def admin_produto_editar(request: Request, slug: str, nome: str = Form(...),
                               descricao: str = Form(""), preco: float = Form(...),
                               peso: str = Form(""), tag: str = Form(""), estoque: int = Form(0),
                               ordem: int = Form(0), ativo: str = Form("")):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    db.atualizar_produto(slug, {"nome": nome, "descricao": descricao, "preco": preco,
                                "peso": peso, "tag": tag, "estoque": estoque, "ordem": ordem,
                                "ativo": ativo == "on"})
    return RedirectResponse(f"/admin/produtos#{slug}")


@app.post("/admin/produtos/regerar_imagens")
def admin_regerar_imagens(request: Request):
    """Regenera os cards placeholder lendo os produtos atuais do banco."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    from scripts.gerar_imagens import main as gerar
    gerar()
    return RedirectResponse("/admin/produtos#imagens")


@app.post("/admin/produto/{slug}/deletar")
def admin_produto_deletar(request: Request, slug: str):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    db.deletar_produto(slug)
    return RedirectResponse("/admin/produtos")


@app.post("/admin/produto/{slug}/foto")
async def admin_produto_foto(request: Request, slug: str, foto: UploadFile = File(...)):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    from PIL import Image
    import io
    dados = await foto.read()
    img = Image.open(io.BytesIO(dados)).convert("RGB")
    img.save(BASE_DIR / "fotos_produtos" / f"{slug}.jpg", quality=88)
    return RedirectResponse(f"/admin/produtos#{slug}")


@app.post("/admin/config")
def admin_config(request: Request, pix_chave: str = Form(""), whatsapp: str = Form("")):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    if pix_chave.strip():
        db.set_config("pix_chave", pix_chave.strip())
        os.environ["PIX_CHAVE"] = pix_chave.strip()
    if whatsapp.strip():
        db.set_config("whatsapp", so_digitos(whatsapp))
        os.environ["WHATSAPP_NUMERO"] = so_digitos(whatsapp)
    return RedirectResponse("/admin/pedidos#config")


@app.get("/api/health")
def health():
    return {"ok": True, "hora": time.strftime("%Y-%m-%d %H:%M:%S")}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)), reload=True)
