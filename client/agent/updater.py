# -*- coding: utf-8 -*-
"""
远程更新模块

支持客户端自动更新、配置更新
"""

import os
import sys
import asyncio
import aiohttp
import aiofiles
import subprocess
from pathlib import Path
from typing import Optional

from agent.config import settings
from agent.utils import log_info, log_warning, log_error, verify_file_integrity


class ClientUpdater:
    """
    客户端更新器
    
    支持：
    - 检查更新
    - 下载更新包
    - 应用更新
    - 回滚更新
    """
    
    def __init__(self):
        """初始化更新器"""
        self.server_url = settings.SERVER_URL.rstrip('/')
        self.current_version = self._get_current_version()
        self.update_dir = Path(settings.DOWNLOAD_DIR) / ".updates"
        self.update_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_current_version(self) -> str:
        """
        获取当前客户端版本
        
        Returns:
            str: 版本号
        """
        # 从版本文件读取
        version_file = Path(__file__).parent / "VERSION"
        if version_file.exists():
            return version_file.read_text().strip()
        
        return "1.0.0"  # 默认版本
    
    async def check_update(self) -> Optional[dict]:
        """
        检查是否有可用更新
        
        Returns:
            Optional[dict]: 更新信息，无更新返回None
        """
        url = f"{self.server_url}/api/updates/check"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    params={
                        'client_id': settings.CLIENT_ID,
                        'current_version': self.current_version
                    },
                    headers={'Authorization': f'Bearer {settings.CLIENT_TOKEN}'},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        if data.get('has_update'):
                            log_info(f"发现新版本: {data['version']}")
                            return data
                        else:
                            log_info("当前已是最新版本")
                            return None
                    else:
                        log_warning(f"检查更新失败: {response.status}")
                        return None
                        
        except Exception as e:
            log_error(f"检查更新异常: {e}")
            return None
    
    async def download_update(self, update_info: dict) -> Optional[str]:
        """
        下载更新包
        
        Args:
            update_info: 更新信息
            
        Returns:
            Optional[str]: 更新包路径，失败返回None
        """
        download_url = update_info.get('download_url')
        version = update_info.get('version')
        file_hash = update_info.get('sha256')
        
        if not download_url:
            log_error("更新信息中缺少下载地址")
            return None
        
        # 构建完整URL
        if not download_url.startswith('http'):
            download_url = f"{self.server_url}{download_url}"
        
        update_file = self.update_dir / f"update_{version}.zip"
        
        log_info(f"开始下载更新包: {version}")
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    download_url,
                    headers={'Authorization': f'Bearer {settings.CLIENT_TOKEN}'},
                    timeout=aiohttp.ClientTimeout(total=300)
                ) as response:
                    if response.status != 200:
                        log_error(f"下载更新包失败: {response.status}")
                        return None
                    
                    total_size = int(response.headers.get('Content-Length', 0))
                    downloaded = 0
                    
                    async with aiofiles.open(update_file, 'wb') as f:
                        async for chunk in response.content.iter_chunked(8192):
                            await f.write(chunk)
                            downloaded += len(chunk)
                            
                            if total_size > 0:
                                progress = int((downloaded / total_size) * 100)
                                if progress % 10 == 0:
                                    log_info(f"下载进度: {progress}%")
            
            # 校验文件
            if file_hash:
                log_info("校验更新包...")
                if not verify_file_integrity(str(update_file), file_hash):
                    log_error("更新包校验失败")
                    update_file.unlink()
                    return None
            
            log_info(f"更新包下载完成: {update_file}")
            return str(update_file)
            
        except Exception as e:
            log_error(f"下载更新包异常: {e}")
            if update_file.exists():
                update_file.unlink()
            return None
    
    async def apply_update(self, update_file: str) -> bool:
        """
        应用更新
        
        Args:
            update_file: 更新包路径
            
        Returns:
            bool: 是否成功
        """
        log_info(f"准备应用更新: {update_file}")
        
        try:
            import zipfile
            
            # 解压更新包
            extract_dir = self.update_dir / "extracted"
            extract_dir.mkdir(exist_ok=True)
            
            log_info("解压更新包...")
            with zipfile.ZipFile(update_file, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
            
            # 检查更新脚本
            update_script = extract_dir / "update.py"
            if update_script.exists():
                log_info("执行更新脚本...")
                # 在新进程中执行更新脚本
                subprocess.Popen([
                    sys.executable,
                    str(update_script),
                    str(Path(sys.executable).parent)  # 安装目录
                ])
                
                log_info("更新脚本已启动，客户端将重启...")
                return True
            else:
                log_error("更新包中缺少更新脚本")
                return False
                
        except Exception as e:
            log_error(f"应用更新失败: {e}")
            return False
    
    async def auto_update(self) -> bool:
        """
        自动更新流程
        
        Returns:
            bool: 是否成功更新
        """
        log_info("="*60)
        log_info("🚀 开始自动更新流程")
        log_info("="*60)
        
        try:
            # 1. 检查更新
            log_info("[1/3] 检查更新...")
            update_info = await self.check_update()
            if not update_info:
                log_info("❌ 没有可用的更新")
                return False
            
            version = update_info.get('version', '未知')
            size_mb = update_info.get('size', 0) / 1024 / 1024
            log_info(f"✅ 发现新版本: {version} (大小: {size_mb:.2f} MB)")
            
            # 2. 下载更新
            log_info(f"[2/3] 下载更新包...")
            update_file = await self.download_update(update_info)
            if not update_file:
                log_error("❌ 下载更新包失败")
                return False
            
            log_info(f"✅ 更新包下载完成: {update_file}")
            
            # 3. 应用更新
            log_info(f"[3/3] 应用更新...")
            success = await self.apply_update(update_file)
            
            if success:
                log_info("="*60)
                log_info("✅ 更新成功！客户端即将重启...")
                log_info("="*60)
            else:
                log_error("="*60)
                log_error("❌ 更新失败")
                log_error("="*60)
            
            return success
            
        except Exception as e:
            log_error("="*60)
            log_error(f"❌ 自动更新异常: {e}")
            log_error("="*60)
            return False
        success = await self.apply_update(update_file)
        
        return success
    
    async def update_config(self) -> bool:
        """
        从服务器更新配置
        
        Returns:
            bool: 是否成功
        """
        url = f"{self.server_url}/api/updates/config"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    params={'client_id': settings.CLIENT_ID},
                    headers={'Authorization': f'Bearer {settings.CLIENT_TOKEN}'},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    if response.status == 200:
                        config_data = await response.json()
                        
                        # 更新配置文件
                        await self._save_config(config_data)
                        
                        log_info("配置更新成功")
                        return True
                    else:
                        log_warning(f"获取配置失败: {response.status}")
                        return False
                        
        except Exception as e:
            log_error(f"更新配置异常: {e}")
            return False
    
    async def _save_config(self, config_data: dict):
        """
        保存配置到文件
        
        Args:
            config_data: 配置数据
        """
        # 找到 .env 文件位置
        if getattr(sys, 'frozen', False):
            # 打包环境 - 使用程序所在目录
            env_file = Path(sys.executable).parent / ".env"
        else:
            # 开发环境 - 使用项目目录
            env_file = Path(__file__).parent.parent / ".env"
        
        # 生成新的 .env 内容
        env_content = []
        for key, value in config_data.items():
            env_content.append(f"{key}={value}")
        
        # 写入文件
        async with aiofiles.open(env_file, 'w', encoding='utf-8') as f:
            await f.write('\n'.join(env_content))
        
        log_info(f"配置已保存到: {env_file}")


class ConfigUpdater:
    """
    配置更新器
    
    支持热更新配置，无需重启客户端
    """
    
    def __init__(self):
        """初始化配置更新器"""
        self.server_url = settings.SERVER_URL.rstrip('/')
    
    async def fetch_latest_config(self) -> Optional[dict]:
        """
        从服务器获取最新配置
        
        Returns:
            Optional[dict]: 配置数据
        """
        url = f"{self.server_url}/api/updates/config"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    params={'client_id': settings.CLIENT_ID},
                    headers={'Authorization': f'Bearer {settings.CLIENT_TOKEN}'},
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    if response.status == 200:
                        return await response.json()
                    else:
                        log_warning(f"获取配置失败: {response.status}")
                        return None
                        
        except Exception as e:
            log_error(f"获取配置异常: {e}")
            return None
    
    async def apply_config(self, config_data: dict) -> bool:
        """
        应用配置（热更新）
        
        Args:
            config_data: 配置数据
            
        Returns:
            bool: 是否成功
        """
        try:
            updated_count = 0
            
            # 更新运行时配置
            for key, value in config_data.items():
                if hasattr(settings, key):
                    old_value = getattr(settings, key)
                    if old_value != value:
                        setattr(settings, key, value)
                        log_info(f"  ✓ {key}: {old_value} → {value}")
                        updated_count += 1
            
            if updated_count > 0:
                log_info(f"✅ 成功更新 {updated_count} 个配置项")
                return True
            else:
                log_info("配置无变化")
                return True
                
        except Exception as e:
            log_error(f"应用配置失败: {e}")
            return False
    
    async def watch_config_changes(self, interval: int = 300):
        """
        监听配置变化
        
        Args:
            interval: 检查间隔（秒）
        """
        log_info(f"开始监听配置变化，间隔: {interval}秒")
        
        while True:
            try:
                config_data = await self.fetch_latest_config()
                if config_data:
                    await self.apply_config(config_data)
                
                await asyncio.sleep(interval)
                
            except Exception as e:
                log_error(f"配置监听异常: {e}")
                await asyncio.sleep(interval)
