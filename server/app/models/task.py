# -*- coding: utf-8 -*-
"""
任务数据模型

定义文件分发任务
"""

from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.database import Base


class TaskStatus(str, enum.Enum):
    """
    任务状态枚举
    
    pending: 待处理（等待客户端接收）
    downloading: 下载中
    completed: 已完成
    failed: 失败
    cancelled: 已取消
    """
    PENDING = "pending"
    DOWNLOADING = "downloading"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Task(Base):
    """
    任务表模型
    
    存储文件分发任务信息
    
    Attributes:
        id: 任务唯一标识（UUID）
        file_id: 要分发的文件ID
        client_id: 目标客户端ID
        status: 任务状态
        progress: 下载进度（0-100）
        retry_count: 已重试次数
        max_retries: 最大重试次数
        error_message: 错误信息
        created_at: 创建时间
        started_at: 开始时间
        completed_at: 完成时间
    """
    __tablename__ = "tasks"
    
    # 主键，使用UUID
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # 要分发的文件（外键）
    file_id = Column(String(36), ForeignKey("files.id"), nullable=False)
    
    # 目标客户端（外键）
    client_id = Column(String(36), ForeignKey("clients.id"), nullable=False)
    
    # 任务状态
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.PENDING, nullable=False, index=True)
    
    # 下载进度（0-100）
    progress = Column(Integer, default=0, nullable=False)
    
    # 重试次数
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    
    # 错误信息
    error_message = Column(String(500), nullable=True)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # 关联关系
    file = relationship("File", back_populates="tasks", lazy="selectin")
    client = relationship("Client", back_populates="tasks", lazy="selectin")
    
    def __repr__(self):
        return f"<Task(id={self.id}, status={self.status}, progress={self.progress}%)>"
    
    def start(self):
        """开始任务"""
        self.status = TaskStatus.DOWNLOADING
        self.started_at = datetime.utcnow()
    
    def update_progress(self, progress: int):
        """更新进度"""
        self.progress = min(max(progress, 0), 100)
    
    def complete(self):
        """完成任务"""
        self.status = TaskStatus.COMPLETED
        self.progress = 100
        self.completed_at = datetime.utcnow()
    
    def fail(self, error_message: str = None):
        """任务失败"""
        self.status = TaskStatus.FAILED
        self.error_message = error_message
        self.completed_at = datetime.utcnow()
    
    def can_retry(self) -> bool:
        """检查是否可以重试"""
        return self.retry_count < self.max_retries
    
    def increment_retry(self):
        """增加重试次数"""
        self.retry_count += 1
        self.status = TaskStatus.PENDING
        self.error_message = None

