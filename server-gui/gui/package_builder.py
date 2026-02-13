# -*- coding: utf-8 -*-
"""
客户端安装包生成器

用于生成预配置的客户端安装包
"""

import os
import sys
import subprocess
import shutil
import tempfile
from pathlib import Path
from typing import Optional


class ClientPackageBuilder:
    """客户端安装包构建器"""
    
    def __init__(self):
        """初始化构建器"""
        self.project_root = Path(__file__).parent.parent.parent
        self.client_gui_dir = self.project_root / "client-gui"
        self.client_dir = self.project_root / "client"
        # 使用UUID确保唯一性
        import uuid
        unique_id = str(uuid.uuid4())[:8]
        self.build_dir = self.project_root / f"build_temp_{unique_id}"
        self.dist_dir = self.project_root / "dist_packages"
        
    def build_package(
        self, 
        client_name: str,
        client_id: str, 
        client_token: str,
        server_url: str = "http://localhost:8000",
        output_dir: Optional[str] = None,
        progress_callback=None
    ) -> str:
        """
        构建客户端安装包
        
        Args:
            client_name: 客户端名称
            client_id: 客户端ID
            client_token: 客户端Token
            server_url: 服务器地址
            output_dir: 输出目录
            progress_callback: 进度回调函数
            
        Returns:
            生成的安装包路径
        """
        try:
            if progress_callback:
                progress_callback("正在准备构建环境...")
            
            # 创建临时工作目录
            if self.build_dir.exists():
                shutil.rmtree(self.build_dir)
            self.build_dir.mkdir(parents=True, exist_ok=True)
            
            # 设置输出目录
            if output_dir:
                self.dist_dir = Path(output_dir)
            self.dist_dir.mkdir(parents=True, exist_ok=True)
            
            if progress_callback:
                progress_callback("正在复制客户端文件...")
            
            # 复制客户端 GUI 和核心代码到临时目录
            temp_client_dir = self.build_dir / "client_package"
            temp_client_dir.mkdir(parents=True, exist_ok=True)
            
            # 复制 client-gui
            shutil.copytree(
                self.client_gui_dir, 
                temp_client_dir / "client-gui",
                ignore=shutil.ignore_patterns('venv', '__pycache__', '*.pyc', '.env')
            )
            
            # 复制 client 核心代码
            shutil.copytree(
                self.client_dir / "agent",
                temp_client_dir / "client" / "agent",
                ignore=shutil.ignore_patterns('__pycache__', '*.pyc')
            )
            
            # 复制 client 的 requirements.txt
            shutil.copy2(
                self.client_dir / "requirements.txt",
                temp_client_dir / "client" / "requirements.txt"
            )
            
            if progress_callback:
                progress_callback("正在生成配置文件...")
            
            # 生成预配置的 .env 文件
            env_content = self._generate_env_file(
                server_url, client_id, client_token
            )
            
            env_path = temp_client_dir / "client" / ".env"
            env_path.parent.mkdir(parents=True, exist_ok=True)
            with open(env_path, 'w', encoding='utf-8') as f:
                f.write(env_content)
            
            if progress_callback:
                progress_callback("正在创建 PyInstaller 配置...")
            
            # 创建 PyInstaller spec 文件
            spec_content = self._generate_spec_file(
                str(temp_client_dir / "client-gui" / "client_gui.py"),
                client_name,
                temp_client_dir
            )
            
            spec_path = self.build_dir / f"{client_name}.spec"
            with open(spec_path, 'w', encoding='utf-8') as f:
                f.write(spec_content)
            
            if progress_callback:
                progress_callback("正在打包客户端（这可能需要几分钟）...")
            
            # 运行 PyInstaller
            self._run_pyinstaller(spec_path, progress_callback)
            
            if progress_callback:
                progress_callback("正在创建最终安装包...")
            
            # 创建最终安装包
            output_path = self._create_final_package(
                client_name, client_id
            )
            
            if progress_callback:
                progress_callback("构建完成！")
            
            # 清理临时文件（使用更安全的方式）
            try:
                if self.build_dir.exists():
                    import time
                    # 等待一小段时间确保文件句柄释放
                    time.sleep(0.5)
                    shutil.rmtree(self.build_dir, ignore_errors=True)
            except Exception as cleanup_error:
                # 清理失败不影响主流程
                if progress_callback:
                    progress_callback(f"警告: 临时文件清理失败 - {cleanup_error}")
            
            return output_path
            
        except Exception as e:
            # 清理临时文件（使用更安全的方式）
            try:
                if self.build_dir.exists():
                    import time
                    time.sleep(0.5)
                    shutil.rmtree(self.build_dir, ignore_errors=True)
            except:
                pass  # 清理失败不影响错误报告
            raise Exception(f"构建失败: {str(e)}")
    
    def _generate_env_file(
        self, 
        server_url: str, 
        client_id: str, 
        client_token: str
    ) -> str:
        """生成 .env 配置文件内容"""
        ws_url = server_url.replace('http://', 'ws://').replace('https://', 'wss://')
        
        return f"""# 文件分发系统客户端配置
# 此文件由服务端自动生成，请勿手动修改

# 服务器配置
SERVER_URL={server_url}
WS_URL={ws_url}

# 客户端认证
CLIENT_ID={client_id}
CLIENT_TOKEN={client_token}

# 下载配置
DOWNLOAD_DIR=./downloads
CHUNK_SIZE=1048576
MAX_CONCURRENT_DOWNLOADS=3

# 重试配置
MAX_RETRIES=3
RETRY_DELAY=5

# P2P配置（内网文件互传，减轻服务器压力）
P2P_ENABLED=True
P2P_PORT=9000
P2P_CHUNK_SIZE=1048576
P2P_PRIORITY=True
# P2P自动扫描内网（无需服务端推送节点列表）
P2P_AUTO_SCAN=True
# P2P扫描超时（秒）
P2P_SCAN_TIMEOUT=0.3
# P2P扫描指定网段（留空自动检测）
P2P_SCAN_SUBNET=

# 更新配置
AUTO_UPDATE_ENABLED=True
UPDATE_CHECK_INTERVAL=3600
CONFIG_SYNC_INTERVAL=300

# 连接配置
HEARTBEAT_INTERVAL=30
RECONNECT_DELAY=5

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=./logs/client.log
"""
    
    def _generate_spec_file(self, main_script: str, client_name: str, temp_client_dir: Path) -> str:
        """生成 PyInstaller spec 文件"""
        safe_name = client_name.replace(' ', '_').replace('-', '_')
        
        # 使用临时目录中的文件（包含预配置的 .env）
        agent_path = temp_client_dir / "client" / "agent"
        env_path = temp_client_dir / "client" / ".env"
        
        return f"""# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    [r'{main_script}'],
    pathex=[],
    binaries=[],
    datas=[
        (r'{agent_path}', 'agent'),
        (r'{env_path}', '.'),
    ],
    hiddenimports=[
        'PyQt5.QtCore',
        'PyQt5.QtGui',
        'PyQt5.QtWidgets',
        'qasync',
        'websockets',
        'websockets.legacy',
        'websockets.legacy.client',
        'aiohttp',
        'aiofiles',
        'pydantic',
        'pydantic_settings',
        'pydantic_settings.main',
        'pydantic_settings.sources',
        'pydantic_core',
        'pydantic_core._pydantic_core',
        'pydantic.deprecated',
        'pydantic.json_schema',
        'pydantic.fields',
        'pydantic.main',
        'pydantic.types',
        'dotenv',
        'python-dotenv',
        'asyncio',
        'aiosignal',
        'frozenlist',
        'multidict',
        'yarl',
        'attrs',
        'certifi',
        'charset_normalizer',
        'idna',
        'urllib3',
        'typing_extensions',
        'annotated_types',
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='{safe_name}_client',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # 无控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='{safe_name}_client',
)
"""
    
    def _run_pyinstaller(self, spec_path: Path, progress_callback=None):
        """运行 PyInstaller 打包"""
        try:
            # 检查并安装必要的依赖
            if progress_callback:
                progress_callback("检查打包依赖...")
            
            required_packages = [
                'PyInstaller',
                'qasync',
                'PyQt5',
                'websockets',
                'aiohttp',
                'aiofiles',
                'pydantic',
                'pydantic-settings',
                'python-dotenv'
            ]
            
            missing_packages = []
            for package in required_packages:
                module_name = package.lower().replace('-', '_')
                try:
                    __import__(module_name)
                except ImportError:
                    missing_packages.append(package)
            
            if missing_packages:
                if progress_callback:
                    progress_callback(f"安装缺失的依赖: {', '.join(missing_packages)}...")
                for package in missing_packages:
                    subprocess.run(
                        [sys.executable, '-m', 'pip', 'install', package],
                        capture_output=True,
                        check=True
                    )
            
            # 检查 PyInstaller 是否安装
            result = subprocess.run(
                [sys.executable, '-m', 'PyInstaller', '--version'],
                capture_output=True,
                text=True
            )
            
            if result.returncode != 0:
                raise Exception("PyInstaller 未安装，请先安装: pip install pyinstaller")
            
            # 运行打包命令
            cmd = [
                sys.executable,
                '-m',
                'PyInstaller',
                '--clean',
                '--noconfirm',
                '--distpath',
                str(self.build_dir / 'dist'),
                '--workpath',
                str(self.build_dir / 'work'),
                str(spec_path)
            ]
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding='utf-8',
                errors='replace'
            )
            
            # 实时读取输出
            for line in process.stdout:
                if progress_callback:
                    # 只显示重要信息
                    if any(keyword in line for keyword in ['Building', 'Analyzing', 'Processing', 'completed']):
                        progress_callback(line.strip()[:100])
            
            process.wait()
            
            if process.returncode != 0:
                raise Exception("PyInstaller 打包失败")
                
        except FileNotFoundError:
            raise Exception("找不到 Python 解释器或 PyInstaller")
    
    def _create_final_package(self, client_name: str, client_id: str) -> str:
        """创建最终的安装包压缩文件"""
        import zipfile
        
        safe_name = client_name.replace(' ', '_').replace('-', '_')
        dist_folder = self.build_dir / 'dist' / f'{safe_name}_client'
        
        if not dist_folder.exists():
            raise Exception(f"找不到打包输出目录: {dist_folder}")
        
        # 创建 README
        readme_content = f"""# {client_name} - 文件分发系统客户端

## 安装说明

此客户端已预配置好所有必要的设置，您只需要：

1. 解压此压缩包到任意目录
2. 双击运行 `{safe_name}_client.exe`
3. 客户端将自动连接到服务器

## 配置信息

- 客户端名称: {client_name}
- 客户端ID: {client_id}
- 配置文件: 已内置，无需手动配置

## 注意事项

- 首次运行可能需要几秒钟启动
- 确保网络连接正常
- 下载的文件将保存在 `downloads` 目录
- 如有问题，请查看 `logs` 目录中的日志文件

## 系统要求

- Windows 7 或更高版本
- 至少 100MB 可用磁盘空间
- 网络连接

---
生成时间: {self._get_timestamp()}
"""
        
        readme_path = dist_folder / 'README.txt'
        with open(readme_path, 'w', encoding='utf-8') as f:
            f.write(readme_content)
        
        # 创建压缩包
        output_filename = f"{safe_name}_client_{client_id[:8]}.zip"
        output_path = self.dist_dir / output_filename
        
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(dist_folder):
                for file in files:
                    file_path = Path(root) / file
                    arcname = file_path.relative_to(dist_folder.parent)
                    zipf.write(file_path, arcname)
        
        return str(output_path)
    
    def _get_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def check_dependencies(self) -> dict:
        """检查打包所需的依赖"""
        result = {
            'pyinstaller': False,
            'client_gui_exists': False,
            'client_exists': False,
        }
        
        # 检查 PyInstaller
        try:
            subprocess.run(
                [sys.executable, '-m', 'PyInstaller', '--version'],
                capture_output=True,
                check=True
            )
            result['pyinstaller'] = True
        except:
            pass
        
        # 检查客户端文件
        result['client_gui_exists'] = self.client_gui_dir.exists()
        result['client_exists'] = self.client_dir.exists()
        
        return result

