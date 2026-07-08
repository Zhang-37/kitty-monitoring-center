@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0"

echo ========================================
echo   Docker MySQL 一键启动
echo ========================================
echo.

where docker >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Docker，请先安装 Docker Desktop 并启动。
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo [错误] Docker 未运行，请先启动 Docker Desktop。
    pause
    exit /b 1
)

if not exist ".env.docker" (
    echo [错误] 缺少 .env.docker 配置文件。
    pause
    exit /b 1
)

echo [1/3] 启动 MySQL 容器...
docker compose --env-file .env.docker up -d
if errorlevel 1 (
    echo [错误] docker compose 启动失败。
    pause
    exit /b 1
)

echo [2/3] 等待 MySQL 就绪...
set /a RETRY=0
:WAIT_LOOP
set /a RETRY+=1
docker compose --env-file .env.docker ps --format "{{.Health}}" 2>nul | findstr /i "healthy" >nul
if not errorlevel 1 goto MYSQL_READY
if %RETRY% GEQ 60 (
    echo [错误] MySQL 启动超时，请执行: docker compose logs mysql
    pause
    exit /b 1
)
echo   等待中... (%RETRY%/60)
timeout /t 2 /nobreak >nul
goto WAIT_LOOP

:MYSQL_READY
echo [3/3] MySQL 已就绪！

if not exist "backend\.env" (
    echo.
    echo [提示] 正在生成 backend\.env ...
    copy /y ".env.docker" "backend\.env" >nul
)

echo.
echo ----------------------------------------
echo   连接信息
echo ----------------------------------------
echo   主机:     localhost
echo   端口:     3306
echo   用户:     root
echo   密码:     kitty123
echo   数据库:   kitty_monitoring
echo   容器名:   kitty-mysql
echo ----------------------------------------
echo.
echo 下一步: 运行 init-db.bat 导入数据
echo        或运行 start-all.bat 一键完成全部启动
echo.
pause
