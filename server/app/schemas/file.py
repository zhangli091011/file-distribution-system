# -*- coding: utf-8 -*-
"""
文件相关的 Pydantic 模式
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class FileBase(BaseModel):
    """文件基础模式"""
    filename: str = Field(..., description="文件名")


class FileResponse(FileBase):
    """文件响应模式"""
    id: str = Field(..., description="文件ID")
    file_size: int = Field(..., description="文件大小（字节）")
    sha256: str = Field(..., description="SHA256哈希值")
    mime_type: Optional[str] = Field(None, description="MIME类型")
    uploaded_by: str = Field(..., description="上传用户ID")
    uploader_name: Optional[str] = Field(None, description="上传用户名")
    created_at: datetime = Field(..., description="上传时间")
    
    class Config:
        from_attributes = True


class FileChunkInfo(BaseModel):
    """文件分片信息"""
    file_id: str = Field(..., description="文件ID")
    filename: str = Field(..., description="文件名")
    file_size: int = Field(..., description="文件大小")
    chunk_size: int = Field(..., description="分片大小")
    total_chunks: int = Field(..., description="总分片数")
    sha256: str = Field(..., description="文件SHA256")


class FileDownloadRequest(BaseModel):
    """文件下载请求"""
    file_id: str = Field(..., description="文件ID")
    chunk_index: int = Field(..., ge=0, description="分片索引")

