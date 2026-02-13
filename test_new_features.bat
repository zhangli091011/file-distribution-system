@echo off
chcp 65001 >nul
echo ========================================
echo   新功能测试脚本
echo ========================================
echo.

cd /d "%~dp0"

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.9+
    pause
    exit /b 1
)

REM 运行测试
python test_new_features.py

pause
