@echo off
rem One-command launcher: sets everything up on first run, then starts the bot.
rem Usage:  run            (watch the screen)
rem         run ws         (or any other command: calibrate, sniff, manual, simulate)
rem         run --n 7      (override n)
setlocal
cd /d "%~dp0"

if not exist ".venv\.installed" (
    echo First run: installing. This downloads about 1-2 GB and takes a few minutes...
    if not exist ".venv\Scripts\python.exe" (
        python -m venv .venv || goto :fail
    )
    ".venv\Scripts\python.exe" -m pip install --upgrade pip || goto :fail
    ".venv\Scripts\python.exe" -m pip install -e . || goto :fail
    ".venv\Scripts\python.exe" -m playwright install chromium || goto :fail
    echo ok> ".venv\.installed"
    echo Setup complete.
    echo.
)

".venv\Scripts\roulette-streak.exe" %*
goto :end

:fail
echo.
echo Setup failed. Make sure Python 3.10+ is installed and on PATH, then run again.

:end
if "%~1"=="" pause
endlocal
