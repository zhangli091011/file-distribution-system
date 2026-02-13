# -*- coding: utf-8 -*-
"""
客户端数据模型

定义客户端代理（Agent）信息
"""

from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import secrets

from app.database import Base


class Client(Base):
    """
    客户端表模型
    
    存储客户端代理信息，包括认证令牌和在线状态
    
    Attributes:
        id: 客户端唯一标识（UUID）
        name: 客户端名称
        group_id: 所属分组ID
        token: 认证令牌
        is_online: 是否在线
        last_seen: 最后活跃时间
        ip_address: 最后连接的IP地址
        created_at: 创建时间
    """
    __tablename__ = "clients"
    
    # 主键，使用UUID
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 客户端名称
    name = Column(String(100), nullable=False, index=True)
    
    # 所属分组（外键）
    group_id = Column(String(36), ForeignKey("groups.id"), nullable=True)
    
    # 认证令牌（用于WebSocket连接认证）
    token = Column(String(64), unique=True, nullable=False, default=lambda: secrets.token_hex(32))
    
    # 在线状态
    is_online = Column(Boolean, default=False, nullable=False)
    
    # 最后活跃时间
    last_seen = Column(DateTime, nullable=True)
    
    # 最后连接的IP地址
    ip_address = Column(String(50), nullable=True)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # 关联关系
    group = relationship("Group", back_populates="clients", lazy="selectin")
    tasks = relationship("Task", back_populates="client", lazy="selectin")
    
    def __repr__(self):
        return f"<Client(id={self.id}, name={self.name}, online={self.is_online})>"
    
    def update_online_status(self, is_online: bool, ip_address: str = None):
        """
        更新客户端在线状态
        
        Args:
            is_online: 是否在线
            ip_address: IP地址
        """
        self.is_online = is_online
        self.last_seen = datetime.utcnow()
        if ip_address:
            self.ip_address = ip_address

