# -*- coding: utf-8 -*-
"""
日志数据模型

定义系统日志记录
"""

from sqlalchemy import Column, String, Text, DateTime, Enum as SQLEnum
from datetime import datetime
import uuid
import enum

from app.database import Base


class LogLevel(str, enum.Enum):
    """
    日志级别枚举
    """
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class LogSource(str, enum.Enum):
    """
    日志来源枚举
    """
    SERVER = "server"
    CLIENT = "client"
    TASK = "task"
    AUTH = "auth"
    FILE = "file"


class Log(Base):
    """
    日志表模型
    
    存储系统运行日志
    
    Attributes:
        id: 日志唯一标识（UUID）
        level: 日志级别
        source: 日志来源
        message: 日志内容
        details: 详细信息（JSON格式）
        user_id: 相关用户ID
        client_id: 相关客户端ID
        task_id: 相关任务ID
        ip_address: 请求IP地址
        created_at: 记录时间
    """
    __tablename__ = "logs"
    
    # 主键，使用UUID
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 日志级别
    level = Column(SQLEnum(LogLevel), default=LogLevel.INFO, nullable=False, index=True)
    
    # 日志来源
    source = Column(SQLEnum(LogSource), default=LogSource.SERVER, nullable=False, index=True)
    
    # 日志内容
    message = Column(Text, nullable=False)
    
    # 详细信息（可存储JSON）
    details = Column(Text, nullable=True)
    
    # 相关实体ID（可选）
    user_id = Column(String(36), nullable=True, index=True)
    client_id = Column(String(36), nullable=True, index=True)
    task_id = Column(String(36), nullable=True, index=True)
    
    # 请求IP地址
    ip_address = Column(String(50), nullable=True)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    def __repr__(self):
        return f"<Log(id={self.id}, level={self.level}, source={self.source})>"

