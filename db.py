"""Camada de dados da GIGI.

Desenvolvimento local: SQLite em arquivo (data/gigi.db) - zero configuracao.
Producao gratis (Render/Vercel, disco efemero): configure TURSO_DATABASE_URL e
TURSO_AUTH_TOKEN no .env para usar um banco SQLite serverless persistente
(Turso, plano free) via libsql. O mesmo codigo SQL funciona nos dois.
"""
from __future__ import annotations

import os
import sqlite3
import threading
import time
from datetime import datetime, timedelta
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "gigi.db"
_lock = threading.Lock()


def agora_br() -> str:
    """Hora de Brasilia (UTC-3) — o servidor do Render está em UTC, 3h a mais."""
    return (datetime.utcnow() - timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S")

CIDADES_PADRAO = [
    "Americana",
    "Santa Bárbara d'Oeste",
    "Nova Odessa",
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT UNIQUE NOT NULL,
    nome TEXT NOT NULL,
    descricao TEXT NOT NULL,
    preco REAL NOT NULL,
    peso TEXT NOT NULL DEFAULT '',
    tag TEXT NOT NULL DEFAULT '',
    estoque INTEGER NOT NULL DEFAULT 0,
    ativo INTEGER NOT NULL DEFAULT 1,
    ordem INTEGER NOT NULL DEFAULT 0,
    desconto REAL NOT NULL DEFAULT 0,          -- valor em R$ abatido do preco (0 = sem desconto)
    multiplo INTEGER NOT NULL DEFAULT 1,       -- venda em lote: so aceita qtd multipla deste numero (minimo)
    selo TEXT NOT NULL DEFAULT ''              -- texto do selo verde acima do preco (ex: bandeja de 8 un, a unidade)
);
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT UNIQUE NOT NULL,
    nome TEXT NOT NULL,
    whatsapp TEXT NOT NULL,
    tipo TEXT NOT NULL DEFAULT 'entrega',      -- entrega | retirada
    cidade TEXT NOT NULL DEFAULT '',
    endereco TEXT NOT NULL DEFAULT '',
    numero TEXT NOT NULL DEFAULT '',
    complemento TEXT NOT NULL DEFAULT '',
    bairro TEXT NOT NULL DEFAULT '',
    observacao TEXT NOT NULL DEFAULT '',
    itens TEXT NOT NULL,                        -- JSON [{slug,nome,preco,qtd}]
    total REAL NOT NULL,                        -- subtotal dos itens
    frete REAL NOT NULL DEFAULT 0,
    data_entrega TEXT NOT NULL DEFAULT '',       -- YYYY-MM-DD escolhida pelo cliente
    horario_entrega TEXT NOT NULL DEFAULT '',    -- faixa de horario preferida
    status TEXT NOT NULL DEFAULT 'aguardando_pagamento',
    pago_em TEXT,
    criado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS bloqueios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data TEXT UNIQUE NOT NULL                  -- YYYY-MM-DD que a loja NAO atende entrega
);
CREATE TABLE IF NOT EXISTS whatsapp_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_codigo TEXT NOT NULL,
    status TEXT NOT NULL,
    canal TEXT NOT NULL,                        -- 'api' (enviado de verdade) ou 'link' (wa.me gerado)
    enviado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS config (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cidades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT UNIQUE NOT NULL,
    ativa INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS post_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    ultimo_indice INTEGER NOT NULL DEFAULT -1
);
CREATE TABLE IF NOT EXISTS post_images (
    nome TEXT PRIMARY KEY,
    dados BLOB NOT NULL,
    criado_em TEXT NOT NULL
);
"""


def _usar_turso() -> bool:
    return bool(os.getenv("TURSO_DATABASE_URL"))


# No modo Turso uma conexao nova por query custa ~1s de handshake HTTPS no Render,
# entao reutilizamos UMA conexao global (o _lock ja serializa o acesso).
_conn_turso = None


def conectar() -> sqlite3.Connection:
    """Retorna conexao sqlite3 (local) ou cliente libsql (Turso, cacheada)."""
    global _conn_turso
    if _usar_turso():
        if _conn_turso is None:
            DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            try:
                import libsql  # pacote novo (Turso)
            except ImportError:
                import libsql_experimental as libsql  # type: ignore
            kwargs = {}
            token = os.getenv("TURSO_AUTH_TOKEN", "").strip()
            if token:
                kwargs["auth_token"] = token
            conn = libsql.connect(os.getenv("TURSO_DATABASE_URL"), **kwargs)
            try:
                conn.execute("PRAGMA busy_timeout = 5000")
            except Exception:
                pass
            _conn_turso = conn
        return _conn_turso  # type: ignore
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _fechar(conn) -> None:
    """Fecha so conexoes locais; a do Turso fica aberta (cache global)."""
    if not _usar_turso():
        conn.close()


def _resetar_turso() -> None:
    global _conn_turso
    if _conn_turso is not None:
        try:
            _conn_turso.close()
        except Exception:
            pass
        _conn_turso = None


def _migrar(conn) -> None:
    """Adiciona colunas novas em bancos ja existentes (ALTER TABLE nao tem IF NOT EXISTS)."""
    colunas = {
        "produtos": [("desconto", "REAL NOT NULL DEFAULT 0"),
                     ("multiplo", "INTEGER NOT NULL DEFAULT 1"),
                     ("selo", "TEXT NOT NULL DEFAULT ''")],
        "pedidos": [
            ("cidade", "TEXT NOT NULL DEFAULT ''"),
            ("numero", "TEXT NOT NULL DEFAULT ''"),
            ("complemento", "TEXT NOT NULL DEFAULT ''"),
            ("frete", "REAL NOT NULL DEFAULT 0"),
            ("data_entrega", "TEXT NOT NULL DEFAULT ''"),
            ("horario_entrega", "TEXT NOT NULL DEFAULT ''"),
            ("email", "TEXT NOT NULL DEFAULT ''"),
        ],
    }
    for tabela, cols in colunas.items():
        try:
            existentes = {r[1] for r in conn.execute(f"PRAGMA table_info({tabela})").fetchall()}
        except Exception:
            continue
        for nome, tipo in cols:
            if nome not in existentes:
                try:
                    conn.execute(f"ALTER TABLE {tabela} ADD COLUMN {nome} {tipo}")
                except Exception:
                    pass
    # multiplo padrao por produto (venda em lote: so em multiplos do minimo)
    try:
        conn.execute("UPDATE produtos SET multiplo=8 WHERE slug='crustoli' AND multiplo=1")
        # rosca hungara vende so em bandeja de 6 un (multiplos de 6): 4 -> 6 em bancos ja existentes
        conn.execute("UPDATE produtos SET multiplo=6 WHERE slug='rosca-hungara' AND multiplo IN (1, 4)")
        conn.execute("UPDATE produtos SET peso='60g bandeja com 6 und ≈ 360g' WHERE slug='rosca-hungara' AND peso LIKE '%bandeja com 4 und%'")
        # preco da rosca: R$ 6,00/un -> bandeja de 6 un = R$ 36,00 (antes R$ 4,00/un)
        conn.execute("UPDATE produtos SET preco=6.0 WHERE slug='rosca-hungara' AND preco=4.0")
        # card economico (bandeja de 2 un = R$ 12,00) entra no catalogo padrao de bancos ja existentes
        conn.execute(
            """INSERT OR IGNORE INTO produtos (slug,nome,descricao,preco,peso,tag,estoque,ativo,ordem,desconto,multiplo,selo)
               VALUES ('rosca-hungara-economica','Rosca Húngara Econômica',
                       'Rosca doce macia, com toque de baunilha e raspas de limão. Feita à mão, como a receita húngara da família.',
                       6.0,'60g bandeja com 2 und ≈ 120g','Bandeja com 2 un',40,1,5,0,2,'')""")
    except Exception:
        pass


def init_db(seed: bool = True) -> None:
    with _lock:
        conn = conectar()
        try:
            conn.executescript(SCHEMA)
            _migrar(conn)
            if seed:
                from produtos import PRODUTOS, CONFIG_PADRAO
                # banco zerado (reset do admin) nao volta a semear produtos demo
                flag = conn.execute("SELECT valor FROM config WHERE chave='seed_produtos'").fetchone()
                semear_produtos = True if flag is None else (flag["valor"] != "0")
                if semear_produtos:
                    for p in PRODUTOS:
                        conn.execute(
                            """INSERT OR IGNORE INTO produtos
                               (slug,nome,descricao,preco,peso,tag,estoque,ativo,ordem,desconto,multiplo)
                               VALUES (?,?,?,?,?,?,?,1,?,?,?)""",
                            (p["slug"], p["nome"], p["descricao"], p["preco"],
                             p["peso"], p.get("tag", ""), p["estoque"], p["ordem"],
                             float(p.get("desconto", 0) or 0), int(p.get("multiplo", 1) or 1)))
                for k, v in CONFIG_PADRAO.items():
                    conn.execute("INSERT OR IGNORE INTO config (chave,valor) VALUES (?,?)", (k, v))
                for c in CIDADES_PADRAO:
                    conn.execute("INSERT OR IGNORE INTO cidades (nome,ativa) VALUES (?,1)", (c,))
            conn.commit()
        finally:
            _fechar(conn)


# ---------- helpers genericos ----------

def query(sql: str, params=(), um=False):
    with _lock:
        try:
            conn = conectar()
            cur = conn.execute(sql, params)
            cols = [c[0] for c in cur.description] if cur.description else []
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            conn.commit()
            return (rows[0] if rows else None) if um else rows
        except Exception:
            if _usar_turso():
                _resetar_turso()  # conexao pode ter caido; reabre na proxima
            raise
        finally:
            if not _usar_turso():
                try:
                    conn.close()
                except Exception:
                    pass


def execute(sql: str, params=()) -> int:
    with _lock:
        try:
            conn = conectar()
            cur = conn.execute(sql, params)
            conn.commit()
            return cur.lastrowid or 0
        except Exception:
            if _usar_turso():
                _resetar_turso()
            raise
        finally:
            if not _usar_turso():
                try:
                    conn.close()
                except Exception:
                    pass


# ---------- produtos ----------

# Cache em memoria para leitura frequente (cada query no Turso custa ~0.4s desde o Render)
_cache_produtos: tuple = (0.0, None)   # (timestamp, lista)
CACHE_PRODUTOS_TTL = 5                 # segundos


def listar_produtos(ativos_apenas: bool = True):
    global _cache_produtos
    if ativos_apenas:  # cache so vale para a listagem publica (ativos)
        agora = time.time()
        ts, lista = _cache_produtos
        if lista is not None and agora - ts < CACHE_PRODUTOS_TTL:
            return lista
    sql = "SELECT * FROM produtos"
    if ativos_apenas:
        sql += " WHERE ativo = 1"
    sql += " ORDER BY ordem, id"
    rows = [dict(r) for r in query(sql)]
    if ativos_apenas:
        _cache_produtos = (agora, rows)
    return rows


def produto_por_slug(slug: str):
    r = query("SELECT * FROM produtos WHERE slug = ?", (slug,), um=True)
    return dict(r) if r else None


def atualizar_estoque(slug: str, novo_estoque: int) -> None:
    execute("UPDATE produtos SET estoque = ? WHERE slug = ?", (novo_estoque, slug))


def slugify(texto: str) -> str:
    import unicodedata
    nfkd = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in nfkd if not unicodedata.combining(c))
    slug = "".join(c.lower() if c.isalnum() else "-" for c in sem_acento)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-") or "produto"


def criar_produto(p: dict) -> str:
    base = p.get("slug") or slugify(p["nome"])
    # slug precisa ser unico: se ja existe (ex: criar uma copia do card), sufixa -2, -3...
    slug, i = base, 2
    while query("SELECT 1 FROM produtos WHERE slug = ?", (slug,), um=True):
        slug = f"{base}-{i}"
        i += 1
    execute(
        """INSERT INTO produtos (slug,nome,descricao,preco,peso,tag,estoque,ativo,ordem,desconto,multiplo,selo)
           VALUES (?,?,?,?,?,?,?,1,?,?,?,?)""",
        (slug, p["nome"], p.get("descricao", ""), max(0.0, float(p["preco"])),
         p.get("peso", ""), p.get("tag", ""), max(0, int(p.get("estoque", 0))),
         int(p.get("ordem", 99)),
         min(max(0.0, float(p["preco"])), max(0.0, float(p.get("desconto", 0) or 0))),  # desconto nunca passa do preco
         max(1, int(p.get("multiplo", 1) or 1)), p.get("selo", "")),
    )
    return slug


def deletar_produto(slug: str) -> None:
    execute("DELETE FROM produtos WHERE slug = ?", (slug,))


def atualizar_produto(slug: str, campos: dict) -> None:
    sets, vals = [], []
    for k in ("nome", "descricao", "peso", "tag", "selo"):
        if k in campos:
            sets.append(f"{k} = ?"); vals.append(campos[k])
    if "preco" in campos:
        sets.append("preco = ?"); vals.append(max(0.0, float(campos["preco"] or 0)))
    if "desconto" in campos:
        # desconto nunca pode zerar/ultrapassar o preco do produto
        limite = max(0.0, float(campos["preco"])) if "preco" in campos else None
        d = max(0.0, float(campos["desconto"] or 0))
        if limite is not None:
            d = min(d, limite)
        sets.append("desconto = ?"); vals.append(d)
    if "estoque" in campos:
        sets.append("estoque = ?"); vals.append(int(campos["estoque"]))
    if "ativo" in campos:
        sets.append("ativo = ?"); vals.append(1 if campos["ativo"] else 0)
    if "ordem" in campos:
        sets.append("ordem = ?"); vals.append(int(campos["ordem"]))
    if "multiplo" in campos:
        sets.append("multiplo = ?"); vals.append(max(1, int(campos["multiplo"] or 1)))
    if sets:
        vals.append(slug)
        execute(f"UPDATE produtos SET {', '.join(sets)} WHERE slug = ?", tuple(vals))


# ---------- pedidos ----------

def novo_codigo_pedido() -> str:
    return "GIGI-" + uuid.uuid4().hex[:4].upper()


def criar_pedido(dados: dict) -> dict:
    codigo = novo_codigo_pedido()
    execute(
        """INSERT INTO pedidos (codigo,nome,whatsapp,tipo,cidade,endereco,numero,complemento,bairro,observacao,itens,total,frete,data_entrega,horario_entrega,email,criado_em)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (codigo, dados["nome"], dados["whatsapp"], dados["tipo"], dados.get("cidade", ""),
         dados.get("endereco", ""), dados.get("numero", ""), dados.get("complemento", ""),
         dados.get("bairro", ""), dados.get("observacao", ""), dados["itens_json"],
         dados["total"], float(dados.get("frete", 0) or 0),
         dados.get("data_entrega", ""), dados.get("horario_entrega", ""),
         dados.get("email", ""),
         agora_br()),
    )
    return buscar_pedido(codigo)


def buscar_pedido(codigo: str):
    r = query("SELECT * FROM pedidos WHERE codigo = ?", (codigo,), um=True)
    return dict(r) if r else None


def listar_pedidos(limit: int = 200):
    return [dict(r) for r in query(
        "SELECT * FROM pedidos ORDER BY id DESC LIMIT ?", (limit,))]


def listar_pedidos_periodo(ano: str = "", mes: str = "", dia: str = "", limit: int = 5000):
    """Pedidos filtrados por ano/mês/dia (criado_em, YYYY-MM-DD...). Sem filtro, traz todos."""
    sql = "SELECT * FROM pedidos WHERE 1=1"
    params: list = []
    if dia:
        sql += " AND criado_em LIKE ?"
        params.append(f"{dia}%")
    elif ano and mes:
        sql += " AND criado_em LIKE ?"
        params.append(f"{ano}-{mes}%")
    elif ano:
        sql += " AND criado_em LIKE ?"
        params.append(f"{ano}%")
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    return [dict(r) for r in query(sql, tuple(params))]


def anos_com_pedidos():
    """Anos (YYYY) que têm pedidos, com contagem — para as abas do histórico."""
    return [dict(r) for r in query(
        "SELECT substr(criado_em,1,4) AS ano, COUNT(*) AS qtd FROM pedidos "
        "WHERE length(criado_em) >= 4 GROUP BY ano ORDER BY ano DESC")]


def dias_com_pedidos(ano: str = "", mes: str = ""):
    """Dias (YYYY-MM-DD) com pedidos dentro do ano/mês — chips de filtro no histórico."""
    sql = "SELECT substr(criado_em,1,10) AS dia, COUNT(*) AS qtd FROM pedidos WHERE length(criado_em) >= 10"
    params: list = []
    if ano and mes:
        sql += " AND criado_em LIKE ?"
        params.append(f"{ano}-{mes}%")
    elif ano:
        sql += " AND criado_em LIKE ?"
        params.append(f"{ano}%")
    sql += " GROUP BY dia ORDER BY dia DESC"
    return [dict(r) for r in query(sql, tuple(params))]


def mudar_status(codigo: str, status: str) -> None:
    pago_em = agora_br() if status == "pago" else None
    if pago_em:
        execute("UPDATE pedidos SET status=?, pago_em=? WHERE codigo=?", (status, pago_em, codigo))
    else:
        execute("UPDATE pedidos SET status=? WHERE codigo=?", (status, codigo))


# ---------- cidades atendidas (entrega) ----------

def listar_cidades(ativas_apenas: bool = True):
    sql = "SELECT * FROM cidades"
    if ativas_apenas:
        sql += " WHERE ativa = 1"
    sql += " ORDER BY nome"
    return [dict(r) for r in query(sql)]


def adicionar_cidade(nome: str) -> int:
    nome = (nome or "").strip()
    if not nome:
        return 0
    return execute(
        "INSERT INTO cidades (nome, ativa) VALUES (?, 1) "
        "ON CONFLICT(nome) DO UPDATE SET ativa=1",
        (nome,),
    )


def remover_cidade(cid: int) -> None:
    execute("UPDATE cidades SET ativa = 0 WHERE id = ?", (cid,))


def total_com_frete(pedido: dict) -> float:
    return round(float(pedido.get("total", 0)) + float(pedido.get("frete", 0) or 0), 2)


# ---------- bloqueios de data (calendario de entregas) ----------

def listar_bloqueios():
    return [r["data"] for r in query("SELECT data FROM bloqueios ORDER BY data")]


def listar_bloqueios_ativos(hoje: str) -> list:
    """Bloqueios de HOJE em diante (YYYY-MM-DD) — só esses importam pro calendario
    de entrega; os que ja passaram vao para a lista de historico no admin."""
    return [r["data"] for r in query(
        "SELECT data FROM bloqueios WHERE data >= ? ORDER BY data", (hoje,))]


def adicionar_bloqueio(data: str) -> None:
    if data:
        execute("INSERT OR IGNORE INTO bloqueios (data) VALUES (?)", (data,))


def remover_bloqueio(data: str) -> None:
    execute("DELETE FROM bloqueios WHERE data = ?", (data,))


def data_bloqueada(data: str) -> bool:
    return bool(query("SELECT 1 FROM bloqueios WHERE data = ?", (data,), um=True))


def contar_pedidos_data(data: str) -> int:
    """Pedidos (nao cancelados) com ENTREGA marcada para a data YYYY-MM-DD."""
    r = query("SELECT COUNT(*) AS n FROM pedidos "
              "WHERE data_entrega = ? AND status != 'cancelado'", (data,), um=True)
    return int(r["n"]) if r else 0


# ---------- log de avisos WhatsApp ----------

def registrar_aviso(pedido_codigo: str, status: str, canal: str) -> None:
    execute("INSERT INTO whatsapp_log (pedido_codigo,status,canal,enviado_em) VALUES (?,?,?,?)",
            (pedido_codigo, status, canal, agora_br()))


def listar_avisos(limit: int = 100):
    return [dict(r) for r in query(
        "SELECT * FROM whatsapp_log ORDER BY id DESC LIMIT ?", (limit,))]


def ultimo_aviso_status(pedido_codigo: str, status: str):
    """Quando o pedido recebeu o aviso desse status (None se nunca)."""
    r = query("SELECT enviado_em FROM whatsapp_log WHERE pedido_codigo=? AND status=? ORDER BY id DESC LIMIT 1",
              (pedido_codigo, status), um=True)
    return r["enviado_em"] if r else None


# ---------- config ----------

_cache_cfg: dict = {}   # chave -> (valor, timestamp)
CACHE_CFG_TTL = 30      # segundos


def get_config(chave: str, default: str = "") -> str:
    agora = time.time()
    hit = _cache_cfg.get(chave)
    if hit is not None and agora - hit[1] < CACHE_CFG_TTL:
        return hit[0]
    r = query("SELECT valor FROM config WHERE chave = ?", (chave,), um=True)
    v = r["valor"] if r else default
    _cache_cfg[chave] = (v, agora)
    return v


def set_config(chave: str, valor: str) -> None:
    execute("INSERT INTO config (chave,valor) VALUES (?,?) "
            "ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor", (chave, valor))
    _cache_cfg[chave] = (valor, time.time())


# ---------- estado da rotacao de posts ----------

def get_rotacao() -> int:
    r = query("SELECT ultimo_indice FROM post_state WHERE id = 1", um=True)
    return r["ultimo_indice"] if r else -1


def set_rotacao(i: int) -> None:
    execute("INSERT INTO post_state (id, ultimo_indice) VALUES (1, ?) "
            "ON CONFLICT(id) DO UPDATE SET ultimo_indice=excluded.ultimo_indice", (i,))


# ---------- imagens dos posts (servidas por /midia/... direto do banco) ----------
# no Render o disco e efemero e pode haver mais de uma instancia: gravar a
# imagem no banco (Turso) garante que a URL publica existe em qualquer instancia

def salvar_imagem_post(nome: str, dados: bytes) -> None:
    execute("INSERT INTO post_images (nome,dados,criado_em) VALUES (?,?,?) "
            "ON CONFLICT(nome) DO UPDATE SET dados=excluded.dados, criado_em=excluded.criado_em",
            (nome, dados, datetime.utcnow().isoformat()))


def get_imagem_post(nome: str):
    return query("SELECT dados, criado_em FROM post_images WHERE nome = ?", (nome,), um=True)
