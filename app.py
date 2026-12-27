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
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import FastAPI, Request, Form, Response, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from itsdangerous import URLSafeSerializer, URLSafeTimedSerializer, BadSignature, SignatureExpired

import db
import pix
import email_smtp
import urllib.parse
from produtos import HORA_CORTE, HORA_FORNADA

BASE_DIR = Path(__file__).resolve().parent

# versao do front para cache-busting de /static (?v=...): derived do hash do git se houver
def _versao_app() -> str:
    try:
        import subprocess
        h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=BASE_DIR,
                           capture_output=True, text=True, timeout=5).stdout.strip()
        if h:
            return h
    except Exception:
        pass
    return str(int(time.time()))

APP_VERSION = _versao_app()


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

def _br_data(s: str) -> str:
    """2026-11-29 07:51:55 -> 29/11/2026 07:51 (dd/mm/yyyy)."""
    s = (s or "").strip()
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":
        return f"{s[8:10]}/{s[5:7]}/{s[0:4]}" + s[10:]
    return s
templates.env.filters["br_data"] = _br_data


def _brl(v) -> str:
    """14.0 -> '14,00' (moeda BR)."""
    return f"{float(v or 0):.2f}".replace(".", ",")
templates.env.filters["brl"] = _brl
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.mount("/fotos", StaticFiles(directory=str(BASE_DIR / "fotos_produtos")), name="fotos")

QR_DIR = BASE_DIR / "data" / "qrcodes"
QR_DIR.mkdir(parents=True, exist_ok=True)

_signer = URLSafeSerializer(os.getenv("ADMIN_SENHA", "gigi123") + "|gigi")


# ---------- helpers ----------
def config_site() -> dict:
    return {
        "pix_chave": db.get_config("pix_chave") or os.getenv("PIX_CHAVE", ""),
        "pix_tipo": db.get_config("pix_tipo", "aleatoria"),
        "pix_nome": db.get_config("pix_nome") or os.getenv("PIX_NOME", "GIGI paes artesanais"),
        "pix_cidade": db.get_config("pix_cidade") or os.getenv("PIX_CIDADE", "Sao Paulo"),
        "whatsapp": db.get_config("whatsapp") or os.getenv("WHATSAPP_NUMERO", ""),
        "site_url": os.getenv("SITE_URL", "http://localhost:8000").rstrip("/"),
        "aviso_pix": db.get_config("aviso_pix"),
        "endereco_retirada": db.get_config("endereco_retirada", "Rua Vitória Giubina Scomparin, 45 — Santa Bárbara d'Oeste/SP — CEP 13455-697"),
        "email_contato": os.getenv("EMAIL_CONTATO", "gigipaesartesanais2@gmail.com"),
        "hora_corte": HORA_CORTE,
        "hora_fornada": HORA_FORNADA,
    }


def agora_br() -> datetime:
    """Hora de Brasilia (o servidor do Render roda em UTC, 3h a mais)."""
    return datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=3)


def proxima_fornada() -> str:
    """Regra de corte: pedidos ate 22h (Brasilia) -> fornada de amanha as 6h."""
    agora = agora_br()
    if agora.hour < HORA_CORTE:
        return "amanhã às 6h"
    return "depois de amanhã às 6h"


def foto_produto(slug: str) -> str:
    """Usa foto real em fotos_produtos/{slug}.jpg se existir; senao, placeholder."""
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        if (BASE_DIR / "fotos_produtos" / f"{slug}{ext}").exists():
            return f"/fotos/{slug}{ext}"
    if (BASE_DIR / "static" / "img" / "produtos" / f"{slug}.jpg").exists():
        return f"/static/img/produtos/{slug}.jpg"
    return "/static/img/logo-simbolo.svg"  # fallback seguro (nunca imagem quebrada)


def _gerar_card(slug: str, nome: str, tag: str = "") -> None:
    """Gera a imagem placeholder do card (logo + nome). Best-effort: nunca derruba o POST."""
    try:
        from scripts.gerar_imagens import card_produto
        card_produto(slug, nome, tag=tag)
    except Exception as e:
        print(f"[card] nao gerou imagem de {slug}: {e}")


def context_base(request: Request) -> dict:
    cfg = config_site()
    return {
        "request": request,
        "cfg": cfg,
        "proxima_fornada": proxima_fornada(),
        "agora": datetime.now(),
        # versao do front para cache-busting (?v=...): troca a cada deploy com mudanca no static
        "app_v": APP_VERSION,
    }


def admin_logado(request: Request) -> bool:
    try:
        return _signer.loads(request.cookies.get("gigi_admin", "")) == "ok"
    except BadSignature:
        return False


def so_digitos(s: str) -> str:
    return re.sub(r"\D", "", s or "")


def _num_br(valor, default: float = 0.0):
    """Form do admin aceita '12,00' ou '12.00' (e vazio = default).
    Retorna float, ou None se o valor for invalido (nada de 422 cru)."""
    if valor is None:
        return default
    s = str(valor).strip().replace("R$", "").replace(" ", "").replace("\u00a0", "")
    if s.endswith("."):
        s = s[:-1]
    s = s.replace(",", ".")
    if s in ("", "-", "+", "."):
        return default
    try:
        return float(s)
    except ValueError:
        return None


def _int_br(valor, default: int = 0):
    n = _num_br(valor, None) if valor not in (None, "") else default
    if n is None:
        return None
    return int(n)


def mascara_whatsapp(s: str) -> str:
    """Formata para exibicao no padrao BR: (19) 9.8262-7086."""
    d = so_digitos(s)
    if len(d) >= 11:
        d = d[-11:]
    if len(d) == 11:
        return f"({d[:2]}){d[2]}.{d[3:7]}.{d[7:]}"
    if len(d) == 10:
        return f"({d[:2]}){d[2:6]}.{d[6:]}"
    return s or ""


def endereco_completo(pedido: dict) -> str:
    partes = [pedido.get("endereco", ""), pedido.get("numero", ""),
              pedido.get("complemento", ""), pedido.get("bairro", ""),
              pedido.get("cidade", "")]
    return ", ".join(p for p in partes if p)


# ---------- modo bloqueio do site (recesso / manutenção) ----------
# Ativado pelo admin em /admin/site: toda a vitrine (home, checkout, APIs de
# pedido) passa a exibir a tela de aviso. Admin, /static e /api/health seguem livres.
MODOS_BLOQUEIO = ("recesso", "manutencao")

RECESSO_MOTIVO_PADRAO = ("O Papai Noel chegou mais cedo por aqui! 🎅🎄 A GIGI entrou em recesso "
                         "de fim de ano para recarregar as energias e voltar com a fornada "
                         "ainda mais quentinha!")
RECESSO_GRATIDAO_PADRAO = ("Obrigado por um ano incrível! 🥖💚 Cada pão que saiu do nosso forno "
                           "levou um pedacinho do carinho de vocês. Feliz Natal e um Ano Novo "
                           "ainda mais delicioso! 🎄✨")
RECESSO_MOTIVACAO_PADRAO = ("Que o próximo ano venha repleto de saúde, paz e muitas mesas "
                            "compartilhadas. Conte sempre com a gente! ✨🎉🥖")
MANUTENCAO_MSG_PADRAO = ("Nosso site está em manutenção para atendê-lo ainda melhor. "
                         "Voltamos em instantes! 🛠️")
MANUTENCAO_MOTIVACAO_PADRAO = ("A boa massa precisa de tempo para fermentar — e um bom site "
                               "também! 💪😊 Obrigado pela paciência.")


def _dados_bloqueio() -> dict:
    """Lê o modo de bloqueio configurado no admin (vazio/0 = site no ar).
    Textos vazios caem nos padrões acima."""
    modo = db.get_config("modo_bloqueio", "0")
    if modo not in MODOS_BLOQUEIO:
        return {"ativo": False, "modo": "0"}
    return {
        "ativo": True,
        "modo": modo,
        "data_inicio": db.get_config("recesso_data_inicio", ""),
        "data_fim": db.get_config("recesso_data_fim", ""),
        "motivo": db.get_config("recesso_motivo", "") or RECESSO_MOTIVO_PADRAO,
        "gratidao": db.get_config("recesso_gratidao", "") or RECESSO_GRATIDAO_PADRAO,
        "motivacao": db.get_config("recesso_motivacao", "") or RECESSO_MOTIVACAO_PADRAO,
        "msg_manutencao": db.get_config("manutencao_mensagem", "") or MANUTENCAO_MSG_PADRAO,
        "motivacao_manutencao": db.get_config("manutencao_motivacao", "") or MANUTENCAO_MOTIVACAO_PADRAO,
    }


@app.middleware("http")
async def bloqueo_site(request: Request, call_next):
    """Com o modo recesso/manutenção ativo, TODA a vitrine é bloqueada com a tela
    de aviso (HTTP 503). Exceções: /admin, /static, /fotos, /midia e /api/health
    (o UptimeRobot precisa do health para não abrir chamado). APIs devolvem JSON."""
    path = request.url.path
    if path.startswith(("/admin", "/static", "/fotos", "/midia", "/api/health")):
        return await call_next(request)
    bloqueio = _dados_bloqueio()
    if not bloqueio["ativo"]:
        return await call_next(request)
    if path.startswith("/api/"):
        msg = ("Estamos de recesso de Natal no momento. Voltamos em breve! 🎅"
               if bloqueio["modo"] == "recesso" else
               "Estamos em manutenção no momento. Voltamos em instantes! 🛠️")
        return JSONResponse({"erro": msg}, status_code=503)
    ctx = context_base(request)
    ctx["bloqueio"] = bloqueio
    return templates.TemplateResponse("bloqueio.html", ctx, status_code=503)


def preco_efetivo(p: dict) -> float:
    """Preco com desconto aplicado (desconto em R$ abatido do preco)."""
    return round(max(0.0, float(p["preco"]) - float(p.get("desconto", 0) or 0)), 2)


def wa_link(numero: str, texto: str) -> str:
    return f"https://wa.me/{so_digitos(numero)}?text={urllib.parse.quote(texto)}"


STATUS_TEXTO = {
    "aguardando_pagamento": "aguardando pagamento (PIX)",
    "pago": "pago ✅",
    "em_producao": "em produção (na fornada)",
    "saiu_para_entrega": "saiu para entrega 🛵",
    "entregue": "entregue 🥖",
    "cancelado": "cancelado",
}


def mensagem_status_cliente(pedido: dict, status: str) -> str:
    txt = STATUS_TEXTO.get(status, status)
    msg = f"Oi, {pedido['nome']}! 🥖 Pedido *{pedido['codigo']}* da GIGI: status *{txt}*."
    if pedido.get("tipo") == "entrega" and pedido.get("endereco"):
        msg += f"\n📍 Entrega: {endereco_completo(pedido)}"
    if status == "saiu_para_entrega":
        msg += "\nSeu pão saiu quentinho da fornada, chega já já!"
    if status == "entregue":
        msg += "\n🥖 Obrigado por escolher a GIGI! Esperamos que tenha gostado. Avalie nosso trabalho respondendo nossa pesquisa rápida de satisfação. 😊"
    if status == "cancelado":
        msg += "\nPedido cancelado. Se já pagou, o estorno do PIX é feito em seguida (CDC art. 49)."
    # frase de dúvida/cancelar só aparece quando o pedido ainda pode ser cancelado
    if status not in ("entregue", "cancelado"):
        msg += "\nDúvida ou quer cancelar? Responde aqui."
    else:
        msg += "\nDúvida? Responde aqui."
    return msg


# ---------- rotas publicas ----------
def _com_foto_e_preco(produtos):
    for p in produtos:
        p["foto"] = foto_produto(p["slug"])
        p["preco_efetivo"] = preco_efetivo(p)
        p["tem_desconto"] = float(p.get("desconto", 0) or 0) > 0
    return produtos


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    produtos = _com_foto_e_preco(db.listar_produtos())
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
    produtos = _com_foto_e_preco(db.listar_produtos())
    return {"produtos": produtos, "proxima_fornada": proxima_fornada(),
            "hora_corte": HORA_CORTE, "aviso_pix": config_site()["aviso_pix"]}


@app.get("/api/cidades")
def api_cidades():
    cidades = [c["nome"] for c in db.listar_cidades(ativas_apenas=True)]
    return JSONResponse({"cidades": cidades}, headers={"Cache-Control": "no-store"})


@app.get("/api/bloqueios")
def api_bloqueios():
    """Datas (YYYY-MM-DD) que a loja NAO atende — o front desabilita no calendario.
    Só as de hoje em diante: dias bloqueados que ja passaram nao aparecem mais
    no calendario de entrega (ficam so no historico do admin)."""
    hoje = agora_br().strftime("%Y-%m-%d")
    return {"bloqueios": db.listar_bloqueios_ativos(hoje)}


@app.get("/api/cep/{cep}")
def api_cep(cep: str):
    """Consulta ViaCEP (somente Brasil). Retorna logradouro/bairro/cidade/uf ou erro."""
    import urllib.request
    d = so_digitos(cep)
    if len(d) != 8:
        return JSONResponse({"erro": "CEP inválido."}, status_code=400)
    try:
        with urllib.request.urlopen(f"https://viacep.com.br/ws/{d}/json/", timeout=8) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return JSONResponse({"erro": "Não foi possível consultar o CEP agora. Preencha manualmente."}, status_code=502)
    if dados.get("erro"):
        return JSONResponse({"erro": "CEP não encontrado."}, status_code=404)
    return {
        "cep": dados.get("cep", ""),
        "logradouro": dados.get("logradouro", ""),
        "bairro": dados.get("bairro", ""),
        "cidade": dados.get("localidade", ""),
        "uf": dados.get("uf", ""),
    }


@app.post("/api/pedido")
async def api_pedido(request: Request):
    body = await request.json()
    nome = (body.get("nome") or "").strip()
    whatsapp = so_digitos(body.get("whatsapp") or "")
    email = (body.get("email") or "").strip()
    tipo = body.get("tipo") or "entrega"
    cidade = (body.get("cidade") or "").strip()
    endereco = (body.get("endereco") or "").strip()
    numero = (body.get("numero") or "").strip()
    complemento = (body.get("complemento") or "").strip()
    bairro = (body.get("bairro") or "").strip()
    observacao = (body.get("observacao") or "").strip()
    frete = round(max(0.0, float(body.get("frete") or 0)), 2)
    data_entrega = (body.get("data_entrega") or "").strip()
    horario_entrega = (body.get("horario_entrega") or "").strip()
    itens = body.get("itens") or []

    if not nome or len(whatsapp) < 10:
        return JSONResponse({"erro": "Informe nome e WhatsApp válidos."}, status_code=400)
    if not itens:
        return JSONResponse({"erro": "Seu carrinho está vazio."}, status_code=400)
    if tipo == "entrega":
        if not cidade:
            return JSONResponse({"erro": "Selecione a cidade para entrega."}, status_code=400)
        if not endereco or not numero:
            return JSONResponse({"erro": "Informe rua e número para entrega."}, status_code=400)
        # CEP e OPCIONAL na entrega. Se vier (8 digitos), cruza com a cidade selecionada via ViaCEP.
        # cidade precisa ser uma das cidades cadastradas como atendidas
        def _norm(s: str) -> str:
            import unicodedata
            return unicodedata.normalize("NFD", (s or "").strip().lower()).encode("ascii", "ignore").decode("ascii")
        cidades_atendidas = { _norm(c["nome"]) for c in db.listar_cidades(ativas_apenas=True) }
        if _norm(cidade) not in cidades_atendidas:
            return JSONResponse({"erro": "Sua cidade não está na lista: infelizmente não atendemos por enquanto ou estamos ajustando parceiros para outras cidades. Nossa lista de cidades muda de vez em quando — obrigado pela compreensão!"}, status_code=400)
        # se veio CEP, confere se a cidade do CEP e atendida (ViaCEP). Falha na consulta nao bloqueia o pedido.
        cep_digitos = so_digitos(body.get("cep") or "")
        if len(cep_digitos) == 8:
            try:
                import urllib.request
                with urllib.request.urlopen(f"https://viacep.com.br/ws/{cep_digitos}/json/", timeout=8) as resp:
                    dados_cep = json.loads(resp.read().decode("utf-8"))
                cidade_cep = (dados_cep.get("localidade") or "").strip()
                if cidade_cep and not dados_cep.get("erro"):
                    # o endereco precisa pertencer a cidade escolhida na lista suspensa
                    if _norm(cidade_cep) != _norm(cidade):
                        return JSONResponse(
                            {"erro": f"O endereço informado parece ser de {cidade_cep}, mas você selecionou {cidade}. Ajuste a cidade na lista suspensa para continuar."},
                            status_code=400)
                    if _norm(cidade_cep) not in cidades_atendidas:
                        return JSONResponse({"erro": f"Sua cidade ({cidade_cep}) não está na lista: infelizmente não atendemos por enquanto ou estamos ajustando parceiros para outras cidades. Nossa lista de cidades muda de vez em quando — obrigado pela compreensão!"}, status_code=400)
            except Exception:
                pass
    # data de entrega/retirada: opcional, mas se vier precisa ser valida e disponivel
    if data_entrega:
        try:
            from datetime import date as _date
            d = _date.fromisoformat(data_entrega)
            if d < _date.today():
                return JSONResponse({"erro": "Escolha uma data de entrega a partir de hoje."}, status_code=400)
        except ValueError:
            return JSONResponse({"erro": "Data de entrega inválida."}, status_code=400)
        if db.data_bloqueada(data_entrega):
            return JSONResponse({"erro": "Não atendemos nessa data. Escolha outra data no calendário."}, status_code=409)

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
        mult = int(p.get("multiplo") or 1)
        if mult > 1 and qtd % mult != 0:
            return JSONResponse(
                {"erro": f"{p['nome']}: venda em lote de {mult} unidades (mínimo {mult}). Ajuste a quantidade."},
                status_code=409)
        preco_unit = preco_efetivo(p)
        if preco_unit <= 0:
            return JSONResponse(
                {"erro": f"{p['nome']}: preço zerado por desconto — ajuste o desconto no admin."},
                status_code=400)
        detalhes.append({"slug": slug, "nome": p["nome"], "preco": preco_unit,
                         "preco_original": p["preco"], "qtd": qtd})
        total += preco_unit * qtd

    if not detalhes:
        return JSONResponse({"erro": "Carrinho inválido."}, status_code=400)

    total = round(total, 2)
    # entrega tem pedido minimo de R$ 12,00 (total do carrinho, sem frete)
    if tipo == "entrega" and total < 12:
        return JSONResponse(
            {"erro": "Entrega apenas para pedidos acima de R$ 12,00. Adicione mais itens ou escolha Retirada."},
            status_code=400)
    total_pago = round(total + frete, 2)
    pedido = db.criar_pedido({
        "nome": nome, "whatsapp": whatsapp, "email": email, "tipo": tipo, "cidade": cidade,
        "endereco": endereco, "numero": numero, "complemento": complemento,
        "bairro": bairro, "observacao": observacao,
        "itens_json": json.dumps(detalhes, ensure_ascii=False), "total": total, "frete": frete,
        "data_entrega": data_entrega, "horario_entrega": horario_entrega,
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

    # envia e-mail de rastreio para o cliente (se cadastrou e-mail)
    if email:
        try:
            pedido_completo = db.buscar_pedido(codigo)
            pedido_completo["endereco_completo"] = endereco_completo(pedido_completo)
            pedido_completo["total_pago"] = db.total_com_frete(pedido_completo)
            email_smtp.enviar_rastreio_cliente(pedido_completo, detalhes)
        except Exception as e:
            print(f"[email-rastreio] erro ignorado: {e}")

    cfg = config_site()
    payload = pix.gerar_payload_pix(
        chave=cfg["pix_chave"] or "CHAVE_PIX_NAO_CONFIGURADA",
        nome=cfg["pix_nome"], cidade=cfg["pix_cidade"],
        valor=total_pago, txid=codigo.replace("-", "")[:25],
        descricao=f"Pedido {codigo}" + (" + frete" if frete else ""))

    # salva QR do pedido em disco para servir de forma estatica
    qr_png = pix.gerar_qr_png(payload)
    (QR_DIR / f"{codigo}.png").write_bytes(qr_png)

    numero_wa = cfg["whatsapp"] or "5500000000000"
    end_txt = endereco_completo(pedido) if tipo == "entrega" else "Retirada no local"
    msg = (f"Oi, GIGI! 👋 Fiz o pedido *{codigo}* pelo site: "
           f"{len(detalhes)} item(ns), subtotal *R$ {total:.2f}*"
           + (f", frete *R$ {frete:.2f}*" if frete else "")
           + f", total *R$ {total_pago:.2f}*. "
           f"Paguei pelo PIX (comprovante em anexo).\n📍 {end_txt}")
    wa_url = wa_link(numero_wa, msg)

    return {
        "codigo": codigo,
        "total": total,
        "frete": frete,
        "total_pago": total_pago,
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


@app.get("/acompanhar", response_class=HTMLResponse)
def acompanhar_busca(request: Request, codigo: str = ""):
    """Campo de consulta na home: /acompanhar?codigo=GIGI-XXXX -> redireciona."""
    codigo = (codigo or "").strip().upper()
    if codigo:
        return RedirectResponse(f"/acompanhar/{codigo}")
    return RedirectResponse("/#acompanhar")


@app.get("/acompanhar/{codigo}", response_class=HTMLResponse)
def acompanhar(request: Request, codigo: str):
    pedido = db.buscar_pedido(codigo.upper())
    if not pedido:
        return templates.TemplateResponse("404.html", {**context_base(request), "codigo": codigo},
                                          status_code=404)
    pedido["itens_lista"] = json.loads(pedido["itens"])
    pedido["total_pago"] = db.total_com_frete(pedido)
    pedido["endereco_completo"] = endereco_completo(pedido)
    cfg = config_site()
    pix_payload = pix.gerar_payload_pix(
        chave=cfg["pix_chave"] or "CHAVE_PIX_NAO_CONFIGURADA",
        nome=cfg["pix_nome"], cidade=cfg["pix_cidade"], valor=pedido["total_pago"],
        txid=pedido["codigo"].replace("-", "")[:25],
        descricao=f"Pedido {pedido['codigo']}" + (" + frete" if pedido.get("frete") else ""))
    msg = (f"Oi, GIGI! Fiz o pedido *{pedido['codigo']}* pelo site. "
           f"Total R$ {pedido['total_pago']:.2f}. Segue o comprovante do PIX em anexo. "
           f"{pedido['tipo'].capitalize()}.")
    if pedido["tipo"] == "entrega" and pedido.get("endereco"):
        msg += f"\n📍 Entrega: {pedido['endereco_completo']}"
    wa = wa_link(cfg["whatsapp"] or "5500000000000", msg)
    # botão de duvida/cancelamento (CDC art. 49): leva ao WhatsApp com codigo e endereco preenchidos
    msg_cancel = (f"Oi, GIGI! Sobre o pedido *{pedido['codigo']}*: quero cancelar / não recebi. "
                  f"Meu endereço de entrega: {pedido['endereco_completo'] or 'retirada'}.")
    wa_cancel = wa_link(cfg["whatsapp"] or "5500000000000", msg_cancel)
    # NPS: link para pesquisa de satisfação (quando entregue)
    nps_base = os.getenv("NPS_LINK_BASE", "").rstrip("/")
    if nps_base:
        msg_nps = (f"Oi, {pedido['nome']}! 🥖 Que bom que seu pedido *{pedido['codigo']}* chegou! "
                   f"De 0 a 10, quanto você recomendaria a GIGI Pães Artesanais? "
                   f"Responda aqui: {nps_base}?pedido={pedido['codigo']}")
    else:
        msg_nps = (f"Oi, {pedido['nome']}! 🥖 Que bom que seu pedido *{pedido['codigo']}* chegou! "
                   f"De 0 a 10, quanto você recomendaria a GIGI Pães Artesanais para um amigo? 😊")
    wa_nps = wa_link(pedido["whatsapp"], msg_nps)
    ctx = context_base(request)
    ctx["pedido"] = pedido
    ctx["pix_payload"] = pix_payload
    ctx["whatsapp_url"] = wa
    ctx["whatsapp_cancel_url"] = wa_cancel
    ctx["whatsapp_nps_url"] = wa_nps
    return templates.TemplateResponse("acompanhar.html", ctx)


# ---------- recibo 80mm (impressora termica) ----------
# link enviado ao cliente expira em 24h (token assinado); o admin sempre acessa
_signer_recibo = URLSafeTimedSerializer(os.getenv("ADMIN_SENHA", "gigi123") + "|recibo")
RECIBO_VALIDADE = 86400  # 24h em segundos


def _link_recibo_cliente(request: Request, codigo: str) -> str:
    """Link efemero do recibo (24h) — cada envio gera um token novo."""
    base = (os.getenv("SITE_URL", "").rstrip("/") or str(request.base_url).rstrip("/"))
    token = _signer_recibo.dumps(codigo.upper())
    return f"{base}/recibo/{codigo.upper()}?t={token}"
def _contexto_recibo(request: Request, codigo: str):
    pedido = db.buscar_pedido(codigo.upper())
    if not pedido:
        return None
    pedido["itens_lista"] = json.loads(pedido["itens"])
    pedido["subtotal"] = float(pedido["total"])
    pedido["frete"] = float(pedido.get("frete", 0) or 0)
    pedido["total_pago"] = db.total_com_frete(pedido)
    pedido["endereco_completo"] = endereco_completo(pedido)
    cfg = config_site()
    base = (os.getenv("SITE_URL", "").rstrip("/") or str(request.base_url).rstrip("/"))
    pedido["recibo_url"] = f"{base}/recibo/{pedido['codigo']}"
    return pedido, cfg, base


@app.get("/recibo/{codigo}", response_class=HTMLResponse)
def recibo_publico(request: Request, codigo: str):
    """Recibo publico — link com token efemero (24h) enviado ao cliente no WhatsApp.
    Sem token, com token expirado ou de outro pedido: pagina de expirado."""
    t = request.query_params.get("t", "")
    valido = False
    try:
        valido = _signer_recibo.loads(t, max_age=RECIBO_VALIDADE) == codigo.upper()
    except (BadSignature, SignatureExpired):
        valido = False
    if not valido:
        ctx = context_base(request)
        ctx.update({"codigo": codigo.upper()})
        return templates.TemplateResponse("recibo_expirado.html", ctx, status_code=410)
    ctx_rec = _contexto_recibo(request, codigo)
    if not ctx_rec:
        raise HTTPException(status_code=404, detail="Pedido não encontrado")
    pedido, cfg, _base = ctx_rec
    ctx = context_base(request)
    ctx.update({
        "pedido": pedido,
        "admin_view": False,
        "wa_recibo": "",
        "tel_fmt": mascara_whatsapp(cfg.get("whatsapp", "")),
    })
    return templates.TemplateResponse("recibo.html", ctx)


@app.get("/admin/pedido/{codigo}/recibo", response_class=HTMLResponse)
def admin_recibo(request: Request, codigo: str):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    ctx_rec = _contexto_recibo(request, codigo)
    if not ctx_rec:
        return RedirectResponse("/admin/pedidos")
    pedido, cfg, _base = ctx_rec
    link_cliente = _link_recibo_cliente(request, pedido["codigo"])
    msg = (f"Oi, {pedido['nome']}! 🥖 Aqui está o recibo do seu pedido *{pedido['codigo']}*:\n"
           f"{link_cliente}\n"
           f"Qualquer dúvida é só responder aqui. Obrigado! 😊")
    wa = wa_link(pedido["whatsapp"], msg)
    ctx = context_base(request)
    ctx.update({
        "pedido": pedido,
        "admin_view": True,
        "wa_recibo": wa,
        "tel_fmt": mascara_whatsapp(cfg.get("whatsapp", "")),
    })
    return templates.TemplateResponse("recibo.html", ctx)


# ---------- admin: posts do Instagram (gerar / baixar / deletar) ----------
OUT_POSTS = BASE_DIR / "automacao" / "out"


def _arquivo_post_seguro(nome: str):
    """Só permite arquivos simples dentro de automacao/out (sem path traversal)."""
    nome = os.path.basename((nome or "").strip())
    caminho = OUT_POSTS / nome
    if caminho.is_file() and caminho.parent == OUT_POSTS and nome != "rotacao.txt":
        return caminho
    return None


def _listar_arquivos_posts() -> list:
    """Arquivos gerados em automacao/out (sem os *_hoje, duplicados do datado)."""
    arquivos = []
    if OUT_POSTS.exists():
        for f in sorted(OUT_POSTS.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            if (not f.is_file() or f.name == "rotacao.txt"
                    or f.suffix.lower() not in (".jpg", ".jpeg", ".png", ".txt")
                    or f.stem.endswith("_hoje")):  # duplicado do post datado — nao listado
                continue
            st = f.stat()
            arquivos.append({
                "nome": f.name,
                "eh_imagem": f.suffix.lower() in (".jpg", ".jpeg", ".png"),
                "tamanho": f"{st.st_size / 1024:.0f} KB",
                "quando": (datetime.fromtimestamp(st.st_mtime, tz=timezone.utc)
                           - timedelta(hours=3)).strftime("%d/%m/%Y %H:%M"),
                "conteudo": (f.read_text(encoding="utf-8", errors="ignore")[:1500]
                             if f.suffix.lower() == ".txt" else ""),
            })
    return arquivos


@app.get("/admin/posts", response_class=HTMLResponse)
def admin_posts(request: Request):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    arquivos = _listar_arquivos_posts()
    ctx = context_base(request)
    try:
        horarios = json.loads(db.get_config("post_horarios", "[]"))
    except Exception:
        horarios = []
    ctx.update({"arquivos": arquivos,
                "gerado": request.query_params.get("ok") == "1",
                "erro": request.query_params.get("erro") == "1",
                "postado": request.query_params.get("postado") == "1",
                "pausado_msg": request.query_params.get("pausado") == "1",
                "pausado": db.get_config("post_instagram_pausado", "0") == "1",
                "horarios": horarios,
                "historico": _ler_historico(5)})
    return templates.TemplateResponse("admin/posts.html", ctx)


@app.post("/admin/posts/gerar")
def admin_posts_gerar(request: Request):
    """Fallback sem JS do botao 'Criar e postar agora' (redirect classico).
    Botao manual: cria e posta na hora MESMO com a pausa ativa (a pausa vale
    so para os horarios automaticos do cron)."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    try:
        resultado = _executar_posts(forcar=True)
        postados = resultado.get("postados") or []
        if postados and all(r.get("ok") for r in postados):
            return RedirectResponse("/admin/posts?postado=1")
        return RedirectResponse("/admin/posts?erro=1")
    except Exception as e:
        print(f"[posts] erro ao criar/postar: {e}")
        _registrar_historico({"hora": datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m %H:%M"),
                              "ok": False, "status": 500, "erro": str(e)[:200]})
        return RedirectResponse("/admin/posts?erro=1")


@app.post("/admin/posts/api/criar-postar")
def admin_posts_api_criar_postar(request: Request):
    """UMA única chamada de API: cria o post (arte + legenda) E publica no
    Instagram agora, devolvendo JSON para o painel atualizar sem reload (fetch).
    Botão manual: ignora a pausa — a pausa vale só para os horários automáticos.
    """
    if not admin_logado(request):
        return JSONResponse({"ok": False, "erro": "não autorizado"}, status_code=401)
    try:
        resultado = _executar_posts(forcar=True)
    except Exception as e:
        print(f"[posts] erro na API criar-postar: {e}")
        _registrar_historico({"hora": datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m %H:%M"),
                              "ok": False, "status": 500, "erro": str(e)[:200]})
        return JSONResponse({"ok": False, "erro": f"{type(e).__name__}: {str(e)[:300]}"})
    postados = resultado.get("postados") or []
    ok = bool(postados) and all(r.get("ok") for r in postados)
    primeiro = postados[0] if postados else {}
    return JSONResponse({
        "ok": ok,
        "postado": ok,
        "produto": primeiro.get("produto"),
        "imagem": primeiro.get("imagem"),
        "media_id": primeiro.get("media_id"),
        "erro": None if ok else (primeiro.get("erro") or "falha ao publicar"),
        "historico": _ler_historico(5),
        "arquivos": _listar_arquivos_posts(),
    })


@app.post("/admin/posts/pausar")
def admin_posts_pausar(request: Request):
    """Liga/desliga o post automatico diario (Cron Job pula enquanto pausado)."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    atual = db.get_config("post_instagram_pausado", "0")
    db.set_config("post_instagram_pausado", "0" if atual == "1" else "1")
    return RedirectResponse("/admin/posts")


def _ler_horarios() -> list:
    try:
        return json.loads(db.get_config("post_horarios", "[]"))
    except Exception:
        return []


@app.post("/admin/posts/horario/adicionar")
def admin_posts_horario_adicionar(request: Request, horario: str = Form("")):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    h = (horario or "").strip()
    if not re.match(r"^\d{2}:\d{2}$", h):
        return RedirectResponse("/admin/posts?erro=1")
    horarios = _ler_horarios()
    if h not in horarios and len(horarios) < 8:
        horarios.append(h)
        horarios.sort()
        db.set_config("post_horarios", json.dumps(horarios))
    return RedirectResponse("/admin/posts")


@app.post("/admin/posts/horario/remover")
def admin_posts_horario_remover(request: Request, horario: str = Form("")):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    h = (horario or "").strip()
    horarios = [x for x in _ler_horarios() if x != h]
    db.set_config("post_horarios", json.dumps(horarios))
    return RedirectResponse("/admin/posts")


@app.get("/admin/posts/ver")
def admin_posts_ver(request: Request, arquivo: str = ""):
    """Serve o arquivo inline (thumbnail da imagem no admin)."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    caminho = _arquivo_post_seguro(arquivo)
    if not caminho:
        return FileResponse(BASE_DIR / "static" / "img" / "favicon.svg",
                            media_type="image/svg+xml")
    return FileResponse(caminho, headers={"Cache-Control": "no-store"})


@app.get("/admin/posts/download")
def admin_posts_download(request: Request, arquivo: str = ""):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    caminho = _arquivo_post_seguro(arquivo)
    if not caminho:
        return RedirectResponse("/admin/posts")
    return FileResponse(caminho, filename=caminho.name)


@app.post("/admin/posts/deletar")
def admin_posts_deletar(request: Request, arquivo: str = Form("")):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    caminho = _arquivo_post_seguro(arquivo)
    if caminho:
        try:
            caminho.unlink()
        except OSError:
            pass
    return RedirectResponse("/admin/posts")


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
def admin_pedidos(request: Request, q: str = ""):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    q_norm = (q or "").strip().lower()
    hoje_iso = agora_br().strftime("%Y-%m-%d")
    visiveis = []
    for p in db.listar_pedidos(limit=5000):
        dia_p = (p["criado_em"] or "")[:10]
        if q_norm:
            # com busca ativa, busca em TODOS os pedidos (inclusive dias anteriores)
            if q_norm not in (f"{p['nome']} {p['codigo']} {p['whatsapp']}".lower()):
                continue
            p["pendente_antigo"] = False
        else:
            # front limpo: so pedidos de HOJE + pendentes de dias anteriores
            # (aguardando_pagamento, ainda nao atendidos) — estes destacados
            if dia_p != hoje_iso and p["status"] != "aguardando_pagamento":
                continue
            p["pendente_antigo"] = (dia_p != hoje_iso and p["status"] == "aguardando_pagamento")
        p["itens_lista"] = json.loads(p["itens"])
        p["total_pago"] = db.total_com_frete(p)
        p["endereco_completo"] = endereco_completo(p)
        p["wa_aviso"] = wa_link(p["whatsapp"], mensagem_status_cliente(p, p["status"]))
        visiveis.append(p)
    pedidos = visiveis
    produtos = db.listar_produtos(ativos_apenas=False)

    ctx = context_base(request)
    # bloqueios ativos (hoje/futuro) ficam nos chips com rollback; os que ja passaram
    # vao so para a lista de historico — somem do calendario automaticamente
    _todos_bloq = db.listar_bloqueios()
    _ativos = [b for b in _todos_bloq if b >= hoje_iso]
    _passados = [b for b in _todos_bloq if b < hoje_iso]
    ctx.update({"pedidos": pedidos, "produtos": produtos, "cidades": db.listar_cidades(ativas_apenas=False),
                "bloqueios": [{"data": b, "pedidos": db.contar_pedidos_data(b)} for b in _ativos],
                "bloqueios_passados": [{"data": b, "pedidos": db.contar_pedidos_data(b)} for b in _passados],
                "q": q,
                "hoje_iso": hoje_iso, "anos": db.anos_com_pedidos(),
                "reset": request.query_params.get("reset", ""),
                "import": request.query_params.get("import", ""),
                "bloqueio_ok": request.query_params.get("bloqueio", ""),
                "bloqueio_n": request.query_params.get("n", "0"),
                "desbloqueio_ok": request.query_params.get("desbloqueio", ""),
                "erro_bloqueio": request.query_params.get("erro_bloqueio", ""),
                "status_opcoes":
                ["aguardando_pagamento", "pago", "em_producao", "saiu_para_entrega", "entregue", "cancelado"]})
    return templates.TemplateResponse("admin/pedidos.html", ctx)


@app.get("/admin/pedidos/historico", response_class=HTMLResponse)
def admin_pedidos_historico(request: Request, ano: str = "", mes: str = "", dia: str = ""):
    """Tela de historico: pedidos de dias anteriores, agrupados pelo dia, com abas por ano
    e filtro por mes/dia. E para ca que os pedidos saem do front (cada um no seu dia/ano)."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    ano = (ano or "").strip()[:4]
    mes = (mes or "").strip()[:2]
    dia = (dia or "").strip()[:10]
    pedidos = db.listar_pedidos_periodo(ano=ano, mes=mes, dia=dia)
    grupos = {}  # dia YYYY-MM-DD -> lista de pedidos (mais recentes primeiro)
    for p in pedidos:
        p["itens_lista"] = json.loads(p["itens"])
        p["total_pago"] = db.total_com_frete(p)
        p["endereco_completo"] = endereco_completo(p)
        p["wa_aviso"] = wa_link(p["whatsapp"], mensagem_status_cliente(p, p["status"]))
        grupos.setdefault((p["criado_em"] or "")[:10], []).append(p)
    ret = f"/admin/pedidos/historico?ano={ano}&mes={mes}&dia={dia}"
    ctx = context_base(request)
    ctx.update({"grupos": grupos, "pedidos_qtd": len(pedidos),
                "anos": db.anos_com_pedidos(), "dias": db.dias_com_pedidos(ano, mes),
                "ano": ano, "mes": mes, "dia": dia, "ret": ret,
                "hoje_iso": agora_br().strftime("%Y-%m-%d"),
                "status_opcoes":
                ["aguardando_pagamento", "pago", "em_producao", "saiu_para_entrega", "entregue", "cancelado"]})
    return templates.TemplateResponse("admin/pedidos_historico.html", ctx)


def _retorno_seguro(ret: str) -> str:
    """Só aceita volta para telas internas do admin (evita redirect externo)."""
    r = (ret or "").strip()
    if r.startswith("/admin/pedidos"):
        return r
    return "/admin/pedidos"


@app.get("/admin/pedido/{codigo}/status")
def admin_status_get(request: Request, codigo: str, status: str = "", ret: str = ""):
    """Fallback: se algum navegador/proxy transformar o POST em GET, aplica o status mesmo assim."""
    if admin_logado(request) and status in ("aguardando_pagamento", "pago", "em_producao",
                                             "saiu_para_entrega", "entregue", "cancelado"):
        admin_muda_status(request, codigo, status, ret=ret)
        return RedirectResponse(_retorno_seguro(ret))
    return RedirectResponse("/admin/pedidos")


@app.post("/admin/pedido/{codigo}/status")
def admin_muda_status(request: Request, codigo: str, status: str = Form(...), origem: str = Form(""),
                      ret: str = Form("")):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    codigo = codigo.upper()
    anterior = db.buscar_pedido(codigo)
    # no recibo so entram: aguardando_pagamento, pago e cancelado (demais status so na lista de pedidos)
    if origem == "recibo" and status not in ("aguardando_pagamento", "pago", "cancelado"):
        return RedirectResponse(f"/admin/pedido/{codigo}/recibo")
    # regra: pedido pago nao volta para aguardando_pagamento (so cancela ou avanca)
    if anterior and anterior["status"] == "pago" and status == "aguardando_pagamento":
        return RedirectResponse("/admin/pedidos")
    db.mudar_status(codigo, status)
    # Cancelou? Devolve o estoque dos itens ao freezer (so uma vez)
    if status == "cancelado" and anterior and anterior["status"] != "cancelado":
        for item in json.loads(anterior["itens"]):
            p = db.produto_por_slug(item["slug"])
            if p:
                db.atualizar_estoque(item["slug"], p["estoque"] + int(item["qtd"]))
    # Aviso ao cliente no WhatsApp cadastrado, em TODOS os status (inclui cancelado):
    # best-effort — nunca pode derrubar o POST (tela branca). Sem API configurada,
    # o link wa.me fica pronto na listagem (wa_aviso).
    try:
        pedido = db.buscar_pedido(codigo.upper())
        if pedido:
            enviado = _tentar_enviar_whatsapp_api(pedido, status)
            db.registrar_aviso(pedido["codigo"], status, "api" if enviado else "link")
    except Exception as e:
        print(f"[aviso] erro ignorado: {e}")
    if origem == "recibo":
        return RedirectResponse(f"/admin/pedido/{codigo}/recibo")
    return RedirectResponse(_retorno_seguro(ret))


def _tentar_enviar_whatsapp_api(pedido: dict, status: str) -> bool:
    """Envio automatico via WhatsApp Cloud API, se configurado (WHATSAPP_API_TOKEN + WHATSAPP_PHONE_ID).
    Sem configuracao, retorna False e o admin usa o link wa.me exibido na listagem (wa_aviso)."""
    token = os.getenv("WHATSAPP_API_TOKEN", "").strip()
    phone_id = os.getenv("WHATSAPP_PHONE_ID", "").strip()
    if not token or not phone_id:
        return False
    try:
        import urllib.request as _urlreq
        texto = mensagem_status_cliente(pedido, status)
        corpo = json.dumps({
            "messaging_product": "whatsapp",
            "to": so_digitos(pedido["whatsapp"]),
            "type": "text",
            "text": {"body": texto},
        }).encode()
        req = _urlreq.Request(
            f"https://graph.facebook.com/v20.0/{phone_id}/messages",
            data=corpo,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        with _urlreq.urlopen(req, timeout=15) as resp:
            ok = 200 <= resp.status < 300
        print(f"[whatsapp-api] pedido {pedido['codigo']} status={status} -> {resp.status}")
        return ok
    except Exception as e:
        print(f"[whatsapp-api] erro ignorado: {e}")
        return False


# ---------- admin: cidades atendidas ----------
@app.post("/admin/cidades/adicionar")
def admin_cidade_adicionar(request: Request, nome: str = Form(...)):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    db.adicionar_cidade(nome)
    return RedirectResponse("/admin/pedidos")


@app.post("/admin/cidades/{cid}/remover")
def admin_cidade_remover(request: Request, cid: int):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    db.remover_cidade(cid)
    return RedirectResponse("/admin/pedidos")


# ---------- admin: calendario de bloqueios (dias sem entrega, com rollback) ----------
@app.post("/admin/bloqueios/adicionar")
def admin_bloqueio_adicionar(request: Request, data: str = Form(...)):
    """Bloqueia a data (novos pedidos nao serao aceitos nela). Avisa quantos
    pedidos ja existentes nessa data (eles continuam validos) — o rollback
    (desbloquear) fica no botao de cada chip em /admin/pedidos."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    d = (data or "").strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
        return RedirectResponse("/admin/pedidos?erro_bloqueio=1")
    db.adicionar_bloqueio(d)
    n = db.contar_pedidos_data(d)
    return RedirectResponse(f"/admin/pedidos?bloqueio={urllib.parse.quote(d)}&n={n}")


@app.post("/admin/bloqueios/{data}/remover")
def admin_bloqueio_remover(request: Request, data: str):
    """Rollback do bloqueio: desbloqueia AQUELA data (volta a aceitar pedidos)."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    d = (data or "").strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}$", d):
        db.remover_bloqueio(d)
        return RedirectResponse(f"/admin/pedidos?desbloqueio={urllib.parse.quote(d)}")
    return RedirectResponse("/admin/pedidos")


# ---------- admin: livro caixa ----------
@app.get("/admin/caixa", response_class=HTMLResponse)
def admin_caixa(request: Request, mes: str = "", ano: str = "", dia: str = ""):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    pedidos = db.listar_pedidos(limit=2000)
    for p in pedidos:
        p["itens_lista"] = json.loads(p["itens"])
        p["total_pago"] = db.total_com_frete(p)
        p["produtos_txt"] = "; ".join(f"{i['qtd']}× {i['nome']}" for i in p["itens_lista"])
    # meses/anos disponiveis para o filtro
    meses_anos = sorted({(p["criado_em"][:7]) for p in pedidos}, reverse=True)
    # resumo de hoje (Brasilia): quanto vendeu hoje
    hoje_iso = agora_br().strftime("%Y-%m-%d")
    de_hoje = [p for p in pedidos if p["criado_em"][:10] == hoje_iso]
    hoje_total = round(sum(p["total_pago"] for p in de_hoje), 2)
    dia = (dia or "").strip()
    if dia:
        pedidos = [p for p in pedidos if p["criado_em"][:10] == dia]
    elif mes and ano:
        prefix = f"{ano}-{mes}"
        pedidos = [p for p in pedidos if p["criado_em"].startswith(prefix)]
    ctx = context_base(request)
    ctx.update({"pedidos": pedidos, "meses_anos": meses_anos, "mes": mes, "ano": ano, "dia": dia,
                "hoje_iso": hoje_iso, "hoje_total": hoje_total, "hoje_qtd": len(de_hoje),
                "avisos": db.listar_avisos(limit=20)})
    return templates.TemplateResponse("admin/caixa.html", ctx)


# ---------- admin: NPS (pedidos entregues) ----------
NPS_LINK_BASE = os.getenv("NPS_LINK_BASE", "").rstrip("/")


def nps_link_para(codigo: str) -> str:
    """Link de pesquisa NPS para o cliente. Se NPS_LINK_BASE configurado, usa ele;
    senao, gera link wa.me pedindo a nota de 0 a 10."""
    if NPS_LINK_BASE:
        return f"{NPS_LINK_BASE}?pedido={codigo}"
    return ""  # fallback: wa.me manual


@app.get("/admin/nps", response_class=HTMLResponse)
def admin_nps(request: Request):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    pedidos = db.listar_pedidos(limit=2000)
    entregues = []
    for p in pedidos:
        if p["status"] == "entregue":
            p["itens_lista"] = json.loads(p["itens"])
            p["total_pago"] = db.total_com_frete(p)
            p["endereco_completo"] = endereco_completo(p)
            # link NPS: se NPS_LINK_BASE configurado, link direto; senao, wa.me com pedido de nota
            if NPS_LINK_BASE:
                p["nps_link"] = f"{NPS_LINK_BASE}?pedido={p['codigo']}"
                msg_nps = (f"Oi, {p['nome']}! 🥖 Que bom que seu pedido *{p['codigo']}* chegou! "
                           f"De 0 a 10, quanto você recomendaria a GIGI Pães Artesanais para um amigo? "
                           f"Responda aqui: {p['nps_link']}")
            else:
                p["nps_link"] = ""
                msg_nps = (f"Oi, {p['nome']}! 🥖 Que bom que seu pedido *{p['codigo']}* chegou! "
                           f"De 0 a 10, quanto você recomendaria a GIGI Pães Artesanais para um amigo? "
                           f"Responde aqui rapidinho! 😊")
            p["wa_nps"] = wa_link(p["whatsapp"], msg_nps)
            entregues.append(p)
    ctx = context_base(request)
    ctx.update({"entregues": entregues, "nps_link_base": NPS_LINK_BASE})
    return templates.TemplateResponse("admin/nps.html", ctx)


@app.get("/admin/caixa/exportar")
def admin_caixa_exportar(request: Request, mes: str = "", ano: str = "", dia: str = ""):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    import io
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    pedidos = db.listar_pedidos(limit=5000)
    dia = (dia or "").strip()
    if dia:
        pedidos = [p for p in pedidos if p["criado_em"][:10] == dia]
    elif mes and ano:
        pedidos = [p for p in pedidos if p["criado_em"].startswith(f"{ano}-{mes}")]
    pedidos = list(reversed(pedidos))  # cronologico

    wb = Workbook()
    ws = wb.active
    ws.title = "Livro Caixa"
    verde = "FF234E36"; ouro = "FFC9A227"; creme = "FFFAF6EF"
    borda = Border(*[Side(style="thin", color="FFD8CFC0")] * 4)

    ws.merge_cells("A1:J1")
    c = ws["A1"]; c.value = "🥖 GIGI Pães Artesanais — Livro Caixa"
    c.font = Font(name="Fraunces", size=16, bold=True, color="FFFFFFFF")
    c.fill = PatternFill("solid", fgColor=verde)
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28
    if mes and ano:
        ws.merge_cells("A2:J2")
        c = ws["A2"]; c.value = f"Período: {mes}/{ano}"
        c.font = Font(bold=True, color=verde); c.fill = PatternFill("solid", fgColor=creme)
        c.alignment = Alignment(horizontal="center")
        header_row = 3
    else:
        header_row = 2

    colunas = ["Data", "Mês/Ano", "Código", "Cliente", "Contato (WhatsApp)", "Produtos",
               "Tipo", "Frete (R$)", "Total (R$)", "Status"]
    for j, nome in enumerate(colunas, 1):
        c = ws.cell(row=header_row, column=j, value=nome)
        c.font = Font(bold=True, color="FFFFFFFF")
        c.fill = PatternFill("solid", fgColor=ouro)
        c.alignment = Alignment(horizontal="center")
        c.border = borda

    r = header_row + 1
    for p in pedidos:
        itens = json.loads(p["itens"])
        produtos_txt = "; ".join(f"{i['qtd']}× {i['nome']}" for i in itens)
        tipo = "Entrega (frete)" if p["tipo"] == "entrega" else "Retirada (local)"
        linha = [p["criado_em"], p["criado_em"][:7], p["codigo"], p["nome"],
                 mascara_whatsapp(p["whatsapp"]), produtos_txt, tipo,
                 float(p.get("frete", 0) or 0), db.total_com_frete(p),
                 p["status"].replace("_", " ")]
        for j, v in enumerate(linha, 1):
            c = ws.cell(row=r, column=j, value=v)
            c.border = borda
            if j in (8, 9):
                c.number_format = 'R$ #,##0.00'
            if r % 2 == 0:
                c.fill = PatternFill("solid", fgColor=creme)
        r += 1

    # totalizador
    if pedidos:
        c = ws.cell(row=r, column=8, value="TOTAL:")
        c.font = Font(bold=True); c.alignment = Alignment(horizontal="right")
        c = ws.cell(row=r, column=9, value=round(sum(db.total_com_frete(p) for p in pedidos), 2))
        c.font = Font(bold=True); c.number_format = 'R$ #,##0.00'
        c.fill = PatternFill("solid", fgColor=ouro)

    larguras = [19, 9, 12, 22, 20, 46, 16, 12, 12, 22]
    for j, l in enumerate(larguras, 1):
        ws.column_dimensions[get_column_letter(j)].width = l
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    nome_arq = f"livro_caixa_gigi_{ano or 'todos'}-{mes or 'todos'}.xlsx"
    return Response(
        content=buf.read(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{nome_arq}"'},
    )


@app.post("/admin/produto/{slug}/estoque")
def admin_estoque(request: Request, slug: str, estoque: int = Form(...)):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    db.atualizar_estoque(slug, max(0, estoque))
    return RedirectResponse("/admin/pedidos")


@app.post("/admin/produtos/estoque_lote")
async def admin_estoque_lote(request: Request):
    """Salva o estoque de TODOS os produtos de uma vez (formato: estoque_<slug>=N)."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    form = await request.form()
    for chave, valor in form.items():
        if chave.startswith("estoque_"):
            slug = chave[len("estoque_"):]
            try:
                novo = max(0, int(valor))
            except (ValueError, TypeError):
                novo = 0
            db.atualizar_estoque(slug, novo)
    return RedirectResponse("/admin/pedidos#estoque")


@app.post("/admin/produtos/visibilidade_lote")
async def admin_produtos_visibilidade_lote(request: Request):
    """Salva a visibilidade de TODOS os produtos de uma vez.

    Formato: hidden 'slugs' (lista separada por virgula) + checkbox 'vis_<slug>'
    (marcado = no ar, desmarcado = oculto). Um unico Save aplica tudo.
    """
    if not admin_logado(request):
        return RedirectResponse("/admin")
    form = await request.form()
    slugs = [s.strip() for s in str(form.get("slugs", "")).split(",") if s.strip()]
    for slug in slugs:
        db.atualizar_produto(slug, {"ativo": form.get(f"vis_{slug}") == "on"})
    return RedirectResponse("/admin/produtos")


@app.get("/admin/produtos", response_class=HTMLResponse)
def admin_produtos(request: Request):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    ctx = context_base(request)
    ctx["produtos"] = db.listar_produtos(ativos_apenas=False)
    return templates.TemplateResponse("admin/produtos.html", ctx)


def _erro_produto(msg: str):
    return RedirectResponse(f"/admin/produtos?erro={urllib.parse.quote(msg)}", status_code=303)


@app.post("/admin/produto/novo")
async def admin_produto_novo(request: Request, nome: str = Form(""), descricao: str = Form(""),
                              preco: str = Form(""), peso: str = Form(""), tag: str = Form(""),
                              estoque: str = Form("0"), desconto: str = Form("0"), multiplo: str = Form("1"),
                              selo: str = Form(""), ordem: str = Form("99")):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    # numeros chegam como texto para aceitar vírgula (12,00) e campo vazio sem dar 422
    p_preco = _num_br(preco, None)
    p_desc = _num_br(desconto, 0.0)
    p_est = _int_br(estoque, 0)
    p_mult = _int_br(multiplo, 1)
    p_ordem = _int_br(ordem, 99)
    if not (nome or "").strip():
        return _erro_produto("Informe o nome do produto. Nada foi salvo.")
    if p_preco is None or p_desc is None or p_est is None or p_mult is None or p_ordem is None:
        return _erro_produto("Valores inválidos: use números como 12,00 ou 12.00 (vírgula ou ponto). Nada foi salvo.")
    if p_preco < 0 or p_desc < 0 or p_desc > p_preco:
        return _erro_produto(f"Valores inválidos: o desconto deve ficar entre R$ 0,00 e o preço do produto (R$ {max(0.0, p_preco):.2f}). Nada foi salvo.")
    try:
        slug = db.criar_produto({"nome": nome.strip(), "descricao": descricao, "preco": p_preco,
                                 "peso": peso, "tag": tag, "estoque": p_est, "ordem": p_ordem,
                                 "desconto": p_desc, "multiplo": p_mult, "selo": selo})
    except Exception as e:
        print(f"[produto] erro ao criar {nome!r}: {e}")
        return _erro_produto("Não foi possível salvar o produto (dados inválidos ou duplicados). Nada foi salvo.")
    _gerar_card(slug, nome.strip(), tag)  # card nasce com imagem (nao depende do botao regerar)
    return RedirectResponse("/admin/produtos")


@app.post("/admin/produto/{slug}/editar")
async def admin_produto_editar(request: Request, slug: str, nome: str = Form(""),
                               descricao: str = Form(""), preco: str = Form(""),
                               peso: str = Form(""), tag: str = Form(""), estoque: str = Form("0"),
                               ordem: str = Form("0"), desconto: str = Form("0"), multiplo: str = Form("1"),
                               selo: str = Form("")):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    # numeros chegam como texto para aceitar vírgula (12,00) e campo vazio sem dar 422
    p_preco = _num_br(preco, None)
    p_desc = _num_br(desconto, 0.0)
    p_est = _int_br(estoque, 0)
    p_ordem = _int_br(ordem, 0)
    p_mult = _int_br(multiplo, 1)
    if not (nome or "").strip():
        return _erro_produto("Informe o nome do produto. Nada foi salvo.")
    if p_preco is None or p_desc is None or p_est is None or p_ordem is None or p_mult is None:
        return _erro_produto("Valores inválidos: use números como 12,00 ou 12.00 (vírgula ou ponto). Nada foi salvo.")
    if p_preco < 0 or p_desc < 0 or p_desc > p_preco:
        return _erro_produto(f"Valores inválidos: o desconto deve ficar entre R$ 0,00 e o preço do produto (R$ {max(0.0, p_preco):.2f}). Nada foi salvo.")
    # visibilidade (ativo) NAO e alterada aqui: quem controla e o save em lote na lista
    db.atualizar_produto(slug, {"nome": nome.strip(), "descricao": descricao, "preco": p_preco,
                                "peso": peso, "tag": tag, "estoque": p_est, "ordem": p_ordem,
                                "desconto": p_desc, "multiplo": p_mult, "selo": selo})
    _gerar_card(slug, nome.strip(), tag)  # nome mudou? a imagem do card acompanha
    return RedirectResponse("/admin/produtos")


@app.post("/admin/produtos/regerar_imagens")
def admin_regerar_imagens(request: Request):
    """Regenera os cards placeholder lendo os produtos atuais do banco."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    from scripts.gerar_imagens import main as gerar
    gerar()
    return RedirectResponse("/admin/produtos")


# ---------- admin: backup e reset do banco ----------

@app.get("/admin/backup")
def admin_backup(request: Request):
    """Baixa um JSON com TODO o estado atual do banco (ultimo set)."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    conn = db.conectar()
    try:
        dados = {}
        for tabela in ("produtos", "pedidos", "bloqueios", "whatsapp_log",
                       "config", "cidades", "post_state"):
            linhas = conn.execute(f"SELECT * FROM {tabela}").fetchall()
            dados[tabela] = [dict(l) for l in linhas]
    finally:
        conn.close()
    payload = {"gerado_em": db.agora_br(), "dados": dados}
    nome = "gigi-backup-" + datetime.now().strftime("%Y%m%d-%H%M") + ".json"
    return Response(json.dumps(payload, ensure_ascii=False, indent=1),
                    media_type="application/json",
                    headers={"Content-Disposition": f"attachment; filename={nome}"})


@app.post("/admin/reset")
@app.post("/admin/reset")
def admin_reset(request: Request, senha: str = Form("")):
    """ZERA o banco (produtos, pedidos, avisos, bloqueios, cidades) para entrar em producao.

    Pede a senha do admin (ADMIN_SENHA, a mesma do login): trocar no .env troca aqui.
    Config fica (PIX, horarios); produtos NAO voltam a ser semeados (flag seed_produtos=0).
    """
    if not admin_logado(request):
        return RedirectResponse("/admin")
    if senha != os.getenv("ADMIN_SENHA", "gigi123"):
        return RedirectResponse("/admin/pedidos?reset=senha", status_code=303)
    conn = db.conectar()
    try:
        for tabela in ("pedidos", "whatsapp_log", "bloqueios", "produtos",
                       "cidades", "post_state"):
            conn.execute(f"DELETE FROM {tabela}")
        for c in db.CIDADES_PADRAO:
            conn.execute("INSERT OR IGNORE INTO cidades (nome,ativa) VALUES (?,1)", (c,))
        conn.execute("INSERT OR REPLACE INTO config (chave,valor) VALUES ('seed_produtos','0')")
        conn.commit()
    finally:
        conn.close()
    return RedirectResponse("/admin/pedidos?reset=ok", status_code=303)


@app.post("/admin/import")
async def admin_import(request: Request, arquivo: UploadFile = File(...), senha: str = Form("")):
    """Restaura um backup JSON gerado por /admin/backup (substitui tudo).

    Rollback: usa a senha do ADMIN (ADMIN_SENHA) — a mesma do login. Importa produtos, pedidos,
    bloqueios, whatsapp_log, config (inclui a flag de seed), cidades e post_state
    preservando os IDs originais.
    """
    if not admin_logado(request):
        return RedirectResponse("/admin")
    if senha != os.getenv("ADMIN_SENHA", "gigi123"):
        return RedirectResponse("/admin/pedidos?import=senha", status_code=303)
    TABELAS = ("produtos", "pedidos", "bloqueios", "whatsapp_log",
               "config", "cidades", "post_state")
    try:
        conteudo = json.loads((await arquivo.read()).decode("utf-8"))
        dados = conteudo.get("dados")
        if not isinstance(dados, dict) or not any(t in dados for t in ("produtos", "pedidos", "config")):
            raise ValueError("estrutura invalida")
    except Exception:
        return RedirectResponse("/admin/pedidos?import=erro", status_code=303)
    conn = db.conectar()
    try:
        # limpa o estado atual (ordem qualquer: sem FK entre tabelas)
        for t in TABELAS:
            conn.execute(f"DELETE FROM {t}")
        # restaura na ordem das tabelas do backup, com os IDs originais
        for t in TABELAS:
            for linha in dados.get(t) or []:
                cols = [c for c in linha.keys()]
                placeholders = ",".join("?" * len(cols))
                conn.execute(
                    f"INSERT INTO {t} ({','.join(cols)}) VALUES ({placeholders})",
                    tuple(linha[c] for c in cols))
        conn.commit()
    except Exception:
        conn.rollback()
        return RedirectResponse("/admin/pedidos?import=erro", status_code=303)
    finally:
        conn.close()
    return RedirectResponse("/admin/pedidos?import=ok", status_code=303)


@app.post("/admin/produto/{slug}/deletar")
def admin_produto_deletar(request: Request, slug: str):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    db.deletar_produto(slug)
    return RedirectResponse("/admin/produtos")


def _foto_para_github(slug: str, caminho: Path) -> None:
    """Best-effort: publica fotos_produtos/{slug}.jpg no GitHub para a foto persistir
    (no Render o disco é efêmero e some no redeploy). Nunca derruba o upload local.

    - Com GITHUB_TOKEN + GITHUB_REPO (ex: "usuario/repo") no .env: usa a API de
      conteúdo do GitHub (branch GITHUB_BRANCH, padrão main).
    - Sem token: tenta git add/commit/push local (funciona no dev com remote
      configurado; no Render falha em silêncio).
    """
    try:
        dados = caminho.read_bytes()
    except Exception:
        return
    path = f"fotos_produtos/{slug}.jpg"
    repo = os.getenv("GITHUB_REPO", "").strip()
    token = os.getenv("GITHUB_TOKEN", "").strip()
    branch = (os.getenv("GITHUB_BRANCH", "main") or "main").strip()
    if token and repo:
        try:
            import base64
            api = f"https://api.github.com/repos/{repo}/contents/{path}"
            headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                       "User-Agent": "gigi-app", "X-GitHub-Api-Version": "2022-11-28"}
            sha = None
            try:
                req = urllib.request.Request(f"{api}?ref={urllib.parse.quote(branch)}", headers=headers)
                with urllib.request.urlopen(req, timeout=20) as r:
                    sha = json.loads(r.read().decode("utf-8")).get("sha")
            except Exception:
                sha = None  # arquivo ainda nao existe no repo
            body = {"message": f"foto: {slug}.jpg (admin)", "branch": branch,
                    "content": base64.b64encode(dados).decode("ascii")}
            if sha:
                body["sha"] = sha
            req = urllib.request.Request(api, data=json.dumps(body).encode("utf-8"),
                                         headers={**headers, "Content-Type": "application/json"}, method="PUT")
            with urllib.request.urlopen(req, timeout=30) as r:
                r.read()
            print(f"[foto] {path} enviado ao GitHub ({repo}@{branch})")
        except Exception as e:
            print(f"[foto] falhou ao enviar {path} pela API do GitHub: {e}")
        return
    # fallback: git local (dev). No Render nao há credencial de push -> falha em silêncio.
    if not (BASE_DIR / ".git").exists():
        return
    try:
        import subprocess
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        r = subprocess.run(["git", "add", "--", path], cwd=BASE_DIR, capture_output=True, timeout=20, env=env)
        if r.returncode != 0:
            return
        r = subprocess.run(["git", "commit", "-m", f"foto: {slug}.jpg (admin)", "--", path],
                           cwd=BASE_DIR, capture_output=True, timeout=20, env=env)
        if r.returncode != 0:
            return  # nada novo para commitar
        subprocess.run(["git", "push", "origin", f"HEAD:{branch}"],
                       cwd=BASE_DIR, capture_output=True, timeout=40, env=env)
        print(f"[foto] {path} commitado e enviado via git ({branch})")
    except Exception as e:
        print(f"[foto] git local nao enviou {path}: {e}")


@app.post("/admin/produto/{slug}/foto")
async def admin_produto_foto(request: Request, slug: str, foto: UploadFile = File(...)):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    from PIL import Image
    import io
    dados = await foto.read()
    img = Image.open(io.BytesIO(dados)).convert("RGB")
    caminho = BASE_DIR / "fotos_produtos" / f"{slug}.jpg"
    img.save(caminho, quality=88)
    _foto_para_github(slug, caminho)  # persiste no GitHub (sobrevive ao redeploy no Render)
    return RedirectResponse("/admin/produtos")


def _limpar_chave_pix(tipo: str, valor: str) -> str:
    """Guarda a chave limpa: cpf/cnpj/telefone -> so digitos; email/aleatoria -> texto."""
    v = (valor or "").strip()
    if tipo in ("cpf", "cnpj", "telefone"):
        return so_digitos(v)
    return v


@app.post("/admin/config")
def admin_config(request: Request, pix_tipo: str = Form("aleatoria"), pix_chave: str = Form(""),
                 pix_nome: str = Form(""), pix_cidade: str = Form(""), whatsapp: str = Form("")):
    if not admin_logado(request):
        return RedirectResponse("/admin")
    tipo = pix_tipo if pix_tipo in ("cpf", "cnpj", "email", "telefone", "aleatoria") else "aleatoria"
    chave = _limpar_chave_pix(tipo, pix_chave)
    if chave:
        db.set_config("pix_chave", chave)
        db.set_config("pix_tipo", tipo)
        os.environ["PIX_CHAVE"] = chave
    if pix_nome.strip():
        db.set_config("pix_nome", pix_nome.strip())
        os.environ["PIX_NOME"] = pix_nome.strip()
    if pix_cidade.strip():
        db.set_config("pix_cidade", pix_cidade.strip())
        os.environ["PIX_CIDADE"] = pix_cidade.strip()
    if whatsapp.strip():
        db.set_config("whatsapp", so_digitos(whatsapp))
        os.environ["WHATSAPP_NUMERO"] = so_digitos(whatsapp)
    return RedirectResponse("/admin/pedidos")


# ---------- admin: modo do site (recesso / manutenção) ----------
@app.get("/admin/site", response_class=HTMLResponse)
def admin_site(request: Request):
    """Card de configuração do modo do site: no ar / recesso / manutenção.
    Com recesso ou manutenção ativo, a vitrine inteira exibe a tela de aviso."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    ctx = context_base(request)
    ctx.update({
        "bloqueio": _dados_bloqueio(),
        "modo_atual": db.get_config("modo_bloqueio", "0"),
        "cfg_recesso_motivo": db.get_config("recesso_motivo", ""),
        "cfg_recesso_gratidao": db.get_config("recesso_gratidao", ""),
        "cfg_recesso_motivacao": db.get_config("recesso_motivacao", ""),
        "cfg_data_inicio": db.get_config("recesso_data_inicio", ""),
        "cfg_data_fim": db.get_config("recesso_data_fim", ""),
        "cfg_manutencao_mensagem": db.get_config("manutencao_mensagem", ""),
        "cfg_manutencao_motivacao": db.get_config("manutencao_motivacao", ""),
        "padrao_motivo": RECESSO_MOTIVO_PADRAO,
        "padrao_gratidao": RECESSO_GRATIDAO_PADRAO,
        "padrao_motivacao": RECESSO_MOTIVACAO_PADRAO,
        "padrao_manutencao": MANUTENCAO_MSG_PADRAO,
        "padrao_manutencao_motivacao": MANUTENCAO_MOTIVACAO_PADRAO,
        "salvo": request.query_params.get("salvo", ""),
    })
    return templates.TemplateResponse("admin/site.html", ctx)


@app.post("/admin/site/modo")
def admin_site_modo(request: Request, modo: str = Form("0"),
                    recesso_data_inicio: str = Form(""), recesso_data_fim: str = Form(""),
                    recesso_motivo: str = Form(""), recesso_gratidao: str = Form(""),
                    recesso_motivacao: str = Form(""), manutencao_mensagem: str = Form(""),
                    manutencao_motivacao: str = Form("")):
    """Salva o modo do site e os textos/datas. Campo de texto vazio = usa o padrão.
    Datas vazias ou inválidas são ignoradas (a tela esconde o período)."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    modo = modo if modo in MODOS_BLOQUEIO else "0"
    db.set_config("modo_bloqueio", modo)
    for chave, valor in (("recesso_data_inicio", recesso_data_inicio),
                         ("recesso_data_fim", recesso_data_fim)):
        v = (valor or "").strip()
        if not v or re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            db.set_config(chave, v)
    db.set_config("recesso_motivo", recesso_motivo.strip())
    db.set_config("recesso_gratidao", recesso_gratidao.strip())
    db.set_config("recesso_motivacao", recesso_motivacao.strip())
    db.set_config("manutencao_mensagem", manutencao_mensagem.strip())
    db.set_config("manutencao_motivacao", manutencao_motivacao.strip())
    # Com um modo de bloqueio ativo, o salvar NÃO volta ao admin: abre direto a
    # TELA DE AVISO ("/" cai no middleware de bloqueio) — o dono já confere como
    # o cliente vê. Para voltar ao admin, é só acessar /admin. Site no ar (0)
    # volta para o card com a confirmação de salvo.
    if modo in MODOS_BLOQUEIO:
        return RedirectResponse("/", status_code=303)
    return RedirectResponse("/admin/site?salvo=1", status_code=303)


@app.get("/api/health")
def health():
    return {"ok": True, "hora": time.strftime("%Y-%m-%d %H:%M:%S")}


@app.api_route("/midia/{nome}", methods=["GET", "HEAD"])
def midia(nome: str, request: Request):
    """Serve a imagem do post direto do banco (estavel no Render, onde o disco
    e efemero): a API da Meta baixa a imagem por esta URL publica.
    HEAD e suportado porque o crawler da Meta faz HEAD antes do GET."""
    nome = os.path.basename((nome or "").strip())
    r = db.get_imagem_post(nome)
    if not r:
        return JSONResponse({"erro": "nao encontrada"}, status_code=404)
    headers = {"Cache-Control": "public, max-age=3600",
               "Content-Length": str(len(r["dados"])),
               "Accept-Ranges": "bytes"}
    if request.method == "HEAD":
        return Response(status_code=200, media_type="image/jpeg", headers=headers)
    return Response(content=r["dados"], media_type="image/jpeg", headers=headers)


def _registrar_historico(entry: dict) -> None:
    """Guarda no banco o historico dos ultimos posts (max 20, mostra 5)."""
    try:
        hist = json.loads(db.get_config("post_historico", "[]"))
    except Exception:
        hist = []
    if not isinstance(hist, list):
        hist = []
    hist.insert(0, entry)
    db.set_config("post_historico", json.dumps(hist[:20]))


def _ler_historico(limite: int = 5) -> list:
    try:
        return json.loads(db.get_config("post_historico", "[]"))[:limite]
    except Exception:
        return []


def _limpar_posts_antigos(stem_atual: str, pastas: list | None = None) -> int:
    """Apaga os arquivos gerados de posts ANTIGOS (automacao/out e static/img/posts),
    mantendo so os do post que acabou de ser criado e os *_hoje (sempre sobrescritos).
    O historico completo fica no banco (post_historico + post_images, servidas por
    /midia/...), entao nao precisa ficar deletando post antigo na mao.
    Retorna quantos arquivos foram apagados."""
    if pastas is None:
        pastas = [OUT_POSTS, BASE_DIR / "static" / "img" / "posts"]
    stem_atual = (stem_atual or "").strip()
    # base do carimbo (post_20261204_145434_slug -> 20261204_145434_slug) para
    # casar com a legenda do mesmo post (legenda_20261204_145434_slug)
    base_atual = stem_atual[5:] if stem_atual.startswith("post_") else stem_atual
    apagados = 0
    for pasta in pastas:
        if not pasta or not Path(pasta).exists():
            continue
        for f in Path(pasta).iterdir():
            if not f.is_file() or f.name == "rotacao.txt":
                continue
            if f.stem.endswith("_hoje"):
                continue  # post_hoje/legenda_hoje sao sobrescritos no proximo post
            if not (f.name.startswith("post_") or f.name.startswith("legenda_")):
                continue
            if base_atual and base_atual in f.stem:
                continue  # e do post atual (imagem e legenda)
            try:
                f.unlink()
                apagados += 1
            except OSError:
                pass
    return apagados


def _executar_posts(forcar: bool) -> dict:
    """Logica comum do cron e do botao 'Postar agora'.
    forcar=True ignora os horarios e posta na hora. Retorna dict resultado."""
    from automacao import gerar_post, publicar_instagram
    BRT = timezone(timedelta(hours=-3))  # Brasilia nao tem mais horario de verao
    agora = datetime.now(BRT)
    hoje = agora.strftime("%Y-%m-%d")
    horarios = _ler_horarios() or ["07:00"]
    slots = []
    if forcar:
        slots = ["agora"]
    else:
        for h in horarios:
            try:
                hh, mm = map(int, str(h).split(":"))
            except Exception:
                continue
            slot = agora.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if db.get_config(f"post_feito_{h}", "") == hoje:
                continue  # ja postou nesse horario hoje
            if slot <= agora < slot + timedelta(minutes=15):
                slots.append(h)
    if not slots:
        return {"ok": True, "postado": False,
                "motivo": "fora dos horarios salvos ou ja postou hoje",
                "horarios": horarios, "agora_brt": agora.strftime("%H:%M")}
    resultados = []
    for h in slots:
        try:
            img, leg, produto = gerar_post.gerar()
            media_id = publicar_instagram.main(img.name)  # imagem unica por post
            if not media_id:
                # main() retorna None quando nao ha token configurado ou a API recusou:
                # registrar como FALHA para nao fingir que postou
                raise RuntimeError("publicacao nao confirmada pela API da Meta "
                                   "(verifique IG_USER_ID/IG_ACCESS_TOKEN e os logs)")
            if h != "agora":
                db.set_config(f"post_feito_{h}", hoje)
            item = {"horario": h, "produto": produto.get("nome"),
                    "imagem": img.name, "ok": True, "media_id": media_id}
            resultados.append(item)
            _registrar_historico({"hora": agora.strftime("%d/%m %H:%M"), "ok": True,
                                  "status": 200, "produto": produto.get("nome"),
                                  "slug": produto.get("slug"),
                                  "imagem": img.name, "media_id": media_id})
            # post publicado: limpa os arquivos dos posts antigos (historico fica no banco)
            try:
                n_apagados = _limpar_posts_antigos(img.stem)
                if n_apagados:
                    print(f"[posts] limpeza: {n_apagados} arquivo(s) de posts antigos apagados")
            except Exception as e:
                print(f"[posts] aviso: falha ao limpar posts antigos: {e}")
        except Exception as e:
            msg = str(e)
            m = re.search(r"HTTP (\d{3})", msg)
            status = int(m.group(1)) if m else 500
            resultados.append({"horario": h, "ok": False, "erro": msg[:200]})
            _registrar_historico({"hora": agora.strftime("%d/%m %H:%M"), "ok": False,
                                  "status": status, "erro": msg[:200]})
    return {"ok": True, "postados": resultados}


@app.post("/admin/automacao/postar")
async def automacao_postar(request: Request, forcar: str = ""):
    """Endpoint para o Cron Job (rodar a cada 15 min, ex: */15 * * * *):
    posta nos horarios salvos em /admin/posts (horario de Brasilia, UTC-3),
    um produto por horario (rotacao). ?forcar=1 posta na hora (teste manual).
    Protegido pelo header X-Automacao-Secret (variavel AUTOMACAO_SECRET)."""
    secret = os.getenv("AUTOMACAO_SECRET", "").strip()
    if not secret or request.headers.get("X-Automacao-Secret", "") != secret:
        return JSONResponse({"erro": "nao autorizado"}, status_code=401)
    if db.get_config("post_instagram_pausado", "0") == "1":
        return JSONResponse({"ok": False, "pausado": True,
                             "mensagem": "post automatico pausado pelo admin"})
    try:
        return JSONResponse(_executar_posts(forcar=forcar == "1"))
    except Exception as e:
        return JSONResponse({"ok": False, "erro": f"{type(e).__name__}: {e}"},
                            status_code=500)


@app.post("/admin/posts/postar_agora")
def admin_posts_postar_agora(request: Request):
    """Botao 'Postar agora' do painel: ignora os horarios e posta na hora."""
    if not admin_logado(request):
        return RedirectResponse("/admin")
    if db.get_config("post_instagram_pausado", "0") == "1":
        return RedirectResponse("/admin/posts?pausado=1")
    try:
        resultado = _executar_posts(forcar=True)
        postados = resultado.get("postados") or []
        if postados and all(r.get("ok") for r in postados):
            return RedirectResponse("/admin/posts?postado=1")
        return RedirectResponse("/admin/posts?erro=1")
    except Exception as e:
        _registrar_historico({"hora": datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m %H:%M"),
                              "ok": False, "status": 500, "erro": str(e)[:200]})
        return RedirectResponse("/admin/posts?erro=1")


# ---------- pagina de erro amigavel (nada de tela branca / JSON cru) ----------
from fastapi import HTTPException

@app.exception_handler(500)
async def erro_500(request: Request, exc: Exception):
    return HTMLResponse(
        "<html><body style='font-family:sans-serif;background:#FAF6EF;color:#2B2118;display:flex;"
        "min-height:100vh;align-items:center;justify-content:center;text-align:center'>"
        "<div><h1 style='font-size:2rem'>🥖 Ops — algo deu errado</h1>"
        "<p>Recarregue a página. Se persistir, chame no WhatsApp.</p>"
        f"<p style='color:#999;font-size:.8rem'>{type(exc).__name__}</p></div></body></html>",
        status_code=500)


@app.exception_handler(HTTPException)
async def http_exc(request: Request, exc: HTTPException):
    # 405 (metodo errado) em área admin vira redirect; resto devolve JSON normal
    if exc.status_code == 405 and request.url.path.startswith("/admin"):
        return RedirectResponse("/admin/pedidos" if admin_logado(request) else "/admin")
    return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)), reload=True)
