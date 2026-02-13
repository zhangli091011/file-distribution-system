# -*- coding: utf-8 -*-
"""
哈希工具模块

提供密码哈希和文件校验功能
"""

from passlib.context import CryptContext
import hashlib
from typing import BinaryIO

# 密码哈希上下文
#
# 说明：
# - bcrypt 算法对密码长度存在 72 bytes 的限制（超过会报错或被截断）
# - 为了避免在不同 bcrypt 后端/版本下出现 “password cannot be longer than 72 bytes” 的启动错误，
#   这里改用 pbkdf2_sha256（无该限制，且跨平台更稳定）。
#
# 如需兼容历史 bcrypt 哈希，可将 schemes 改为 ["pbkdf2_sha256", "bcrypt"]，
# 并确保 bcrypt 后端可用。但 MVP 默认不启用以减少环境问题。
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    对密码进行哈希处理
    
    使用 bcrypt 算法，自动添加盐值
    
    Args:
        password: 明文密码
        
    Returns:
        str: 哈希后的密码
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码是否正确
    
    Args:
        plain_password: 明文密码
        hashed_password: 哈希密码
        
    Returns:
        bool: 密码是否匹配
    """
    return pwd_context.verify(plain_password, hashed_password)


def calculate_file_sha256(file_path: str) -> str:
    """
    计算文件的 SHA256 哈希值
    
    分块读取文件，适用于大文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        str: SHA256 哈希值（十六进制字符串）
    """
    sha256_hash = hashlib.sha256()
    
    with open(file_path, "rb") as f:
        # 分块读取，每次 8KB
        for chunk in iter(lambda: f.read(8192), b""):
            sha256_hash.update(chunk)
    
    return sha256_hash.hexdigest()


def calculate_stream_sha256(file_stream: BinaryIO) -> str:
    """
    计算文件流的 SHA256 哈希值
    
    Args:
        file_stream: 文件流对象
        
    Returns:
        str: SHA256 哈希值
    """
    sha256_hash = hashlib.sha256()
    
    for chunk in iter(lambda: file_stream.read(8192), b""):
        sha256_hash.update(chunk)
    
    # 重置文件指针
    file_stream.seek(0)
    
    return sha256_hash.hexdigest()


def calculate_chunk_sha256(data: bytes) -> str:
    """
    计算数据块的 SHA256 哈希值
    
    Args:
        data: 字节数据
        
    Returns:
        str: SHA256 哈希值
    """
    return hashlib.sha256(data).hexdigest()

