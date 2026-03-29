@echo off
setlocal enabledelayedexpansion

:: 1. Detect Laptop IP
set "PC_IP="
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr "IPv4" ^| findstr /v "127.0.0.1"') do (
    set "temp_ip=%%a"
    set "PC_IP=!temp_ip:~1!"
    goto :found_ip
)

:found_ip
if "%PC_IP%"=="" (
    echo [ERROR] Could not find your laptop's IP address. Make sure you are on Wi-Fi.
    pause
    exit /b
)

echo.
echo [SAFE HORIZON] Laptop IP Detected: %PC_IP%
echo [SAFE HORIZON] Starting Backend Bridge...
adb reverse tcp:8000 tcp:8000

echo.
echo [SAFE HORIZON] Launching App...
flutter run --dart-define=API_BASE=http://%PC_IP%:8000
