@echo off
chcp 65001 >nul
echo ============================================================
echo   快速检查客户端配置
echo ============================================================
echo.

echo [1/4] 检查配置文件是否存在...
if not exist "client\.env" (
    echo ❌ client\.env 不存在
    echo    请复制 client\.env.example 为 client\.env
    pause
    exit /b 1
)
echo ✅ 配置文件存在

echo.
echo [2/4] 检查关键配置...
echo.
echo CLIENT_ID:
findstr /C:"CLIENT_ID=" client\.env
echo.
echo CLIENT_TOKEN:
findstr /C:"CLIENT_TOKEN=" client\.env | findstr /V /C:"your-client-token"
if %errorlevel% neq 0 (
    echo ⚠️  CLIENT_TOKEN 可能未配置或使用默认值
)
echo.
echo AUTO_UPDATE_ENABLED:
findstr /C:"AUTO_UPDATE_ENABLED=" client\.env
if %errorlevel% neq 0 (
    echo ⚠️  AUTO_UPDATE_ENABLED 未配置（默认为True）
)

echo.
echo [3/4] 检查服务端地址...
echo.
findstr /C:"SERVER_URL=" client\.env
findstr /C:"WS_URL=" client\.env

echo.
echo [4/4] 检查客户端版本...
if exist "client\agent\VERSION" (
    echo 当前版本:
    type client\agent\VERSION
) else (
    echo ⚠️  VERSION 文件不存在
)

echo.
echo ============================================================
echo   检查完成
echo ============================================================
echo.
echo 如果发现问题，请：
echo 1. 编辑 client\.env 修复配置
echo 2. 确保 AUTO_UPDATE_ENABLED=True
echo 3. 确保 CLIENT_ID 和 CLIENT_TOKEN 不是默认值
echo 4. 重启客户端
echo.
echo 详细诊断请运行: python diagnose_client_no_response.py
echo.
pause
