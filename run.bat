@echo off
rem Playhead launcher: finds Python, installs missing libraries once, starts the app
rem without a console window. Double-click this file.
setlocal EnableExtensions
cd /d "%~dp0"

set "PY="
set "PYW="

rem 1) a virtual environment created by tools\install_deps.py --venv
if exist ".venv\Scripts\python.exe" (
    set "PY=.venv\Scripts\python.exe"
    set "PYW=.venv\Scripts\pythonw.exe"
)
if defined PLAYHEAD_VENV if exist "%PLAYHEAD_VENV%\Scripts\python.exe" (
    set "PY=%PLAYHEAD_VENV%\Scripts\python.exe"
    set "PYW=%PLAYHEAD_VENV%\Scripts\pythonw.exe"
)

rem 2) the system interpreter
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"

if not defined PY goto :no_python
if not defined PYW where pyw >nul 2>nul && set "PYW=pyw -3"
if not defined PYW where pythonw >nul 2>nul && set "PYW=pythonw"
if not defined PYW set "PYW=%PY%"

echo [Playhead] Checking dependencies...
%PY% -c "import PyQt6" >nul 2>nul
if errorlevel 1 (
    echo [Playhead] Missing libraries - installing them now, this runs only once...
    %PY% "tools\install_deps.py"
    if errorlevel 1 goto :fail
)

echo [Playhead] Starting...
start "" %PYW% "playhead.py"
exit /b 0

:no_python
echo.
echo [Playhead] Python 3.10 or newer was not found.
echo Install it from https://www.python.org/downloads/ and tick
echo "Add python.exe to PATH" in the installer, then run this file again.
echo.
pause
exit /b 1

:fail
echo.
echo [Playhead] Dependency installation failed. Read the messages above, then run:
echo       tools\install_deps.py
echo again. It is safe to repeat.
echo.
pause
exit /b 1
