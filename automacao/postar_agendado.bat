@echo off
rem Verifica os horarios agendados em /admin/posts (a cada 15 min no Agendador
rem de Tarefas do Windows): se estiver na janela de um horario salvo, CRIA e
rem POSTA no Instagram na hora (mesma logica do cron do Render).
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0.."
.venv\Scripts\python.exe -X utf8 automacao\postar_agendado.py
