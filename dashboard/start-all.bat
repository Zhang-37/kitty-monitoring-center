@echo off
chcp 65001 >nul
setlocal

cd /d "%~dp0"

echo ========================================
echo   Kitty服务器监控中心 - 完整一键启动
echo ========================================
echo.

where docker >nul 2>&1
if errorlevel 1 (
    echo [错误] 需要 Docker Desktop，请先安装并启动。
    pause
    exit /b 1
)

where python >nul 2>&1
if errorlevel 1 (
    echo [错误] 需要 Python 3.10+
    pause
    exit /b 1
)

where npm >nul 2>&1
if errorlevel 1 (
    echo [错误] 需要 Node.js 18+
    pause
    exit /b 1
)

echo [步骤 1/4] 启动 Docker MySQL...
docker compose --env-file .env.docker up -d
if errorlevel 1 (
    echo [错误] MySQL 容器启动失败。
    pause
    exit /b 1
)

echo [步骤 2/4] 等待 MySQL 就绪并初始化数据...
set /a RETRY=0
:WAIT_LOOP
set /a RETRY+=1
docker compose --env-file .env.docker ps --format "{{.Health}}" 2>nul | findstr /i "healthy" >nul
if not errorlevel 1 goto MYSQL_OK
if %RETRY% GEQ 60 (
    echo [错误] MySQL 启动超时。
    pause
    exit /b 1
)
timeout /t 2 /nobreak >nul
goto WAIT_LOOP

:MYSQL_OK
if not exist "backend\.env" copy /y ".env.docker" "backend\.env" >nul

cd backend
pip install -r requirements.txt -q
python check_db.py >nul 2>&1
if errorlevel 1 (
    echo        首次运行，正在导入数据...
    python setup_mysql.py
    if errorlevel 1 (
        echo [错误] 数据导入失败。
        cd ..
        pause
        exit /b 1
    )
) else (
    echo        数据库已就绪，跳过导入。
)
cd ..

echo [步骤 3/4] 检查前端依赖...
if not exist "frontend\node_modules" (
    cd frontend
    call npm install
    cd ..
)

echo [步骤 4/4] 启动后端与前端...
call "%~dp0kill-ports.bat"
if not exist "backend\.env" copy /y ".env.docker" "backend\.env" >nul

start "Kitty-API" cmd /k "cd /d %~dp0backend && if not exist .env copy ..\.env.docker .env && uvicorn main:app --reload --port 8000"
timeout /t 2 /nobreak >nul
start "Kitty-UI" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo ========================================
echo   启动完成！
echo ========================================
echo   MySQL:  localhost:3306  (root / kitty123)
echo   API:    http://localhost:8000/docs
echo   大屏:   http://localhost:5173
echo.
echo   浏览器打开大屏后按 F11 全屏，适合 2560x1440 截图
echo ========================================
pause
