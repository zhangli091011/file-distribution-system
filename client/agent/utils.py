# -*- coding: utf-8 -*-
"""
工具函数模块

提供文件校验、日志等功能
"""

import hashlib
import logging
import sys
from datetime import datetime
from typing import Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger("agent")


def calculate_file_sha256(file_path: str) -> str:
    """
    计算文件的 SHA256 哈希值
    
    分块读取，适用于大文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        str: SHA256 哈希值（十六进制字符串）
    """
    sha256_hash = hashlib.sha256()
    
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256_hash.update(chunk)
    
    return sha256_hash.hexdigest()


# 别名，用于P2P模块
calculate_file_hash = calculate_file_sha256


def verify_file_integrity(file_path: str, expected_sha256: str) -> bool:
    """
    验证文件完整性
    
    Args:
        file_path: 文件路径
        expected_sha256: 预期的 SHA256 值
        
    Returns:
        bool: 文件是否完整
    """
    try:
        actual_sha256 = calculate_file_sha256(file_path)
        return actual_sha256.lower() == expected_sha256.lower()
    except Exception as e:
        logger.error(f"文件校验失败: {e}")
        return False


def format_size(size_bytes: int) -> str:
    """
    格式化文件大小
    
    Args:
        size_bytes: 字节数
        
    Returns:
        str: 格式化后的大小字符串
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} PB"


def format_progress(current: int, total: int) -> str:
    """
    格式化下载进度
    
    Args:
        current: 当前已下载大小
        total: 总大小
        
    Returns:
        str: 进度字符串
    """
    if total <= 0:
        return "0%"
    
    percentage = (current / total) * 100
    return f"{percentage:.1f}%"


def log_info(message: str, **kwargs):
    """记录 INFO 日志"""
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.info(message)


def log_warning(message: str, **kwargs):
    """记录 WARNING 日志"""
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.warning(message)


def log_error(message: str, **kwargs):
    """记录 ERROR 日志"""
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.error(message)


def log_debug(message: str, **kwargs):
    """记录 DEBUG 日志"""
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.debug(message)

