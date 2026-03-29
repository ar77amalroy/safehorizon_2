@echo off
set "ROOT_DIR=%~dp0"

echo Starting Safe Horizon Backend...
start cmd /k "cd /d "%ROOT_DIR%backend" && uvicorn main:app --reload --host 0.0.0.0 --port 8000"

echo Starting Admin Dashboard...
start cmd /k "cd /d "%ROOT_DIR%admin_dashboard" && npm run dev"

echo Both services are starting up!
echo Admin Dashboard will be available at http://localhost:5173
echo Backend API will be available at http://localhost:8000
