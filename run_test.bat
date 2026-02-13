@echo off
chcp 65001 >nul
echo ============================================================
echo   分布式文件下发系统 - 测试脚本
echo ============================================================

cd /d "%~dp0"

REM 检查 requests 是否已安装
pip show requests >nul 2>&1
if errorlevel 1 (
    echo [INFO] 安装 requests 库...
    pip install requests
)

echo.
echo [INFO] 运行测试脚本...
echo.
python scripts/test_demo.py

pause

