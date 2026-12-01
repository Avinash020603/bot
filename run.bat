@echo off
rem One-command launcher: sets everything up on first run, then starts the bot.
rem Usage:  run            (watch the screen)
rem         run ws         (or any other command: calibrate, sniff, manual, simulate)
rem         run --n 7      (override n)
setlocal
cd /d "%~dp0"

rem A venv only works in the folder it was made in; rebuild it if this folder was moved/copied.
if exist ".venv\.installed" (
    set /p INSTALLED_AT=<".venv\.installed"
)
if exist ".venv\.installed" if /i not "%INSTALLED_AT%"=="%CD%" (
    echo This folder was moved - rebuilding the environment...
    rmdir /s /q ".venv"
)

if not exist ".venv\.installed" (
    call :find_python || goto :nopython
    echo First run: installing. This downloads about 1-2 GB and takes a few minutes...
    if exist ".venv" rmdir /s /q ".venv"
    %PY% -m venv .venv || goto :fail
    ".venv\Scripts\python.exe" -m pip install --upgrade pip || goto :fail
    ".venv\Scripts\python.exe" -m pip install -e . || goto :fail
    ".venv\Scripts\python.exe" -m playwright install chromium || goto :fail
    > ".venv\.installed" echo %CD%
    echo Setup complete.
    echo.
)

".venv\Scripts\roulette-streak.exe" %*
goto :end

:find_python
rem Prefer the "py" launcher, then "python"; require 3.10+.
for %%P in ("py -3" "python") do (
    %%~P -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && (
        set "PY=%%~P"
        exit /b 0
    )
)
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
if exist ".venv\.installed" del ".venv\.installed"

:end
if "%~1"=="" pause
endlocal
