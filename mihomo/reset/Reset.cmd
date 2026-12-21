@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "ORPY=python"
if exist "%USERPROFILE%\.or-reset-venv\Scripts\python.exe" set "ORPY=%USERPROFILE%\.or-reset-venv\Scripts\python.exe"
if not "%~1"=="" goto cli
echo Exit Clash Verge Rev first. Resetting selections of the current profile only.
"%ORPY%" -B verge.py --apply
set "rc=%errorlevel%"
pause
exit /b %rc%
:cli
"%ORPY%" -B verge.py %*
exit /b %errorlevel%
