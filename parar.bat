@echo off
title GIGI - parar servidor local
REM Encerra o servidor local (uvicorn) da GIGI na porta configurada abaixo
set PORTA=8000

set ACHOU=
for /f "tokens=5" %%p in ('netstat -aon ^| findstr ":%PORTA% " ^| findstr "LISTENING"') do (
  taskkill /F /T /PID %%p >nul 2>&1
  set ACHOU=1
)

if defined ACHOU (
  echo Servidor local da porta %PORTA% foi parado.
) else (
  echo Nenhum servidor rodando na porta %PORTA%.
)
pause
