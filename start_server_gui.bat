@echo off
chcp 65001 >nul
echo ============================================================
echo   文件分发系统 - 服务端 GUI 管理平台
echo ============================================================

cd /d "%~dp0server-gui"

REM 检查虚拟环境是否存在
if not exist "venv\Scripts\activate.bat" (
    echo [INFO] 创建虚拟环境...
    REM 优先使用 Python 3.10/3.11（PyQt5 对 3.13 可能没有可用轮子）
    py -3.10 -m venv venv >nul 2>&1
    if errorlevel 1 (
        py -3.11 -m venv venv >nul 2>&1
    )
    if errorlevel 1 (
        python -m venv venv
    )
)

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 检查依赖是否已安装
pip show PyQt5 >nul 2>&1
if errorlevel 1 (
    echo [INFO] 安装依赖...
    pip install -r requirements.txt
)

echo.
echo [INFO] 启动 GUI 管理平台...
echo.
python main.py

pause

