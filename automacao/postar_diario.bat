@echo off
rem Post diario no Instagram - GIGI paes artesanais
rem Agende no Agendador de Tarefas do Windows (ex: todo dia as 7h)
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0.."
.venv\Scripts\python.exe -X utf8 automacao\gerar_post.py
.venv\Scripts\python.exe -X utf8 automacao\publicar_instagram.py
