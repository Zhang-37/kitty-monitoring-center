@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 停止 MySQL 容器...
docker compose --env-file .env.docker down
echo 完成。
pause
