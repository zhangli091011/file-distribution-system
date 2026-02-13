# -*- coding: utf-8 -*-
"""
文件服务模块

处理文件上传、存储和分片下载
"""

import os
import uuid
import aiofiles
from typing import Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import UploadFile, HTTPException, status

from app.config import settings
from app.models.file import File
from app.utils.hash import calculate_file_sha256
from app.utils.logger import log_info, log_error


class FileService:
    """
    文件服务类
    
    提供文件上传、下载、分片等功能
    """
    
    @staticmethod
    async def save_uploaded_file(
        db: AsyncSession,
        file: UploadFile,
        user_id: str
    ) -> File:
        """
        保存上传的文件
        
        Args:
            db: 数据库会话
            file: 上传的文件对象
            user_id: 上传用户ID
            
        Returns:
            File: 文件记录对象
            
        Raises:
            HTTPException: 文件过大或保存失败
        """
        # 生成存储文件名
        stored_filename = str(uuid.uuid4())
        file_path = os.path.join(settings.UPLOAD_DIR, stored_filename)
        
        try:
            # 确保上传目录存在
            os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
            
            # 异步保存文件
            file_size = 0
            async with aiofiles.open(file_path, 'wb') as f:
                while chunk := await file.read(8192):
                    file_size += len(chunk)
                    
                    # 检查文件大小限制
                    if file_size > settings.MAX_FILE_SIZE:
                        # 删除已写入的部分
                        await f.close()
                        os.remove(file_path)
                        raise HTTPException(
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail=f"文件大小超过限制 ({settings.MAX_FILE_SIZE} bytes)"
                        )
                    
                    await f.write(chunk)
            
            # 计算文件哈希
            sha256 = calculate_file_sha256(file_path)
            
            # 创建文件记录
            file_record = File(
                filename=file.filename,
                stored_filename=stored_filename,
                file_path=file_path,
                file_size=file_size,
                sha256=sha256,
                mime_type=file.content_type,
                uploaded_by=user_id
            )
            
            db.add(file_record)
            await db.flush()
            await db.refresh(file_record)
            
            log_info(f"文件上传成功: {file.filename}, 大小: {file_size}, SHA256: {sha256[:16]}...")
            return file_record
            
        except HTTPException:
            raise
        except Exception as e:
            # 清理失败的文件
            if os.path.exists(file_path):
                os.remove(file_path)
            log_error(f"文件上传失败: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"文件保存失败: {str(e)}"
            )
    
    @staticmethod
    async def get_file_by_id(db: AsyncSession, file_id: str) -> Optional[File]:
        """
        根据ID获取文件记录
        
        Args:
            db: 数据库会话
            file_id: 文件ID
            
        Returns:
            File: 文件记录对象
        """
        result = await db.execute(
            select(File).where(File.id == file_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_all_files(db: AsyncSession, skip: int = 0, limit: int = 100) -> list[File]:
        """
        获取所有文件列表
        
        Args:
            db: 数据库会话
            skip: 跳过数量
            limit: 返回数量限制
            
        Returns:
            list[File]: 文件列表
        """
        result = await db.execute(
            select(File)
            .order_by(File.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())
    
    @staticmethod
    def get_chunk_count(file_size: int) -> int:
        """
        计算文件分片数量
        
        Args:
            file_size: 文件大小（字节）
            
        Returns:
            int: 分片数量
        """
        return (file_size + settings.CHUNK_SIZE - 1) // settings.CHUNK_SIZE
    
    @staticmethod
    async def read_file_chunk(file_path: str, chunk_index: int) -> Tuple[bytes, int]:
        """
        读取文件指定分片
        
        Args:
            file_path: 文件路径
            chunk_index: 分片索引（从0开始）
            
        Returns:
            Tuple[bytes, int]: (分片数据, 实际读取大小)
            
        Raises:
            HTTPException: 文件不存在或分片索引无效
        """
        if not os.path.exists(file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在"
            )
        
        file_size = os.path.getsize(file_path)
        total_chunks = FileService.get_chunk_count(file_size)
        
        if chunk_index < 0 or chunk_index >= total_chunks:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"分片索引无效，有效范围: 0-{total_chunks - 1}"
            )
        
        # 计算读取位置和大小
        offset = chunk_index * settings.CHUNK_SIZE
        read_size = min(settings.CHUNK_SIZE, file_size - offset)
        
        async with aiofiles.open(file_path, 'rb') as f:
            await f.seek(offset)
            data = await f.read(read_size)
        
        return data, len(data)
    
    @staticmethod
    async def delete_file(db: AsyncSession, file_id: str) -> bool:
        """
        删除文件
        
        Args:
            db: 数据库会话
            file_id: 文件ID
            
        Returns:
            bool: 是否删除成功
        """
        file_record = await FileService.get_file_by_id(db, file_id)
        
        if not file_record:
            return False
        
        # 删除物理文件
        if os.path.exists(file_record.file_path):
            os.remove(file_record.file_path)
        
        # 删除数据库记录
        await db.delete(file_record)
        await db.flush()
        
        log_info(f"文件删除成功: {file_record.filename}")
        return True

