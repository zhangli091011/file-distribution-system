# -*- coding: utf-8 -*-
"""
客户端配置模块

从环境变量或 .env 文件加载配置
"""

import os
import sys
from pathlib import Path
from pydantic_settings import BaseSettings


def get_env_file_path():
    """
    获取 .env 文件路径
    
    支持：
    1. PyInstaller 打包后的环境
    2. 开发环境
    3. 当前工作目录
    """
    # 如果是 PyInstaller 打包后的环境
    if getattr(sys, 'frozen', False):
        # 打包后，.env 在 _internal 目录
        base_path = Path(sys._MEIPASS)
        env_path = base_path / ".env"
        if env_path.exists():
            return str(env_path)
        
        # 备选：程序所在目录
        exe_dir = Path(sys.executable).parent
        env_path = exe_dir / ".env"
        if env_path.exists():
            return str(env_path)
    
    # 开发环境：查找多个可能的位置
    possible_paths = [
        Path(".env"),  # 当前目录
        Path(__file__).parent.parent / ".env",  # client/.env
        Path(__file__).parent.parent.parent / "client" / ".env",  # 项目根目录/client/.env
    ]
    
    for path in possible_paths:
        if path.exists():
            return str(path)
    
    # 默认返回当前目录（即使不存在）
    return ".env"


class ClientSettings(BaseSettings):
    """
    客户端配置类
    
    配置优先级：环境变量 > .env 文件 > 默认值
    """
    
    # ============ 服务端配置 ============
    # HTTP API 地址
    SERVER_URL: str = "http://localhost:8000"
    # WebSocket 地址
    WS_URL: str = "ws://localhost:8000"
    
    # ============ 客户端身份 ============
    # 客户端ID（从服务端获取）
    CLIENT_ID: str = ""
    # 认证令牌（从服务端获取）
    CLIENT_TOKEN: str = ""
    
    # ============ 下载配置 ============
    # 下载文件存储目录（默认：程序目录下的downloads文件夹）
    DOWNLOAD_DIR: str = "./downloads"
    # 最大重试次数
    MAX_RETRIES: int = 3
    # 重试延迟（秒）
    RETRY_DELAY: int = 5
    # 并发下载数
    CONCURRENT_DOWNLOADS: int = 3
    
    # ============ P2P 配置 ============
    # 是否启用P2P功能
    P2P_ENABLED: bool = True
    # P2P服务器监听端口
    P2P_PORT: int = 9000
    # P2P分片大小（字节）
    P2P_CHUNK_SIZE: int = 1048576  # 1MB
    # P2P优先级（优先从P2P下载）
    P2P_PRIORITY: bool = True
    # P2P自动扫描内网（无需服务端推送节点列表）
    P2P_AUTO_SCAN: bool = True
    # P2P扫描超时（秒）
    P2P_SCAN_TIMEOUT: float = 0.3
    # P2P扫描指定网段（留空则自动检测）
    P2P_SCAN_SUBNET: str = ""
    
    # ============ 更新配置 ============
    # 是否启用自动更新
    AUTO_UPDATE_ENABLED: bool = True
    # 更新检查间隔（秒）
    UPDATE_CHECK_INTERVAL: int = 3600  # 1小时
    # 配置同步间隔（秒）
    CONFIG_SYNC_INTERVAL: int = 300  # 5分钟
    
    # ============ 连接配置 ============
    # 心跳间隔（秒）
    HEARTBEAT_INTERVAL: int = 30
    # 重连延迟（秒）
    RECONNECT_DELAY: int = 5
    
    class Config:
        env_file = get_env_file_path()
        env_file_encoding = "utf-8"
        extra = "ignore"


# 创建全局配置实例
settings = ClientSettings()


def ensure_directories():
    """
    确保必要的目录存在
    """
    # 处理下载目录路径
    download_dir = settings.DOWNLOAD_DIR
    
    # 如果是相对路径，转换为基于程序目录的绝对路径
    if not os.path.isabs(download_dir):
        if getattr(sys, 'frozen', False):
            # 打包后：相对于可执行文件所在目录
            base_dir = Path(sys.executable).parent
        else:
            # 开发环境：相对于项目根目录
            base_dir = Path(__file__).parent.parent
        
        download_dir = str(base_dir / download_dir)
        # 更新settings中的路径为绝对路径
        settings.DOWNLOAD_DIR = download_dir
    
    # 创建目录
    os.makedirs(settings.DOWNLOAD_DIR, exist_ok=True)


def validate_config() -> bool:
    """
    验证配置是否完整
    
    Returns:
        bool: 配置是否有效
    """
    if not settings.CLIENT_ID:
        print("错误：未配置 CLIENT_ID")
        return False
    
    if not settings.CLIENT_TOKEN:
        print("错误：未配置 CLIENT_TOKEN")
        return False
    
    if not settings.SERVER_URL:
        print("错误：未配置 SERVER_URL")
        return False
    
    return True

