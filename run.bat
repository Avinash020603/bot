@echo off
rem One-command launcher: sets everything up on first run, then starts the bot.
rem Usage:  run            (watch the screen)
rem         run ws         (or any other command: calibrate, sniff, manual, simulate)
rem         run --n 7      (override n)
rem
rem Note: no variables are set and used inside ( ) blocks here - cmd expands
rem %VARS% in a block before running it, which silently leaves them empty.
setlocal
cd /d "%~dp0"

if not exist ".venv\.installed" goto :setup

rem A venv only works in the folder it was made in; rebuild it if this folder was moved/copied.
set /p INSTALLED_AT=<".venv\.installed"
if /i "%INSTALLED_AT%"=="%CD%" goto :start
echo This folder was moved - rebuilding the environment...
rmdir /s /q ".venv"

:setup
call :find_python
if errorlevel 1 goto :nopython
echo Using Python: %PY%
echo First run: installing. This downloads about 1-2 GB and takes a few minutes...
if exist ".venv" rmdir /s /q ".venv"

%PY% -m venv .venv
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install -e .
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m playwright install chromium
if errorlevel 1 goto :fail

> ".venv\.installed" echo %CD%
echo Setup complete.
echo.

:start
".venv\Scripts\roulette-streak.exe" %*
goto :end

:find_python
rem Prefer the "py" launcher, then "python"; require 3.10+.
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if defined PY exit /b 0
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PY=python"
if defined PY exit /b 0
exit /b 1

:nopython
echo.
echo Python 3.10 or newer was not found.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
echo then run this again.
goto :end

:fail
echo.
echo Setup failed (see the error above). Check your internet connection and run again.

:end
if "%~1"=="" pause
endlocal
