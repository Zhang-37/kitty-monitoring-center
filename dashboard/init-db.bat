@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0"

echo ========================================
echo   初始化 MySQL 数据
echo ========================================
echo.

if not exist "backend\.env" (
    if exist ".env.docker" (
        copy /y ".env.docker" "backend\.env" >nul
        echo [提示] 已从 .env.docker 生成 backend\.env
    ) else (
        echo [错误] 缺少 backend\.env，请先运行 start-mysql.bat
        pause
        exit /b 1
    )
)

docker compose --env-file .env.docker ps --format "{{.Health}}" 2>nul | findstr /i "healthy" >nul
if errorlevel 1 (
    echo [提示] MySQL 容器未运行，正在启动...
    call "%~dp0start-mysql.bat"
)

cd backend
pip install -r requirements.txt -q
if errorlevel 1 (
    echo [错误] Python 依赖安装失败。
    pause
    exit /b 1
)

python check_db.py >nul 2>&1
if not errorlevel 1 (
    echo [跳过] 数据库已有数据（host_detail >= 20 行）
    echo        如需重新导入，请运行: python setup_mysql.py
    pause
    exit /b 0
)

echo [执行] 正在从 src\data\*.dat 导入全量数据...
python setup_mysql.py
if errorlevel 1 (
    echo [错误] 数据导入失败，请检查 MySQL 连接与 .env 配置。
    pause
    exit /b 1
)

echo.
echo [完成] 数据库初始化成功！
pause
