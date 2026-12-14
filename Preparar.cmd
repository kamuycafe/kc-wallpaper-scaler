@echo off
setlocal
cd /d "%~dp0"
"runtime\python.exe" -IB preparar_qt.py
set "result=%errorlevel%"
if "%result%"=="0" echo Qt pronto / Qt ready. Abra / Open KC Wallpaper Scaler.exe
if not "%result%"=="0" echo Verifique / Check README.md - Microsoft Visual C++ v14 x64
if not "%result%"=="0" pause
exit /b %result%
