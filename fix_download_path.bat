@echo off
chcp 65001 >nul
echo ============================================================
echo   修复下载路径配置
echo ============================================================
echo.
echo 此脚本将修复客户端的下载路径配置
echo.

set ENV_FILE=.env

if not exist "%ENV_FILE%" (
    echo ❌ 未找到 .env 文件
    echo    请确保在客户端程序目录下运行此脚本
    pause
    exit /b 1
)

echo 当前配置:
echo.
findstr /C:"DOWNLOAD_DIR=" "%ENV_FILE%"
echo.

echo 检测到的问题路径模式:
findstr /C:"~/Desktop" "%ENV_FILE%" >nul
if %errorlevel% equ 0 (
    echo ❌ 发现 ~/Desktop 路径（打包后无法正确展开）
    set HAS_ISSUE=1
)

findstr /C:"~\Desktop" "%ENV_FILE%" >nul
if %errorlevel% equ 0 (
    echo ❌ 发现 ~\Desktop 路径（打包后无法正确展开）
    set HAS_ISSUE=1
)

if not defined HAS_ISSUE (
    echo ✅ 未发现明显的路径问题
    echo.
    echo 如果下载路径仍然不正确，请手动编辑 .env 文件
    echo 将 DOWNLOAD_DIR 改为:
    echo   DOWNLOAD_DIR=./downloads
    echo 或指定绝对路径:
    echo   DOWNLOAD_DIR=C:\你的目录
    pause
    exit /b 0
)

echo.
echo 是否修复为相对路径（推荐）？
echo   修复后下载目录将是: 程序目录\downloads
echo.
set /p CHOICE="输入 y 修复，其他跳过: "

if /i not "%CHOICE%"=="y" (
    echo.
    echo 已取消修复
    echo.
    echo 你可以手动编辑 .env 文件，将 DOWNLOAD_DIR 改为:
    echo   DOWNLOAD_DIR=./downloads
    pause
    exit /b 0
)

echo.
echo 备份原配置文件...
copy "%ENV_FILE%" "%ENV_FILE%.backup" >nul
echo ✅ 已备份到 .env.backup

echo.
echo 修复配置文件...

REM 创建临时文件
set TEMP_FILE=%ENV_FILE%.tmp

REM 逐行处理，替换 DOWNLOAD_DIR
(for /f "delims=" %%i in (%ENV_FILE%) do (
    set "line=%%i"
    setlocal enabledelayedexpansion
    echo !line! | findstr /C:"DOWNLOAD_DIR=" >nul
    if !errorlevel! equ 0 (
        echo DOWNLOAD_DIR=./downloads
    ) else (
        echo !line!
    )
    endlocal
)) > "%TEMP_FILE%"

REM 替换原文件
move /y "%TEMP_FILE%" "%ENV_FILE%" >nul

echo ✅ 配置已修复
echo.
echo 新配置:
findstr /C:"DOWNLOAD_DIR=" "%ENV_FILE%"
echo.
echo ============================================================
echo   修复完成
echo ============================================================
echo.
echo 下载目录已改为: 程序目录\downloads
echo.
echo 请重启客户端程序使配置生效
echo.
echo 如果需要恢复原配置，可以使用备份文件:
echo   copy .env.backup .env
echo.
pause
