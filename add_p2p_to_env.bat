@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ============================================================
echo   为现有客户端添加P2P配置
echo ============================================================
echo.

REM 检查是否提供了.env文件路径
if "%~1"=="" (
    echo 用法: add_p2p_to_env.bat [.env文件路径]
    echo.
    echo 示例:
    echo   add_p2p_to_env.bat C:\Users\zhangli\Desktop\text_client\.env
    echo   add_p2p_to_env.bat client\.env
    echo.
    echo 提示: 将此脚本复制到客户端目录，然后运行:
    echo   add_p2p_to_env.bat .env
    echo.
    pause
    exit /b 1
)

set ENV_FILE=%~1

if not exist "%ENV_FILE%" (
    echo ❌ 文件不存在: %ENV_FILE%
    echo.
    echo 请检查路径是否正确
    pause
    exit /b 1
)

echo 目标文件: %ENV_FILE%
echo.

REM 检查是否已有P2P配置
findstr /C:"P2P_ENABLED" "%ENV_FILE%" >nul
if %errorlevel% equ 0 (
    echo ⚠️  文件中已有P2P配置
    echo.
    echo 当前P2P配置:
    findstr /C:"P2P_" "%ENV_FILE%"
    echo.
    set /p OVERWRITE="是否覆盖现有配置? (y/n): "
    if /i not "!OVERWRITE!"=="y" (
        echo 已取消
        pause
        exit /b 0
    )
    
    REM 删除旧的P2P配置行
    echo 删除旧配置...
    findstr /V /C:"P2P_" "%ENV_FILE%" > "%ENV_FILE%.tmp"
    move /y "%ENV_FILE%.tmp" "%ENV_FILE%" >nul
)

echo.
echo 备份原文件...
copy "%ENV_FILE%" "%ENV_FILE%.backup.%date:~0,4%%date:~5,2%%date:~8,2%_%time:~0,2%%time:~3,2%%time:~6,2%" >nul 2>&1
echo ✅ 已备份原文件

echo.
echo 添加P2P配置...

REM 添加P2P配置到文件末尾
(
echo.
echo # P2P配置（内网文件互传，减轻服务器压力）
echo P2P_ENABLED=True
echo P2P_PORT=9000
echo P2P_CHUNK_SIZE=1048576
echo P2P_PRIORITY=True
) >> "%ENV_FILE%"

REM 检查是否已有更新配置
findstr /C:"AUTO_UPDATE_ENABLED" "%ENV_FILE%" >nul
if %errorlevel% neq 0 (
    (
    echo.
    echo # 更新配置
    echo AUTO_UPDATE_ENABLED=True
    echo UPDATE_CHECK_INTERVAL=3600
    echo CONFIG_SYNC_INTERVAL=300
    ) >> "%ENV_FILE%"
)

REM 检查是否已有连接配置
findstr /C:"HEARTBEAT_INTERVAL" "%ENV_FILE%" >nul
if %errorlevel% neq 0 (
    (
    echo.
    echo # 连接配置
    echo HEARTBEAT_INTERVAL=30
    echo RECONNECT_DELAY=5
    ) >> "%ENV_FILE%"
)

echo ✅ P2P配置已添加

echo.
echo ============================================================
echo   配置完成
echo ============================================================
echo.
echo 已添加的配置:
echo   P2P_ENABLED=True          - 启用P2P功能
echo   P2P_PORT=9000             - P2P监听端口
echo   P2P_CHUNK_SIZE=1048576    - 分片大小（1MB）
echo   P2P_PRIORITY=True         - 优先使用P2P
echo.
echo 📋 当前完整配置:
echo ----------------------------------------
type "%ENV_FILE%"
echo ----------------------------------------
echo.
echo 下一步操作:
echo   1. 重启客户端程序
echo   2. 查看日志确认P2P功能启动
echo   3. 应该看到: "P2P功能已启用，监听端口: 9000"
echo.
echo 💡 P2P工作原理:
echo   - 第一台设备从服务器下载
echo   - 后续设备从内网其他设备下载
echo   - 可减少90%%服务器流量
echo.
echo 如需恢复原配置，查看备份文件:
echo   %ENV_FILE%.backup.*
echo.
pause
