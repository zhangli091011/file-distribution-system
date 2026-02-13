@echo off
chcp 65001 >nul
echo ============================================================
echo   文件分发系统 - 客户端 GUI
echo ============================================================

cd /d "%~dp0client-gui"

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

REM 安装/更新依赖（可重复执行，确保依赖齐全）
echo [INFO] 检查并安装依赖...
pip install -r requirements.txt

echo.
echo [INFO] 启动客户端 GUI...
echo.
python client_gui.py

pause

