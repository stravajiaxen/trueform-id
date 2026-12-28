@echo off
cd /d "%~dp0"
echo Starting Zoth Inspector...
python inspector\server.py --open
if errorlevel 1 (
    echo.
    echo Zoth Inspector could not start. Check the message above.
    echo If it is already running, open http://127.0.0.1:8765/
    pause
)
