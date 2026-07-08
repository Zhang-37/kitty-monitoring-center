@echo off
chcp 65001 >nul
echo ========================================
echo   Kitty服务器监控中心 - 启动脚本
echo ========================================
echo.

cd /d "%~dp0backend"
if not exist ".env" (
    echo [提示] 未找到 .env，将使用默认 MySQL 配置
    echo        请复制 .env.example 为 .env 并填写密码
    echo.
)

echo [1/2] 启动 FastAPI 后端 (端口 8000)...
call "%~dp0kill-ports.bat"
start "Kitty-API" cmd /k "cd /d %~dp0backend && if not exist .env copy ..\.env.docker .env && uvicorn main:app --reload --port 8000"

timeout /t 2 /nobreak >nul

echo [2/2] 启动 Vue 前端 (端口 5173)...
start "Kitty-UI" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo 后端: http://localhost:8000/docs
echo 大屏: http://localhost:5173
echo.
echo 首次使用推荐运行 start-all.bat（含 Docker MySQL + 导数据）
echo 若 MySQL 已就绪，本脚本仅启动前后端：
echo.
pause
