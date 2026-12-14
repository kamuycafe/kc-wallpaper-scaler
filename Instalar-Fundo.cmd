@echo off
setlocal
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "KC_PYTHON=.venv\Scripts\python.exe"
if exist "runtime\python.exe" set "KC_PYTHON=runtime\python.exe"
if not exist "%KC_PYTHON%" (
    echo Ambiente local indisponivel. Consulte o README.
    pause
    exit /b 1
)
"%KC_PYTHON%" -X utf8 instalar_fundo.py
set "KC_INSTALL_RESULT=%ERRORLEVEL%"
pause
exit /b %KC_INSTALL_RESULT%
