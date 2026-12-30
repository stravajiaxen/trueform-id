@echo off
cd /d "%~dp0"
python studio\server.py --open
if errorlevel 1 pause
