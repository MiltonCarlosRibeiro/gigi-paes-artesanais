@echo off
title GIGI - servidor local (http://127.0.0.1:8000)
cd /d "%~dp0"

if not exist ".venv\Scripts\uvicorn.exe" (
  echo [ERRO] Ambiente .venv nao encontrado.
  echo Rode antes, na pasta gigi_app:
  echo   python -m venv .venv
  echo   .venv\Scripts\pip install -r requirements.txt
  pause
  exit /b 1
)

REM --- Porta usada pelo servidor local ---
set PORTA=8000

REM --- Validação isolada: usa SQLite local (data\gigi.db) e NAO toca no banco de producao (Turso).
REM     Pedidos feitos aqui sao de teste, gravados so no seu computador.
set TURSO_DATABASE_URL=
set TURSO_AUTH_TOKEN=

REM --- Se ja existe servidor nessa porta, avisa e sai (rode parar.bat primeiro) ---
netstat -aon | findstr ":%PORTA% " | findstr "LISTENING" >nul 2>&1
if not errorlevel 1 (
  echo [AVISO] Ja existe um servidor rodando na porta %PORTA%.
  echo         Rode parar.bat primeiro e depois inicie de novo.
  pause
  exit /b 1
)

echo ==================================================
echo   GIGI Paes Artesanais - servidor local de teste
echo   Site : http://127.0.0.1:%PORTA%
echo   Admin: http://127.0.0.1:%PORTA%/admin
echo   Para parar: feche esta janela (ou Ctrl+C) / parar.bat
echo   Banco: SQLite local (nao mexe na producao)
echo ==================================================

REM Abre o navegador automaticamente depois do servidor subir
start "" cmd /c "timeout /t 4 >nul & start http://127.0.0.1:%PORTA%"

REM --reload: alteracoes no codigo aparecem sem reiniciar (reploy automatico)
.venv\Scripts\uvicorn.exe app:app --host 127.0.0.1 --port %PORTA% --reload

pause
