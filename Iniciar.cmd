@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 2
set "PYTHONPATH="
set "PYTHONHOME="
set "KC_INTERNAL_COMPONENT_CATALOG="
if not exist "runtime\pythonw.exe" goto incomplete
if not exist "runtime\python.exe" goto incomplete
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\QtCore.pyd" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\QtGui.pyd" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\QtWidgets.pyd" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\QtSvg.pyd" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\Qt6Core.dll" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\Qt6Gui.dll" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\Qt6Widgets.dll" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\Qt6Svg.dll" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\pyside6.abi3.dll" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\__init__.py" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\shiboken6\__init__.py" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\shiboken6\Shiboken.pyd" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\shiboken6\shiboken6.abi3.dll" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\plugins\platforms\qwindows.dll" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\plugins\imageformats\qsvg.dll" goto setup
if not exist "runtime\Lib\site-packages\kc-qt\PySide6\plugins\iconengines\qsvgicon.dll" goto setup
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; foreach($n in 'msvcp140','msvcp140_1','msvcp140_2','vcruntime140','vcruntime140_1'){ $f=Join-Path ([Environment]::SystemDirectory) ($n+'.dll'); if(!(Test-Path -LiteralPath $f) -or (Get-Item -LiteralPath $f).VersionInfo.FileVersionRaw -lt [version]'14.44.35211.0'){exit 1} };exit 0"
if not errorlevel 1 goto editor
:setup
if not exist "Preparar dependencias.exe" goto incomplete
start "" /wait "%~dp0Preparar dependencias.exe"
if errorlevel 1 exit /b 1
:editor
start "" "%~dp0runtime\pythonw.exe" -B -E -s -X utf8 -m kc_scale
exit /b %errorlevel%
:incomplete
echo Pacote incompleto. Extraia novamente o ZIP oficial.
pause
exit /b 2
