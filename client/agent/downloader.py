# -*- coding: utf-8 -*-
"""
文件下载器模块

支持分片下载、断点续传、自动重试
"""

import os
import asyncio
import aiohttp
import aiofiles
from typing import Optional, Callable
from dataclasses import dataclass

from agent.config import settings
from agent.utils import (
    log_info, log_warning, log_error,
    verify_file_integrity, format_size, format_progress
)


@dataclass
class DownloadTask:
    """
    下载任务数据类
    """
    task_id: str           # 任务ID
    file_id: str           # 文件ID
    filename: str          # 文件名
    file_size: int         # 文件大小
    chunk_size: int        # 分片大小
    total_chunks: int      # 总分片数
    sha256: str            # 文件SHA256
    
    # 下载状态
    downloaded_chunks: int = 0      # 已下载分片数
    downloaded_bytes: int = 0       # 已下载字节数
    status: str = "pending"         # 状态
    error_message: str = ""         # 错误信息


class FileDownloader:
    """
    文件下载器
    
    支持分片下载、断点续传、自动重试
    """
    
    def __init__(
        self,
        server_url: str,
        on_progress: Optional[Callable] = None,
        on_complete: Optional[Callable] = None,
        on_error: Optional[Callable] = None
    ):
        """
        初始化下载器
        
        Args:
            server_url: 服务端API地址
            on_progress: 进度回调函数
            on_complete: 完成回调函数
            on_error: 错误回调函数
        """
        self.server_url = server_url.rstrip('/')
        self.on_progress = on_progress
        self.on_complete = on_complete
        self.on_error = on_error
        
        # 下载目录
        self.download_dir = settings.DOWNLOAD_DIR
        os.makedirs(self.download_dir, exist_ok=True)
        
        # 并发限制
        self.semaphore = asyncio.Semaphore(settings.CONCURRENT_DOWNLOADS)
    
    async def download_file(self, task: DownloadTask) -> bool:
        """
        下载文件
        
        分片下载，支持断点续传
        
        Args:
            task: 下载任务
            
        Returns:
            bool: 是否下载成功
        """
        # 目标文件路径
        file_path = os.path.join(self.download_dir, task.filename)
        temp_path = f"{file_path}.downloading"
        
        log_info(f"开始下载: {task.filename}, 大小: {format_size(task.file_size)}, 分片: {task.total_chunks}")
        
        task.status = "downloading"
        
        try:
            # 检查是否有未完成的下载（断点续传）
            start_chunk = 0
            if os.path.exists(temp_path):
                # 计算已下载的分片数
                existing_size = os.path.getsize(temp_path)
                start_chunk = existing_size // task.chunk_size
                task.downloaded_bytes = existing_size
                task.downloaded_chunks = start_chunk
                log_info(f"检测到未完成的下载，从分片 {start_chunk} 继续")
            
            # 创建 HTTP 会话
            async with aiohttp.ClientSession() as session:
                # 打开文件（追加模式用于断点续传）
                mode = 'ab' if start_chunk > 0 else 'wb'
                async with aiofiles.open(temp_path, mode) as f:
                    
                    # 下载每个分片
                    for chunk_index in range(start_chunk, task.total_chunks):
                        # 下载分片（带重试）
                        chunk_data = await self._download_chunk_with_retry(
                            session, task.file_id, chunk_index
                        )
                        
                        if chunk_data is None:
                            raise Exception(f"分片 {chunk_index} 下载失败")
                        
                        # 写入文件
                        await f.write(chunk_data)
                        
                        # 更新进度
                        task.downloaded_chunks = chunk_index + 1
                        task.downloaded_bytes += len(chunk_data)
                        
                        # 计算进度
                        progress = int((task.downloaded_chunks / task.total_chunks) * 100)
                        
                        # 回调进度
                        if self.on_progress:
                            await self.on_progress(task.task_id, progress)
                        
                        log_info(f"下载进度: {task.filename} - {format_progress(task.downloaded_bytes, task.file_size)}")
            
            # 校验文件完整性
            log_info(f"校验文件完整性: {task.filename}")
            if not verify_file_integrity(temp_path, task.sha256):
                raise Exception("文件校验失败，SHA256 不匹配")
            
            # 重命名为最终文件
            if os.path.exists(file_path):
                os.remove(file_path)
            os.rename(temp_path, file_path)
            
            task.status = "completed"
            log_info(f"下载完成: {task.filename}")
            
            # 回调完成
            if self.on_complete:
                await self.on_complete(task.task_id)
            
            return True
            
        except Exception as e:
            task.status = "failed"
            task.error_message = str(e)
            log_error(f"下载失败: {task.filename}, 错误: {e}")
            
            # 回调错误
            if self.on_error:
                await self.on_error(task.task_id, str(e))
            
            return False
    
    async def _download_chunk_with_retry(
        self,
        session: aiohttp.ClientSession,
        file_id: str,
        chunk_index: int
    ) -> Optional[bytes]:
        """
        下载分片（带重试）
        
        Args:
            session: HTTP 会话
            file_id: 文件ID
            chunk_index: 分片索引
            
        Returns:
            Optional[bytes]: 分片数据，失败返回 None
        """
        url = f"{self.server_url}/api/files/{file_id}/chunk/{chunk_index}"
        
        for attempt in range(settings.MAX_RETRIES):
            try:
                async with self.semaphore:
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=60)) as response:
                        if response.status == 200:
                            return await response.read()
                        else:
                            log_warning(f"分片下载失败: {chunk_index}, 状态码: {response.status}")
                            
            except asyncio.TimeoutError:
                log_warning(f"分片下载超时: {chunk_index}, 重试 {attempt + 1}/{settings.MAX_RETRIES}")
            except Exception as e:
                log_warning(f"分片下载错误: {chunk_index}, {e}, 重试 {attempt + 1}/{settings.MAX_RETRIES}")
            
            # 等待后重试
            if attempt < settings.MAX_RETRIES - 1:
                await asyncio.sleep(settings.RETRY_DELAY)
        
        return None
    
    async def cancel_download(self, task_id: str):
        """
        取消下载任务
        
        Args:
            task_id: 任务ID
        """
        log_info(f"取消下载任务: {task_id}")
        # TODO: 实现取消逻辑
    
    def get_download_path(self, filename: str) -> str:
        """
        获取下载文件的完整路径
        
        Args:
            filename: 文件名
            
        Returns:
            str: 完整路径
        """
        return os.path.join(self.download_dir, filename)

