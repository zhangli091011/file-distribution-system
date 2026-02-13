# -*- coding: utf-8 -*-
"""
文件数据模型

定义上传文件的元信息
"""

from sqlalchemy import Column, String, BigInteger, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database import Base


class File(Base):
    """
    文件表模型
    
    存储上传文件的元信息
    
    Attributes:
        id: 文件唯一标识（UUID）
        filename: 原始文件名
        stored_filename: 存储文件名（UUID格式，避免冲突）
        file_path: 文件存储路径
        file_size: 文件大小（字节）
        sha256: 文件SHA256哈希值
        mime_type: 文件MIME类型
        uploaded_by: 上传用户ID
        created_at: 上传时间
    """
    __tablename__ = "files"
    
    # 主键，使用UUID
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 原始文件名
    filename = Column(String(255), nullable=False, index=True)
    
    # 存储文件名（使用UUID避免文件名冲突）
    stored_filename = Column(String(36), unique=True, nullable=False)
    
    # 文件存储相对路径
    file_path = Column(String(500), nullable=False)
    
    # 文件大小（字节）
    file_size = Column(BigInteger, nullable=False)
    
    # 文件SHA256哈希值（用于校验）
    sha256 = Column(String(64), nullable=False, index=True)
    
    # 文件MIME类型
    mime_type = Column(String(100), nullable=True)
    
    # 上传用户（外键）
    uploaded_by = Column(String(36), ForeignKey("users.id"), nullable=False)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # 关联关系
    uploader = relationship("User", back_populates="files", lazy="selectin")
    tasks = relationship("Task", back_populates="file", lazy="selectin")
    
    def __repr__(self):
        return f"<File(id={self.id}, filename={self.filename}, size={self.file_size})>"

