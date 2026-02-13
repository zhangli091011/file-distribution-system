@echo off
chcp 65001 >nul
echo ============================================================
echo   分布式文件下发系统 - 客户端启动脚本
echo ============================================================

cd /d "%~dp0client"

REM 检查虚拟环境是否存在
if not exist "venv\Scripts\activate.bat" (
    echo [INFO] 创建虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 检查依赖是否已安装
pip show websockets >nul 2>&1
if errorlevel 1 (
    echo [INFO] 安装依赖...
    pip install -r requirements.txt
)

REM 检查配置文件
if not exist ".env" (
    echo [WARN] 未找到 .env 配置文件！
    echo.
    echo 请先完成以下步骤：
    echo 1. 复制 env.example.txt 为 .env
    echo 2. 从服务端获取 CLIENT_ID 和 CLIENT_TOKEN
    echo 3. 编辑 .env 文件填入正确的值
    echo.
    copy env.example.txt .env
    notepad .env
    pause
    exit /b
)

echo.
echo [INFO] 启动客户端...
echo.
python run.py

pause

