@echo off
setlocal EnableExtensions EnableDelayedExpansion
title Jaharia Starter
cd /d "%~dp0"

set "APP_DIR=%~dp0Macro File"
set "VENV_DIR=%~dp0.venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "VENV_PYW=%VENV_DIR%\Scripts\pythonw.exe"
set "LOCAL_PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
set "CHECK_ONLY="
if /i "%~1"=="--check" set "CHECK_ONLY=1"

color 0B
cls
echo.
echo      +--------------------------------------+
echo      ^|                                      ^|
echo      ^|           J A H A R I A              ^|
echo      ^|           Macro Starter              ^|
echo      ^|                                      ^|
echo      +--------------------------------------+
echo.

if not defined CHECK_ONLY timeout /t 1 /nobreak >nul

rem ---------------------------------------------------- [1/4] Python 3.12
echo  [1/4] Checking Python 3.12...
set "BOOT_PY="
where py >nul 2>nul
if not errorlevel 1 (
    py -3.12 -c "import sys" >nul 2>nul
    if not errorlevel 1 set "BOOT_PY=py -3.12"
)
if not defined BOOT_PY (
    where python >nul 2>nul
    if not errorlevel 1 (
        python -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>nul
        if not errorlevel 1 set "BOOT_PY=python"
    )
)
if not defined BOOT_PY if exist "%LOCAL_PY%" set "BOOT_PY=%LOCAL_PY%"

if not defined BOOT_PY (
    echo        [..] Python 3.12 not found, installing...
    where winget >nul 2>nul
    if errorlevel 1 (
        echo        [X] Python 3.12 is required.
        echo            Install it from https://www.python.org/downloads/
        goto :fail
    )
    winget install -e --id Python.Python.3.12 --version 3.12.10 --accept-package-agreements --accept-source-agreements
    if not defined BOOT_PY (
        py -3.12 -c "import sys" >nul 2>nul
        if not errorlevel 1 set "BOOT_PY=py -3.12"
    )
    if not defined BOOT_PY if exist "%LOCAL_PY%" set "BOOT_PY=%LOCAL_PY%"
)

if not defined BOOT_PY (
    echo        [X] Python 3.12 could not be installed.
    echo            Install it from https://www.python.org/downloads/
    goto :fail
)
for /f "tokens=*" %%v in ('%BOOT_PY% --version 2^>^&1') do set "PYVER=%%v"
echo        [OK] !PYVER!
if not defined CHECK_ONLY timeout /t 1 /nobreak >nul

rem ---------------------------------------------------- [2/4] Virtual env + deps
echo  [2/4] Checking environment...
if exist "%VENV_PY%" (
    "%VENV_PY%" -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>nul
    if errorlevel 1 (
        echo        [..] Existing .venv uses the wrong Python, recreating...
        rmdir /s /q "%VENV_DIR%"
    )
)
if not exist "%VENV_PY%" (
    echo        [..] Creating virtual environment...
    %BOOT_PY% -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo        [X] Could not create .venv
        goto :fail
    )
)

if not exist "requirements.txt" (
    echo        [X] requirements.txt not found.
    goto :fail
)

"%VENV_PY%" -c "import importlib.metadata as m, flet, keyboard; raise SystemExit(0 if m.version('flet') == '0.28.3' and m.version('keyboard') == '0.13.5' else 1)" >nul 2>nul
if errorlevel 1 (
    echo        [..] Installing dependencies...
    "%VENV_PY%" -m pip install --upgrade pip --quiet --disable-pip-version-check
    "%VENV_PY%" -m pip install -r "requirements.txt" --quiet --disable-pip-version-check
    "%VENV_PY%" -c "import importlib.metadata as m, flet, keyboard; raise SystemExit(0 if m.version('flet') == '0.28.3' and m.version('keyboard') == '0.13.5' else 1)" >nul 2>nul
    if errorlevel 1 (
        echo        [X] Dependency installation failed.
        echo            Check your internet connection and try again.
        goto :fail
    )
)
echo        [OK] Python 3.12 + flet 0.28.3 + keyboard 0.13.5
if not defined CHECK_ONLY timeout /t 1 /nobreak >nul

rem ---------------------------------------------------- [3/4] Files
echo  [3/4] Checking files...
if not exist "launcher.py" (
    echo        [X] launcher.py not found.
    goto :fail
)
echo        [OK] launcher.py
if not exist "%APP_DIR%\macro_gui.py" (
    echo        [X] "Macro File\macro_gui.py" not found.
    goto :fail
)
echo        [OK] macro_gui.py
if not defined CHECK_ONLY timeout /t 1 /nobreak >nul

if defined CHECK_ONLY (
    echo.
    echo      Check completed. Jaharia was not started.
    exit /b 0
)

rem ---------------------------------------------------- [4/4] Launch
echo  [4/4] Preparing...
echo.
echo      All set!
echo.
echo      Starting...
if not defined CHECK_ONLY timeout /t 1 /nobreak >nul

rem Always use the venv's pythonw so the app runs with the checked interpreter.
start "" /D "%APP_DIR%" "%VENV_PYW%" "%~dp0launcher.py"
if not defined CHECK_ONLY timeout /t 2 /nobreak >nul
exit /b 0

:fail
color 0C
echo.
echo      Startup failed.
echo.
if not defined CHECK_ONLY pause >nul
exit /b 1
