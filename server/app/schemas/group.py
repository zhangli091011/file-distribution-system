# -*- coding: utf-8 -*-
"""
分组相关的 Pydantic 模式
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class GroupBase(BaseModel):
    """分组基础模式"""
    name: str = Field(..., min_length=1, max_length=100, description="分组名称")
    description: Optional[str] = Field(None, description="分组描述")


class GroupCreate(GroupBase):
    """创建分组请求模式"""
    pass


class GroupResponse(GroupBase):
    """分组响应模式"""
    id: str = Field(..., description="分组ID")
    created_at: datetime = Field(..., description="创建时间")
    client_count: int = Field(default=0, description="客户端数量")
    
    class Config:
        from_attributes = True


class GroupUpdate(BaseModel):
    """更新分组请求模式"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None

