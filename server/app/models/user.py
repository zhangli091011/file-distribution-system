# -*- coding: utf-8 -*-
"""
用户数据模型

定义系统用户（管理员/普通用户）
"""

from sqlalchemy import Column, String, DateTime, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.database import Base


class UserRole(str, enum.Enum):
    """
    用户角色枚举
    
    admin: 管理员，拥有所有权限
    user: 普通用户，只能查看和操作自己的资源
    """
    ADMIN = "admin"
    USER = "user"


class User(Base):
    """
    用户表模型
    
    存储系统用户信息，包括认证凭据和角色
    
    Attributes:
        id: 用户唯一标识（UUID）
        username: 用户名（唯一）
        password_hash: 密码哈希值
        role: 用户角色
        created_at: 创建时间
        updated_at: 更新时间
    """
    __tablename__ = "users"
    
    # 主键，使用UUID
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 用户名，唯一且不能为空
    username = Column(String(50), unique=True, nullable=False, index=True)
    
    # 密码哈希，使用 bcrypt 加密
    password_hash = Column(String(255), nullable=False)
    
    # 用户角色
    role = Column(SQLEnum(UserRole), default=UserRole.USER, nullable=False)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联关系：用户上传的文件
    files = relationship("File", back_populates="uploader", lazy="selectin")
    
    def __repr__(self):
        return f"<User(id={self.id}, username={self.username}, role={self.role})>"

