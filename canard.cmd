@echo off
rem Lance le simulateur et le programme du robot. Options : voir "canard --help".
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Environnement Python absent : suivre la partie "Lancer le simulateur" de docs\UTILISATION.md.
  exit /b 1
)
.venv\Scripts\python -m sim %*
