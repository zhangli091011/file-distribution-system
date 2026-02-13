# -*- coding: utf-8 -*-
"""
分组数据模型

定义客户端分组，用于批量管理和任务分发
"""

from sqlalchemy import Column, String, Text, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.database import Base


class Group(Base):
    """
    分组表模型
    
    用于将客户端分组管理，支持按组分发文件
    
    Attributes:
        id: 分组唯一标识（UUID）
        name: 分组名称
        description: 分组描述
        created_at: 创建时间
    """
    __tablename__ = "groups"
    
    # 主键，使用UUID
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 分组名称，唯一
    name = Column(String(100), unique=True, nullable=False, index=True)
    
    # 分组描述
    description = Column(Text, nullable=True)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # 关联关系：分组下的客户端
    clients = relationship("Client", back_populates="group", lazy="selectin")
    
    def __repr__(self):
        return f"<Group(id={self.id}, name={self.name})>"

