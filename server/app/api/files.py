# -*- coding: utf-8 -*-
"""
文件管理 API 路由

处理文件上传、下载、删除等操作
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import io

from app.database import get_db
from app.schemas.file import FileResponse, FileChunkInfo
from app.services.file_service import FileService
from app.middlewares.auth import get_current_user
from app.models.user import User
from app.config import settings

router = APIRouter()


@router.post("/upload", response_model=FileResponse, summary="上传文件")
async def upload_file(
    file: UploadFile = File(..., description="要上传的文件"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    上传文件接口
    
    支持大文件上传，自动计算 SHA256 哈希值
    
    - **file**: 要上传的文件（最大 1GB）
    """
    # 保存文件
    file_record = await FileService.save_uploaded_file(
        db, file, current_user.id
    )
    
    # 构建响应
    response = FileResponse(
        id=file_record.id,
        filename=file_record.filename,
        file_size=file_record.file_size,
        sha256=file_record.sha256,
        mime_type=file_record.mime_type,
        uploaded_by=file_record.uploaded_by,
        uploader_name=current_user.username,
        created_at=file_record.created_at
    )
    
    return response


@router.get("/", response_model=List[FileResponse], summary="获取文件列表")
async def get_files(
    skip: int = Query(0, ge=0, description="跳过数量"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取所有已上传的文件列表
    
    支持分页查询
    """
    files = await FileService.get_all_files(db, skip, limit)
    
    result = []
    for f in files:
        response = FileResponse(
            id=f.id,
            filename=f.filename,
            file_size=f.file_size,
            sha256=f.sha256,
            mime_type=f.mime_type,
            uploaded_by=f.uploaded_by,
            uploader_name=f.uploader.username if f.uploader else None,
            created_at=f.created_at
        )
        result.append(response)
    
    return result


@router.get("/{file_id}", response_model=FileResponse, summary="获取文件详情")
async def get_file(
    file_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取指定文件的详细信息
    
    - **file_id**: 文件ID
    """
    file = await FileService.get_file_by_id(db, file_id)
    
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    return FileResponse(
        id=file.id,
        filename=file.filename,
        file_size=file.file_size,
        sha256=file.sha256,
        mime_type=file.mime_type,
        uploaded_by=file.uploaded_by,
        uploader_name=file.uploader.username if file.uploader else None,
        created_at=file.created_at
    )


@router.get("/{file_id}/info", response_model=FileChunkInfo, summary="获取文件分片信息")
async def get_file_chunk_info(
    file_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取文件的分片下载信息
    
    客户端根据此信息进行分片下载
    
    - **file_id**: 文件ID
    """
    file = await FileService.get_file_by_id(db, file_id)
    
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    total_chunks = FileService.get_chunk_count(file.file_size)
    
    return FileChunkInfo(
        file_id=file.id,
        filename=file.filename,
        file_size=file.file_size,
        chunk_size=settings.CHUNK_SIZE,
        total_chunks=total_chunks,
        sha256=file.sha256
    )


@router.get("/{file_id}/chunk/{chunk_index}", summary="下载文件分片")
async def download_chunk(
    file_id: str,
    chunk_index: int,
    db: AsyncSession = Depends(get_db)
):
    """
    下载文件的指定分片
    
    支持断点续传，客户端可以按分片顺序下载
    
    - **file_id**: 文件ID
    - **chunk_index**: 分片索引（从0开始）
    """
    # 获取文件信息
    file = await FileService.get_file_by_id(db, file_id)
    
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    # 读取分片数据
    chunk_data, chunk_size = await FileService.read_file_chunk(
        file.file_path, chunk_index
    )
    
    # 计算总分片数
    total_chunks = FileService.get_chunk_count(file.file_size)
    
    # 返回分片数据
    return StreamingResponse(
        io.BytesIO(chunk_data),
        media_type="application/octet-stream",
        headers={
            "Content-Length": str(chunk_size),
            "X-Chunk-Index": str(chunk_index),
            "X-Total-Chunks": str(total_chunks),
            "X-File-SHA256": file.sha256
        }
    )


@router.delete("/{file_id}", summary="删除文件")
async def delete_file(
    file_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    删除指定文件
    
    同时删除物理文件和数据库记录
    
    - **file_id**: 文件ID
    """
    success = await FileService.delete_file(db, file_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    return {"message": "文件删除成功"}

