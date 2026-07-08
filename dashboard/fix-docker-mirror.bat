@echo off
chcp 65001 >nul
setlocal

echo ========================================
echo   修复 Docker 镜像加速器配置
echo ========================================
echo.
echo 问题原因: hub-mirror.c.163.com 已下线，DNS 无法解析
echo.

set "DOCKER_CFG=%USERPROFILE%\.docker\daemon.json"
set "BACKUP=%USERPROFILE%\.docker\daemon.json.bak"

if not exist "%USERPROFILE%\.docker" mkdir "%USERPROFILE%\.docker"

if exist "%DOCKER_CFG%" (
    echo [1/3] 备份原配置到 daemon.json.bak ...
    copy /y "%DOCKER_CFG%" "%BACKUP%" >nul
) else (
    echo [1/3] 未找到原配置，将创建新文件 ...
)

echo [2/3] 写入可用镜像源 ...
(
echo {
echo   "registry-mirrors": [
echo     "https://docker.m.daocloud.io",
echo     "https://docker.1ms.run"
echo   ]
echo }
) > "%DOCKER_CFG%"

echo [3/3] 完成！
echo.
echo ----------------------------------------
echo   接下来请手动操作:
echo ----------------------------------------
echo   1. 完全退出 Docker Desktop（托盘图标 - 退出）
echo   2. 重新打开 Docker Desktop，等待启动完成
echo   3. 再运行 start-all.bat
echo ----------------------------------------
echo.
echo 若仍失败，可尝试手动拉取镜像:
echo   docker pull docker.m.daocloud.io/library/mysql:8.0
echo.
pause
