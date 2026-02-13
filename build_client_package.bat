@echo off
chcp 65001 >nul
echo ============================================================
echo   文件分发系统 - 客户端打包工具
echo ============================================================
echo.

cd /d "%~dp0"

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

echo [信息] 检查打包依赖...
python -m pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [信息] 安装 PyInstaller...
    python -m pip install pyinstaller
)

echo.
echo [信息] 开始打包客户端...
echo.

REM 设置参数
set CLIENT_NAME=%1
set CLIENT_ID=%2
set CLIENT_TOKEN=%3
set SERVER_URL=%4

if "%CLIENT_NAME%"=="" set CLIENT_NAME=DefaultClient
if "%SERVER_URL%"=="" set SERVER_URL=http://localhost:8000

echo 客户端名称: %CLIENT_NAME%
echo 服务器地址: %SERVER_URL%
echo.

REM 调用 Python 打包脚本
python build_package.py "%CLIENT_NAME%" "%CLIENT_ID%" "%CLIENT_TOKEN%" "%SERVER_URL%"

if errorlevel 1 (
    echo.
    echo [错误] 打包失败！
    pause
    exit /b 1
)

echo.
echo [成功] 打包完成！
echo.
pause


