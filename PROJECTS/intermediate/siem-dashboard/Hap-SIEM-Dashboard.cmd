@echo off
setlocal
cd /d "%~dp0"
echo Starting the SIEM dashboard and its local data services...
docker compose up --pull always -d --wait
if errorlevel 1 (
  echo Startup failed. Check Docker Desktop and review the container health/logs.
  pause
  exit /b 1
)
start "SIEM Dashboard" "http://localhost:8431"
echo Dashboard is ready at http://localhost:8431
endlocal
