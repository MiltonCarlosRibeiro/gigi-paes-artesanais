"""Testes do modo bloqueio (recesso/manutencao) — roda contra o servidor local em 127.0.0.1:8000.
Uso: .venv/Scripts/python.exe scripts/teste_bloqueio.py
"""
import urllib.request, urllib.parse, http.cookiejar, json, sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows pode estar em cp932/cp850

BASE = "http://127.0.0.1:8000"
falhas = []

def check(nome, cond, extra=""):
    print(("OK   " if cond else "FALHOU ") + nome + (f" | {extra}" if extra else ""))
    if not cond:
        falhas.append(nome)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), NoRedirect)

def req(path, method="GET", dados=None, seguir=False):
    data = urllib.parse.urlencode(dados).encode("utf-8") if dados is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    try:
        resp = opener.open(r)
        return resp.status, resp.read().decode("utf-8", "ignore"), {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        hdrs = {k.lower(): v for k, v in e.headers.items()}
        if seguir and e.code in (301, 302, 303, 307) and "location" in hdrs:
            return req(hdrs["location"], "GET", None, seguir)
        return e.code, body, hdrs

# senha do .env
senha = [l.split("=", 1)[1].strip() for l in open(".env", encoding="utf-8") if l.startswith("ADMIN_SENHA=")][0]

print("== 0. login admin + garante modo=0 (limpa testes anteriores) ==")
st, _, h = req("/admin/login", "POST", {"senha": senha})
check("POST /admin/login -> 307 + cookie", st == 307 and any("gigi_admin" in v for k, v in h.items() if k.lower() == "set-cookie"), f"status={st}")
req("/admin/site/modo", "POST", {"modo": "0"})

print("== 1. site normal (sem bloqueio) ==")
st, body, _ = req("/")
check("GET / -> 200", st == 200, f"status={st}")
st, body, _ = req("/api/produtos")
check("GET /api/produtos -> 200", st == 200, f"status={st}")

print("== 3. admin/site ==")
st, body, _ = req("/admin/site")
check("GET /admin/site logado -> 200", st == 200 and "Modo do Site" in body, f"status={st}")

print("== 4. ativa RECESSO com datas + motivo UTF-8 ==")
st, _, h = req("/admin/site/modo", "POST", {
    "modo": "recesso",
    "recesso_data_inicio": "2026-12-24",
    "recesso_data_fim": "2027-01-06",
    "recesso_motivo": "Recesso de fim de ano da família GIGI! 🎄✨",
})
check("POST modo=recesso -> 303", st == 303, f"status={st}")
check("salvar com modo ativo abre a PÁGINA BLOQUEADA (Location /)", h.get("location") == "/", f"Location={h.get('location')}")

print("== 5. vitrine bloqueada (recesso de Natal) ==")
st, body, _ = req("/")
check("GET / -> 503", st == 503, f"status={st}")
check("tela mostra 'Estamos de Recesso de Natal'", "Estamos de Recesso de Natal" in body)
check("tela mostra ícone do Papai Noel", "🎅" in body)
check("tela mostra período dd/mm/yyyy", "do dia 24/12/2026 à 06/01/2027" in body)
check("motivo customizado UTF-8 integro", "Recesso de fim de ano da família GIGI! 🎄✨" in body)
check("gratidão padrão com emoji", "Obrigado por um ano incrível! 🥖💚" in body)
check("gratidão padrão com Feliz Natal", "Feliz Natal e um Ano Novo" in body)
check("motivação padrão próximo ano", "próximo ano venha repleto de saúde" in body)
for p in ("/checkout", "/nossa-historia", "/acompanhar/GIGI-TESTE"):
    st, _, _ = req(p)
    check(f"GET {p} -> 503", st == 503, f"status={st}")

print("== 6. APIs bloqueadas (JSON 503) ==")
st, body, _ = req("/api/produtos")
check("GET /api/produtos -> 503 JSON", st == 503 and "erro" in body, f"status={st}")
st, body, _ = req("/api/pedido", "POST", {"nome": "Teste", "whatsapp": "19999999999", "itens": []})
check("POST /api/pedido -> 503 JSON", st == 503 and "erro" in body, f"status={st}")
st, body, _ = req("/api/cidades")
check("GET /api/cidades -> 503", st == 503, f"status={st}")

print("== 7. exceções continuam livres ==")
st, _, _ = req("/api/health")
check("GET /api/health -> 200", st == 200, f"status={st}")
st, _, _ = req("/static/css/style.css")
check("GET /static/css/style.css -> 200", st == 200, f"status={st}")
st, body, _ = req("/admin/pedidos")
check("GET /admin/pedidos logado -> 200", st == 200, f"status={st}")
st, body, _ = req("/admin/site")
check("GET /admin/site logado -> 200 com status recesso", st == 200 and "Site em RECESSO DE NATAL" in body, f"status={st}")

print("== 8. anonimo nao consegue alterar ==")
opener2 = urllib.request.build_opener(NoRedirect)
r = urllib.request.Request(BASE + "/admin/site/modo", data=urllib.parse.urlencode({"modo": "0"}).encode(), method="POST")
try:
    resp = opener2.open(r)
    st_anon = resp.status
except urllib.error.HTTPError as e:
    st_anon = e.code
check("POST anonimo -> 307 para /admin", st_anon == 307, f"status={st_anon}")
st, body, _ = req("/")
check("modo continua recesso (anonimo nao alterou)", st == 503, f"status={st}")

print("== 9. troca para MANUTENÇÃO ==")
st, _, h = req("/admin/site/modo", "POST", {"modo": "manutencao", "manutencao_mensagem": "Trocaremos de servidor. Voltamos já! 🚀"})
check("POST modo=manutencao -> 303", st == 303, f"status={st}")
check("salvar manutenção também abre a PÁGINA BLOQUEADA (Location /)", h.get("location") == "/", f"Location={h.get('location')}")
st, body, _ = req("/")
check("GET / -> 503", st == 503, f"status={st}")
check("tela mostra 'Estamos em Manutenção'", "Estamos em Manutenção" in body)
check("mensagem customizada UTF-8", "Trocaremos de servidor. Voltamos já! 🚀" in body)
check("frase motivante padrão", "A boa massa precisa de tempo para fermentar" in body)
check("NAO mostra tela de recesso", "Estamos de Recesso" not in body)

print("== 10. volta ao normal (modo=0) ==")
st, _, h = req("/admin/site/modo", "POST", {"modo": "0"})
check("POST modo=0 -> 303", st == 303, f"status={st}")
check("salvar com site no ar VOLTA ao admin (Location /admin/site?salvo=1)", h.get("location") == "/admin/site?salvo=1", f"Location={h.get('location')}")
st, body, _ = req("/")
check("GET / -> 200 (site no ar)", st == 200 and "Estamos de Recesso" not in body and "Manutenção" not in body, f"status={st}")
st, body, _ = req("/api/produtos")
check("GET /api/produtos -> 200", st == 200, f"status={st}")
st, body, _ = req("/admin/site")
check("admin/site mostra 'Site no ar'", st == 200 and "Site no ar" in body, f"status={st}")

print("== 11. recesso SEM datas (período escondido) ==")
st, _, _ = req("/admin/site/modo", "POST", {"modo": "recesso", "recesso_data_inicio": "", "recesso_data_fim": "", "recesso_motivo": ""})
st, body, _ = req("/")
check("GET / -> 503", st == 503, f"status={st}")
check("período NAO aparece sem datas", "do dia" not in body)
check("motivo vazio -> padrão de Natal", "Papai Noel chegou mais cedo" in body)
req("/admin/site/modo", "POST", {"modo": "0"})

print()
if falhas:
    print(f"❌ {len(falhas)} FALHAS: {falhas}")
    sys.exit(1)
print("✅ TODOS OS TESTES PASSARAM")
