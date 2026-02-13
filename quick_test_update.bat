@echo off
chcp 65001 >nul
echo ============================================================
echo   快速测试更新推送功能
echo ============================================================
echo.

echo [1/5] 检查服务端是否运行...
curl -s http://localhost:8000/health >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 服务端未运行，请先启动: cd server ^&^& python run.py
    pause
    exit /b 1
)
echo ✅ 服务端正常运行

echo.
echo [2/5] 检查updates目录...
if not exist "server\updates" (
    echo ❌ updates目录不存在
    pause
    exit /b 1
)
echo ✅ updates目录存在

echo.
echo [3/5] 检查metadata.json...
if not exist "server\updates\metadata.json" (
    echo ⚠️  metadata.json不存在 - 可能还没有添加更新包
    echo    请在服务端GUI中点击"添加更新包"
) else (
    echo ✅ metadata.json存在
    echo.
    echo 内容:
    type server\updates\metadata.json
)

echo.
echo [4/5] 列出更新包文件...
dir /b server\updates\*.zip 2>nul
if %errorlevel% neq 0 (
    echo ⚠️  没有找到更新包文件
    echo    请在服务端GUI中点击"添加更新包"上传ZIP文件
) else (
    echo ✅ 找到更新包文件
)

echo.
echo [5/5] 运行诊断工具...
echo.
python diagnose_update_issue.py

echo.
echo ============================================================
echo   测试完成
echo ============================================================
pause
