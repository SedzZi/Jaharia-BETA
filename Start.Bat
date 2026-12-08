@echo off
setlocal EnableDelayedExpansion
title Jaharia Starter
cd /d "%~dp0"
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

rem ---------------------------------------------------- [1/4] Python
echo  [1/4] Checking Python...
set "PY="
python --version >nul 2>&1 && set "PY=python"
if not defined PY (
    py --version >nul 2>&1 && set "PY=py"
)
if not defined PY (
    echo        [X] Python not found.
    echo        Install Python from python.org and check "Add to PATH" during setup.
    goto :fail
)
for /f "tokens=*" %%v in ('%PY% --version 2^>^&1') do set "PYVER=%%v"
echo        [OK] !PYVER!
if not defined CHECK_ONLY timeout /t 1 /nobreak >nul

rem ---------------------------------------------------- [2/4] Packages
echo  [2/4] Checking required packages...
for %%P in (flet keyboard) do (
    %PY% -c "import %%P" >nul 2>&1
    if errorlevel 1 (
        echo        [..] %%P missing, installing...
        %PY% -m pip install %%P --quiet --disable-pip-version-check
        %PY% -c "import %%P" >nul 2>&1
        if errorlevel 1 (
            echo        [X] Failed to install %%P. Check your internet connection.
            goto :fail
        )
        echo        [OK] %%P installed
    ) else (
        echo        [OK] %%P ready
    )
)
if not defined CHECK_ONLY timeout /t 1 /nobreak >nul

rem ---------------------------------------------------- [3/4] Files
echo  [3/4] Checking files...
if not exist "launcher.py" (
    echo        [X] launcher.py not found.
    goto :fail
)
echo        [OK] launcher.py
set "FOUND="
if exist "macro_gui.py" set "FOUND=1"
if not defined FOUND (
    for /d %%D in (*) do (
        if exist "%%D\macro_gui.py" set "FOUND=1"
    )
)
if not defined FOUND (
    echo        [X] macro_gui.py not found.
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

rem Use pythonw (if available) so no console window stays open
where pythonw >nul 2>&1
if %errorlevel%==0 (
    start "" pythonw launcher.py
) else (
    start "" %PY% launcher.py
)
if not defined CHECK_ONLY timeout /t 2 /nobreak >nul
exit /b 0

:fail
color 0C
echo.
echo      Startup failed.
echo.
echo      Press any key to close...
pause >nul
exit /b 1