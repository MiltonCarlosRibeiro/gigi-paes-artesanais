"""Aplica as datas do recesso de fim de ano (21/12/2026 a 04/01/2027) na config,
no SQLite local E no Turso (produção). NÃO ativa o modo de bloqueio: o site
continua no ar; as datas só ficam salvas para o card /admin/site abrir preenchido.
Uso: .venv/Scripts/python.exe scripts/aplicar_datas_recesso.py
"""
import os, sqlite3, sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent.parent
DATAS = {"recesso_data_inicio": "2026-12-21", "recesso_data_fim": "2027-01-04"}

# carrega .env (sem exibir segredos)
for linha in (BASE / ".env").read_text(encoding="utf-8").splitlines():
    linha = linha.strip()
    if linha and not linha.startswith("#") and "=" in linha:
        k, v = linha.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

SQL = ("INSERT INTO config (chave,valor) VALUES (?,?) "
       "ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor")

def aplicar(conn, rotulo):
    print(f"--- {rotulo} ---")
    for k in ("modo_bloqueio", *DATAS):
        r = conn.execute("SELECT valor FROM config WHERE chave=?", (k,)).fetchone()
        print(f"  antes: {k} = {r[0] if r else '(vazio)'}")
    for k, v in DATAS.items():
        conn.execute(SQL, (k, v))
    conn.commit()
    for k in ("modo_bloqueio", *DATAS):
        r = conn.execute("SELECT valor FROM config WHERE chave=?", (k,)).fetchone()
        print(f"  depois: {k} = {r[0] if r else '(vazio)'}")

# 1) SQLite local
conn = sqlite3.connect(BASE / "data" / "gigi.db")
aplicar(conn, "SQLite local (data/gigi.db)")
conn.close()

# 2) Turso (produção)
url = os.getenv("TURSO_DATABASE_URL", "").strip()
if url:
    try:
        import libsql
    except ImportError:
        import libsql_experimental as libsql
    kwargs = {}
    token = os.getenv("TURSO_AUTH_TOKEN", "").strip()
    if token:
        kwargs["auth_token"] = token
    conn = libsql.connect(url, **kwargs)
    aplicar(conn, "Turso (PRODUÇÃO)")
    conn.close()
else:
    print("TURSO_DATABASE_URL não configurado — pulando produção.")

print("\n✅ Datas aplicadas. modo_bloqueio NÃO foi alterado (site segue no ar).")
