# -*- coding: utf-8 -*-
"""
任务相关的 Pydantic 模式
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.task import TaskStatus


class TaskBase(BaseModel):
    """任务基础模式"""
    file_id: str = Field(..., description="文件ID")


class TaskCreate(TaskBase):
    """创建任务请求模式（指定客户端列表）"""
    client_ids: List[str] = Field(..., min_length=1, description="目标客户端ID列表")


class TaskCreateByGroup(TaskBase):
    """按分组创建任务请求模式"""
    group_id: str = Field(..., description="目标分组ID")


class TaskResponse(TaskBase):
    """任务响应模式"""
    id: str = Field(..., description="任务ID")
    client_id: str = Field(..., description="客户端ID")
    client_name: Optional[str] = Field(None, description="客户端名称")
    filename: Optional[str] = Field(None, description="文件名")
    status: TaskStatus = Field(..., description="任务状态")
    progress: int = Field(..., description="下载进度(0-100)")
    retry_count: int = Field(..., description="重试次数")
    error_message: Optional[str] = Field(None, description="错误信息")
    created_at: datetime = Field(..., description="创建时间")
    started_at: Optional[datetime] = Field(None, description="开始时间")
    completed_at: Optional[datetime] = Field(None, description="完成时间")
    
    class Config:
        from_attributes = True


class TaskStatusUpdate(BaseModel):
    """任务状态更新（来自客户端）"""
    task_id: str = Field(..., description="任务ID")
    status: TaskStatus = Field(..., description="任务状态")
    progress: int = Field(default=0, ge=0, le=100, description="下载进度")
    message: Optional[str] = Field(None, description="状态消息")


class TaskBatchResponse(BaseModel):
    """批量创建任务响应"""
    total: int = Field(..., description="创建任务总数")
    success: int = Field(..., description="成功数")
    failed: int = Field(..., description="失败数")
    tasks: List[TaskResponse] = Field(..., description="任务列表")


# ============ WebSocket 消息模式 ============

class WSMessage(BaseModel):
    """WebSocket 基础消息"""
    type: str = Field(..., description="消息类型")


class WSTaskMessage(WSMessage):
    """WebSocket 任务消息（服务端->客户端）"""
    type: str = Field(default="task", description="消息类型")
    task_id: str = Field(..., description="任务ID")
    file_id: str = Field(..., description="文件ID")
    filename: str = Field(..., description="文件名")
    file_size: int = Field(..., description="文件大小")
    chunk_size: int = Field(..., description="分片大小")
    total_chunks: int = Field(..., description="总分片数")
    sha256: str = Field(..., description="文件SHA256")


class WSStatusMessage(WSMessage):
    """WebSocket 状态消息（客户端->服务端）"""
    type: str = Field(default="status", description="消息类型")
    task_id: str = Field(..., description="任务ID")
    status: str = Field(..., description="状态")
    progress: int = Field(default=0, description="进度")
    message: Optional[str] = Field(None, description="消息")


class WSHeartbeatMessage(WSMessage):
    """WebSocket 心跳消息"""
    type: str = Field(default="heartbeat", description="消息类型")
    timestamp: int = Field(..., description="时间戳")

