@echo off
chcp 65001 >nul
echo ========================================
echo   文件分发系统 - 批量打包工具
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

REM 检查虚拟环境
if not exist ".venv\Scripts\activate.bat" (
    echo [提示] 虚拟环境不存在，正在创建...
    python -m venv .venv
    if errorlevel 1 (
        echo [错误] 创建虚拟环境失败
        pause
        exit /b 1
    )
)

REM 激活虚拟环境
call .venv\Scripts\activate.bat

REM 检查依赖
echo [检查] 正在检查依赖...
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo [安装] 正在安装打包依赖...
    pip install pyinstaller
)

python -c "import sqlalchemy" >nul 2>&1
if errorlevel 1 (
    echo [安装] 正在安装服务端依赖...
    pip install -r server\requirements.txt
)

python -c "import PyQt5" >nul 2>&1
if errorlevel 1 (
    echo [安装] 正在安装GUI依赖...
    pip install -r server-gui\requirements.txt
)

REM 运行批量打包工具
python batch_package_builder.py

pause
