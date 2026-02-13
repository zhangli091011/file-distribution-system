@echo off
chcp 65001 >nul
echo ========================================
echo 安装客户端打包所需依赖
echo ========================================
echo.

echo [1/2] 安装 PyInstaller...
python -m pip install pyinstaller

echo.
echo [2/2] 安装客户端 GUI 依赖...
python -m pip install -r client-gui\requirements.txt

echo.
echo ========================================
echo 依赖安装完成！
echo ========================================
echo.
echo 现在可以运行 build_client_package.bat 进行打包
echo.
pause
