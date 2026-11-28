"""Testa a conexao com o banco Turso real (le TURSO_DATABASE_URL e TURSO_AUTH_TOKEN do .env).

Rode na pasta gigi_app:
    .venv\Scripts\python.exe scripts/testar_turso.py

Nao cria pedido — so cria as tabelas (se nao existirem), lista os produtos e
confere a tabela de configuracoes. Seguro rodar no banco de producao.
"""
from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

# carrega .env sem senha nenhuma envolvida
env = BASE / ".env"
if env.exists():
    import os
    for linha in env.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            k, v = linha.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

import db  # noqa: E402

if not db._usar_turso():
    print("❌ TURSO_DATABASE_URL nao encontrada no .env")
    print("   Edite o .env e coloque:")
    print("   TURSO_DATABASE_URL=libsql://gigi-milton.aws-sa-east-1.turso.io")
    print("   TURSO_AUTH_TOKEN=<token que voce gerou no painel do Turso>")
    sys.exit(1)

print("🔌 Conectando em", db.os.getenv("TURSO_DATABASE_URL"), "...")
db.init_db(seed=True)
produtos = db.listar_produtos()
print(f"✅ Conectado! Tabelas criadas. Produtos no banco: {len(produtos)}")
for p in produtos[:3]:
    print("   -", p["nome"], f"R$ {p['preco']:.2f}", f"estoque {p['estoque']}")
print("✅ Banco Turso pronto pro Render!")
