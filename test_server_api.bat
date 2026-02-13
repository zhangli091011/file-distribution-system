@echo off
chcp 65001 >nul
echo ========================================
echo 服务器端 API 测试
echo ========================================
echo.

python test_server_api.py

echo.
pause
