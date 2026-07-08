@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo === 安装依赖 ===
pip install -r requirements.txt -q

echo.
echo === SQLite 建表与查询 ===
python setup_db.py

echo.
echo === Python 分析 ===
python analyze.py

echo.
echo === 全部完成 ===
echo 结果目录:
echo   ..\01_er_relations\
echo   ..\02_timestamp_parse\
echo   ..\03_hourly_aggregate\
pause
