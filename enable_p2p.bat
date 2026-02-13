@echo off
chcp 65001 >nul
echo ============================================================
echo   启用P2P文件传输功能
echo ============================================================
echo.
echo P2P功能可以让内网设备互相传输文件，减轻服务器压力
echo.

set ENV_FILE=client\.env

if not exist "%ENV_FILE%" (
    echo ❌ 未找到客户端配置文件: %ENV_FILE%
    echo    请确保在项目根目录运行此脚本
    pause
    exit /b 1
)

echo [1/4] 检查当前P2P配置...
echo.

findstr /C:"P2P_ENABLED" "%ENV_FILE%" >nul
if %errorlevel% neq 0 (
    echo ⚠️  未找到P2P配置，将添加默认配置
    set NEED_ADD=1
) else (
    echo 当前P2P配置:
    findstr /C:"P2P_" "%ENV_FILE%"
    echo.
)

echo [2/4] 配置P2P功能...
echo.

REM 备份原配置
copy "%ENV_FILE%" "%ENV_FILE%.backup_p2p" >nul
echo ✅ 已备份配置到 .env.backup_p2p

REM 创建临时文件
set TEMP_FILE=%ENV_FILE%.tmp

REM 处理配置文件
(
    set P2P_ENABLED_FOUND=0
    set P2P_PRIORITY_FOUND=0
    set P2P_PORT_FOUND=0
    
    for /f "delims=" %%i in (%ENV_FILE%) do (
        set "line=%%i"
        setlocal enabledelayedexpansion
        
        REM 检查并更新P2P配置
        echo !line! | findstr /C:"P2P_ENABLED=" >nul
        if !errorlevel! equ 0 (
            echo P2P_ENABLED=True
            set P2P_ENABLED_FOUND=1
        ) else (
            echo !line! | findstr /C:"P2P_PRIORITY=" >nul
            if !errorlevel! equ 0 (
                echo P2P_PRIORITY=True
                set P2P_PRIORITY_FOUND=1
            ) else (
                echo !line! | findstr /C:"P2P_PORT=" >nul
                if !errorlevel! equ 0 (
                    echo P2P_PORT=9000
                    set P2P_PORT_FOUND=1
                ) else (
                    echo !line!
                )
            )
        )
        endlocal
    )
    
    REM 如果没有找到配置，添加到文件末尾
    if not defined P2P_ENABLED_FOUND (
        echo.
        echo # P2P配置
        echo P2P_ENABLED=True
        echo P2P_PORT=9000
        echo P2P_CHUNK_SIZE=1048576
        echo P2P_PRIORITY=True
    )
) > "%TEMP_FILE%"

REM 替换原文件
move /y "%TEMP_FILE%" "%ENV_FILE%" >nul

echo ✅ P2P配置已更新

echo.
echo [3/4] 配置防火墙...
echo.

echo 正在添加防火墙规则（需要管理员权限）...
netsh advfirewall firewall delete rule name="文件分发P2P" >nul 2>&1
netsh advfirewall firewall add rule name="文件分发P2P" dir=in action=allow protocol=TCP localport=9000 >nul 2>&1

if %errorlevel% equ 0 (
    echo ✅ 防火墙规则添加成功
) else (
    echo ⚠️  防火墙规则添加失败（可能需要管理员权限）
    echo    请手动运行: netsh advfirewall firewall add rule name="文件分发P2P" dir=in action=allow protocol=TCP localport=9000
)

echo.
echo [4/4] 验证配置...
echo.

echo 当前P2P配置:
findstr /C:"P2P_" "%ENV_FILE%"

echo.
echo ============================================================
echo   P2P功能已启用
echo ============================================================
echo.
echo 配置说明:
echo   P2P_ENABLED=True    - 启用P2P功能
echo   P2P_PRIORITY=True   - 优先使用P2P下载
echo   P2P_PORT=9000       - P2P监听端口
echo.
echo 下一步:
echo   1. 重启客户端程序
echo   2. 查看日志确认P2P功能启动
echo   3. 应该看到: "P2P功能已启用"
echo.
echo 工作原理:
echo   - 第一台设备从服务器下载
echo   - 后续设备从内网其他设备下载
echo   - 自动减轻服务器压力
echo.
echo 如需恢复原配置:
echo   copy .env.backup_p2p .env
echo.
pause
