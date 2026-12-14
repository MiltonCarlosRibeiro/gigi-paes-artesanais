"""Verifica os horários salvos em /admin/posts e, se agora estiver na janela de
um deles (horário + 15 min, horário de Brasília), CRIA e POSTA na hora no
Instagram — a MESMA lógica do cron do Render (app._executar_posts), incluindo
anti-repetição pelo histórico e limpeza dos posts antigos.

Uso local (Windows): agende no Agendador de Tarefas para rodar a cada 15 min:

    .venv\\Scripts\\python.exe -X utf8 automacao\\postar_agendado.py

(ou use o .bat junto: automacao\\postar_agendado.bat)

Em produção no Render, o .github/workflows/post-instagram.yml já chama o
endpoint HTTP /admin/automacao/postar a cada 15 min — não precisa rodar aqui.

Respeita a pausa (post_instagram_pausado) e marca post_feito_<horario> no banco,
então cada horário posta só 1x por dia.
"""

from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

# console do Windows (cp932/cp1252) nao aguenta emoji/acento: imprime com fallback
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def main() -> None:
    import db
    db.init_db(seed=False)
    if db.get_config("post_instagram_pausado", "0") == "1":
        print("⏸️  Post automático PAUSADO no admin — nada a fazer.")
        return
    # importa o app (só carrega o módulo; não sobe servidor) e reutiliza a lógica
    import app
    resultado = app._executar_posts(forcar=False)
    if resultado.get("postados"):
        for r in resultado["postados"]:
            status = "✅ postado" if r.get("ok") else f"❌ falhou: {r.get('erro', '')[:120]}"
            print(f"[{r.get('horario')}] {r.get('produto') or ''} — {status}")
    else:
        print(f"⏳ {resultado.get('motivo', 'fora da janela dos horários')} "
              f"(agora {resultado.get('agora_brt', '?')} BRT, horários: {resultado.get('horarios')})")


if __name__ == "__main__":
    main()
