@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Tieta Deck
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo.
  echo  Falta o Python. Vou abrir o site: instale e MARQUE "Add python.exe to PATH".
  echo  Depois e so abrir este arquivo de novo.
  start "" https://www.python.org/downloads/
  pause
  exit /b
)
if not exist ".venv\Scripts\pythonw.exe" (
  echo  Primeira vez: preparando o Tieta Deck ^(1-2 minutos^)...
  %PY% -m venv .venv || (echo Nao consegui criar o ambiente do Python. & pause & exit /b)
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt || (echo Nao consegui instalar. Confira a internet. & pause & exit /b)
)
start "" ".venv\Scripts\pythonw.exe" servidor.py
timeout /t 2 /nobreak >nul
start "" http://localhost:8765/
