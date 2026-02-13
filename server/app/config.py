# -*- coding: utf-8 -*-
"""
配置管理模块

使用 pydantic-settings 从环境变量加载配置
支持 .env 文件和系统环境变量
"""

from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """
    应用配置类
    
    配置优先级：环境变量 > .env 文件 > 默认值
    """
    
    # ============ 服务配置 ============
    # 服务监听地址
    SERVER_HOST: str = "0.0.0.0"
    # 服务端口
    SERVER_PORT: int = 8000
    # 调试模式
    DEBUG: bool = True
    
    # ============ 数据库配置 ============
    # SQLite 数据库连接URL
    DATABASE_URL: str = "sqlite+aiosqlite:///./data.db"
    
    # ============ JWT 认证配置 ============
    # JWT 密钥（生产环境必须更换）
    JWT_SECRET: str = "your-secret-key-change-in-production-1234567890"
    # JWT 算法
    JWT_ALGORITHM: str = "HS256"
    # JWT 过期时间（小时）
    JWT_EXPIRE_HOURS: int = 24
    
    # ============ 文件配置 ============
    # 文件上传目录
    UPLOAD_DIR: str = "./uploads"
    # 最大文件大小（字节），默认 1GB
    MAX_FILE_SIZE: int = 1073741824
    # 分片大小（字节），默认 1MB
    CHUNK_SIZE: int = 1048576
    
    class Config:
        # 从 .env 文件加载配置
        env_file = ".env"
        env_file_encoding = "utf-8"
        # 允许额外的配置项
        extra = "ignore"


# 创建全局配置实例
settings = Settings()


def ensure_directories():
    """
    确保必要的目录存在
    """
    # 创建上传目录
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    # 创建数据目录
    db_dir = os.path.dirname(settings.DATABASE_URL.replace("sqlite+aiosqlite:///", ""))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

