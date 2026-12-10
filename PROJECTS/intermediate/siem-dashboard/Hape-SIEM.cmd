@echo off
setlocal
cd /d "%~dp0"
python "%~dp0..\..\..\..\05 - Development Tools\scripts\open-program.py" siem %*
set "rc=%errorlevel%"
if not "%rc%"=="0" if /i not "%~1"=="--check" pause
exit /b %rc%
