@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "APP_DIR=%~dp0Macro File"
set "VENV_DIR=%~dp0.venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "VENV_PYW=%VENV_DIR%\Scripts\pythonw.exe"
set "LOCAL_PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"

if not exist "%APP_DIR%\macro_gui.py" (
    echo [HATA] "Macro File\macro_gui.py" bulunamadi.
    pause
    exit /b 1
)

if not exist "%VENV_PY%" goto :create_venv
goto :check_deps

:create_venv
echo [1/3] Python 3.12 kontrol ediliyor...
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
    echo Python 3.12 bulunamadi. Kuruluyor...
    where winget >nul 2>nul
    if errorlevel 1 (
        echo [HATA] winget bulunamadi. Python 3.12.10'u elle kurun:
        echo https://www.python.org/downloads/release/python-31210/
        pause
        exit /b 1
    )
    winget install -e --id Python.Python.3.12 --version 3.12.10 --accept-package-agreements --accept-source-agreements
    if exist "%LOCAL_PY%" set "BOOT_PY=%LOCAL_PY%"
)

if not defined BOOT_PY (
    echo [HATA] Python 3.12 kurulamadi.
    pause
    exit /b 1
)

echo [2/3] Sanal ortam olusturuluyor...
%BOOT_PY% -m venv "%VENV_DIR%"
if errorlevel 1 (
    echo [HATA] Sanal ortam olusturulamadi.
    pause
    exit /b 1
)

:check_deps
echo [3/3] Bagimliliklar kontrol ediliyor...
"%VENV_PY%" -c "import importlib.metadata as m, flet, keyboard; raise SystemExit(0 if m.version('flet') == '0.28.3' else 1)" >nul 2>nul
if errorlevel 1 (
    echo Flet ve keyboard kuruluyor...
    "%VENV_PY%" -m pip install --upgrade pip
    "%VENV_PY%" -m pip install "flet==0.28.3" keyboard
    if errorlevel 1 (
        echo [HATA] Bagimliliklar kurulamadi.
        pause
        exit /b 1
    )
)

if /i "%~1"=="--check" (
    echo Kontrol tamam. Jaharia baslatilmadi.
    exit /b 0
)

echo Jaharia baslatiliyor...
start "" /D "%APP_DIR%" "%VENV_PYW%" "%APP_DIR%\macro_gui.py"
exit /b 0
