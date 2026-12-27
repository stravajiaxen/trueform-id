@echo off
setlocal
cd /d "%~dp0"
py -3.8 -E -s -u "%~dp0optimization_director.py" %*
set "fitExitCode=%errorlevel%"
if not "%fitExitCode%"=="0" echo Optimization exited with code %fitExitCode%.
echo.
pause
exit /b %fitExitCode%
