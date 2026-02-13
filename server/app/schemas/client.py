# -*- coding: utf-8 -*-
"""
客户端相关的 Pydantic 模式
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ClientBase(BaseModel):
    """客户端基础模式"""
    name: str = Field(..., min_length=1, max_length=100, description="客户端名称")
    group_id: Optional[str] = Field(None, description="所属分组ID")


class ClientCreate(ClientBase):
    """创建客户端请求模式"""
    pass


class ClientResponse(ClientBase):
    """客户端响应模式"""
    id: str = Field(..., description="客户端ID")
    token: str = Field(..., description="认证令牌")
    is_online: bool = Field(..., description="是否在线")
    last_seen: Optional[datetime] = Field(None, description="最后在线时间")
    ip_address: Optional[str] = Field(None, description="IP地址")
    created_at: datetime = Field(..., description="创建时间")
    group_name: Optional[str] = Field(None, description="分组名称")
    
    class Config:
        from_attributes = True


class ClientListResponse(BaseModel):
    """客户端列表项响应模式（不含token）"""
    id: str
    name: str
    group_id: Optional[str]
    is_online: bool
    last_seen: Optional[datetime]
    ip_address: Optional[str]
    created_at: datetime
    group_name: Optional[str] = None
    
    class Config:
        from_attributes = True


class ClientUpdate(BaseModel):
    """更新客户端请求模式"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    group_id: Optional[str] = None


class ClientStatusUpdate(BaseModel):
    """客户端状态更新消息"""
    client_id: str
    is_online: bool
    ip_address: Optional[str] = None

