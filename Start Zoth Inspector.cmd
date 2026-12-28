@echo off
cd /d "%~dp0"
echo Starting Zoth Inspector...
python inspector\launch.py
if errorlevel 1 (
    echo.
    echo Zoth Inspector could not start. Check the message above.
    pause
)
