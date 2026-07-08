@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================
echo   Kitty Monitor - Public Tunnel
echo ========================================
echo.

where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found. Run start-all.bat needs Node.js.
    pause
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-tunnel.ps1"
set EXIT_CODE=%ERRORLEVEL%

if %EXIT_CODE% NEQ 0 (
    echo.
    echo [ERROR] Tunnel failed. See messages above or tunnel.log
)
echo.
pause
exit /b %EXIT_CODE%
