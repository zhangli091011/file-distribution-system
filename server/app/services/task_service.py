# -*- coding: utf-8 -*-
"""
任务服务模块

处理文件分发任务的创建、管理和状态更新
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.models.task import Task, TaskStatus
from app.models.client import Client
from app.models.file import File
from app.models.group import Group
from app.services.file_service import FileService
from app.services.ws_manager import ws_manager
from app.schemas.task import WSTaskMessage
from app.config import settings
from app.utils.logger import log_info, log_warning, log_error


class TaskService:
    """
    任务服务类
    
    提供任务创建、查询、更新等功能
    """
    
    @staticmethod
    async def create_task(
        db: AsyncSession,
        file_id: str,
        client_id: str
    ) -> Task:
        """
        创建单个分发任务
        
        Args:
            db: 数据库会话
            file_id: 文件ID
            client_id: 目标客户端ID
            
        Returns:
            Task: 创建的任务对象
            
        Raises:
            HTTPException: 文件或客户端不存在
        """
        # 验证文件存在
        file = await FileService.get_file_by_id(db, file_id)
        if not file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在"
            )
        
        # 验证客户端存在
        result = await db.execute(
            select(Client).where(Client.id == client_id)
        )
        client = result.scalar_one_or_none()
        
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="客户端不存在"
            )
        
        # 创建任务
        task = Task(
            file_id=file_id,
            client_id=client_id
        )
        
        db.add(task)
        await db.flush()
        await db.refresh(task)
        
        log_info(f"创建任务: {task.id}, 文件: {file.filename}, 客户端: {client.name}")
        
        # 如果客户端在线，立即推送任务
        if client.is_online:
            await TaskService.push_task_to_client(db, task)
        
        return task
    
    @staticmethod
    async def create_tasks_for_clients(
        db: AsyncSession,
        file_id: str,
        client_ids: List[str]
    ) -> List[Task]:
        """
        为多个客户端创建分发任务
        
        智能P2P策略：
        - 如果只有1个客户端：直接从服务器下载
        - 如果有多个客户端：第一个从服务器下载，其他等待P2P
        
        Args:
            db: 数据库会话
            file_id: 文件ID
            client_ids: 目标客户端ID列表
            
        Returns:
            List[Task]: 创建的任务列表
        """
        tasks = []
        
        # 获取文件信息
        file = await FileService.get_file_by_id(db, file_id)
        if not file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在"
            )
        
        # 查找已经有这个文件的在线客户端（通过已完成的任务）
        existing_peers = await TaskService.get_clients_with_file(db, file_id)
        
        for i, client_id in enumerate(client_ids):
            try:
                task = await TaskService.create_task(db, file_id, client_id)
                tasks.append(task)
            except HTTPException as e:
                log_warning(f"创建任务失败 (客户端 {client_id}): {e.detail}")
                continue
        
        return tasks
    
    @staticmethod
    async def get_clients_with_file(db: AsyncSession, file_id: str) -> List[dict]:
        """
        获取已经拥有指定文件的在线客户端列表
        
        通过查询已完成的任务来确定哪些客户端有这个文件
        
        Args:
            db: 数据库会话
            file_id: 文件ID
            
        Returns:
            List[dict]: 拥有文件的客户端信息列表
        """
        # 查询已完成该文件下载的客户端
        result = await db.execute(
            select(Task).where(
                Task.file_id == file_id,
                Task.status == TaskStatus.COMPLETED
            )
        )
        completed_tasks = result.scalars().all()
        
        peers = []
        for task in completed_tasks:
            # 检查客户端是否在线
            if ws_manager.is_connected(task.client_id):
                # 获取客户端信息
                client_result = await db.execute(
                    select(Client).where(Client.id == task.client_id)
                )
                client = client_result.scalar_one_or_none()
                
                if client and client.ip_address:
                    p2p_port = ws_manager.get_client_p2p_port(task.client_id)
                    peers.append({
                        "client_id": task.client_id,
                        "name": client.name,
                        "ip": client.ip_address,
                        "port": p2p_port
                    })
        
        return peers
    
    @staticmethod
    async def create_tasks_for_group(
        db: AsyncSession,
        file_id: str,
        group_id: str
    ) -> List[Task]:
        """
        为指定分组的所有客户端创建分发任务
        
        Args:
            db: 数据库会话
            file_id: 文件ID
            group_id: 分组ID
            
        Returns:
            List[Task]: 创建的任务列表
            
        Raises:
            HTTPException: 分组不存在
        """
        # 验证分组存在
        result = await db.execute(
            select(Group).where(Group.id == group_id)
        )
        group = result.scalar_one_or_none()
        
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分组不存在"
            )
        
        # 获取分组下所有客户端
        result = await db.execute(
            select(Client).where(Client.group_id == group_id)
        )
        clients = result.scalars().all()
        
        if not clients:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="分组中没有客户端"
            )
        
        # 创建任务
        client_ids = [client.id for client in clients]
        return await TaskService.create_tasks_for_clients(db, file_id, client_ids)
    
    @staticmethod
    async def push_task_to_client(db: AsyncSession, task: Task):
        """
        通过 WebSocket 向客户端推送任务
        
        包含P2P节点信息，让客户端可以选择从P2P下载
        
        Args:
            db: 数据库会话
            task: 任务对象
        """
        # 获取文件信息
        file = await FileService.get_file_by_id(db, task.file_id)
        if not file:
            log_error(f"推送任务失败，文件不存在: {task.file_id}")
            return
        
        # 获取已有该文件的P2P节点
        p2p_peers = await TaskService.get_clients_with_file(db, task.file_id)
        # 排除自己
        p2p_peers = [p for p in p2p_peers if p['client_id'] != task.client_id]
        
        # 获取同批次任务的客户端数量（用于智能下载策略）
        batch_clients = await TaskService.get_pending_clients_for_file(db, task.file_id)
        batch_size = len(batch_clients)
        
        # 构建任务消息
        total_chunks = FileService.get_chunk_count(file.file_size)
        message = WSTaskMessage(
            task_id=task.id,
            file_id=file.id,
            filename=file.filename,
            file_size=file.file_size,
            chunk_size=settings.CHUNK_SIZE,
            total_chunks=total_chunks,
            sha256=file.sha256
        )
        
        # 添加P2P信息到消息
        message_dict = message.model_dump()
        message_dict['p2p_peers'] = p2p_peers
        message_dict['batch_size'] = batch_size
        message_dict['is_first_in_batch'] = len(p2p_peers) == 0 and batch_size > 1
        
        # 推送到客户端
        success = await ws_manager.send_to_client(
            task.client_id,
            message_dict
        )
        
        if success:
            log_info(f"任务已推送到客户端: {task.client_id}, 任务: {task.id}, P2P节点数: {len(p2p_peers)}")
        else:
            log_warning(f"推送任务失败，客户端不在线: {task.client_id}")
    
    @staticmethod
    async def get_pending_clients_for_file(db: AsyncSession, file_id: str) -> List[str]:
        """
        获取正在等待下载指定文件的客户端列表
        
        Args:
            db: 数据库会话
            file_id: 文件ID
            
        Returns:
            List[str]: 客户端ID列表
        """
        result = await db.execute(
            select(Task.client_id).where(
                Task.file_id == file_id,
                Task.status.in_([TaskStatus.PENDING, TaskStatus.DOWNLOADING])
            )
        )
        return [row[0] for row in result.all()]
    
    @staticmethod
    async def update_task_status(
        db: AsyncSession,
        task_id: str,
        status: TaskStatus,
        progress: int = 0,
        error_message: str = None
    ) -> Optional[Task]:
        """
        更新任务状态
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            status: 新状态
            progress: 进度
            error_message: 错误信息
            
        Returns:
            Task: 更新后的任务对象
        """
        result = await db.execute(
            select(Task).where(Task.id == task_id)
        )
        task = result.scalar_one_or_none()
        
        if not task:
            return None
        
        task.status = status
        task.progress = progress
        
        if status == TaskStatus.DOWNLOADING and not task.started_at:
            task.started_at = datetime.utcnow()
        
        if status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
            task.completed_at = datetime.utcnow()
        
        if error_message:
            task.error_message = error_message
        
        await db.flush()
        await db.refresh(task)
        
        log_info(f"任务状态更新: {task_id}, 状态: {status}, 进度: {progress}%")
        
        # 如果任务完成，通知其他等待的客户端有新的P2P节点
        if status == TaskStatus.COMPLETED:
            await TaskService.notify_p2p_available(db, task)
        
        return task
    
    @staticmethod
    async def notify_p2p_available(db: AsyncSession, completed_task: Task):
        """
        通知其他等待的客户端有新的P2P节点可用
        
        Args:
            db: 数据库会话
            completed_task: 已完成的任务
        """
        # 获取正在等待下载同一文件的客户端
        pending_clients = await TaskService.get_pending_clients_for_file(
            db, completed_task.file_id
        )
        
        if not pending_clients:
            return
        
        # 获取完成任务的客户端信息
        client_result = await db.execute(
            select(Client).where(Client.id == completed_task.client_id)
        )
        client = client_result.scalar_one_or_none()
        
        if not client or not client.ip_address:
            return
        
        p2p_port = ws_manager.get_client_p2p_port(completed_task.client_id)
        
        # 获取文件信息
        file = await FileService.get_file_by_id(db, completed_task.file_id)
        if not file:
            return
        
        # 构建P2P节点可用通知
        message = {
            "type": "p2p_available",
            "file_hash": file.sha256,
            "file_id": file.id,
            "peer": {
                "client_id": completed_task.client_id,
                "name": client.name,
                "ip": client.ip_address,
                "port": p2p_port
            }
        }
        
        # 通知所有等待的客户端
        for client_id in pending_clients:
            if client_id != completed_task.client_id:
                await ws_manager.send_to_client(client_id, message)
                log_info(f"通知客户端 {client_id} 有新的P2P节点可用: {completed_task.client_id}")
    
    @staticmethod
    async def get_task_by_id(db: AsyncSession, task_id: str) -> Optional[Task]:
        """
        根据ID获取任务
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Task: 任务对象
        """
        result = await db.execute(
            select(Task).where(Task.id == task_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_tasks(
        db: AsyncSession,
        client_id: str = None,
        status: TaskStatus = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Task]:
        """
        获取任务列表
        
        Args:
            db: 数据库会话
            client_id: 过滤客户端ID
            status: 过滤状态
            skip: 跳过数量
            limit: 返回数量
            
        Returns:
            List[Task]: 任务列表
        """
        query = select(Task)
        
        if client_id:
            query = query.where(Task.client_id == client_id)
        
        if status:
            query = query.where(Task.status == status)
        
        query = query.order_by(Task.created_at.desc()).offset(skip).limit(limit)
        
        result = await db.execute(query)
        return list(result.scalars().all())
    
    @staticmethod
    async def get_pending_tasks_for_client(
        db: AsyncSession,
        client_id: str
    ) -> List[Task]:
        """
        获取客户端的待处理任务
        
        Args:
            db: 数据库会话
            client_id: 客户端ID
            
        Returns:
            List[Task]: 待处理任务列表
        """
        result = await db.execute(
            select(Task).where(
                Task.client_id == client_id,
                Task.status == TaskStatus.PENDING
            ).order_by(Task.created_at)
        )
        return list(result.scalars().all())
    
    @staticmethod
    async def retry_failed_task(db: AsyncSession, task_id: str) -> Optional[Task]:
        """
        重试失败的任务
        
        Args:
            db: 数据库会话
            task_id: 任务ID
            
        Returns:
            Task: 更新后的任务对象
            
        Raises:
            HTTPException: 任务不存在或无法重试
        """
        task = await TaskService.get_task_by_id(db, task_id)
        
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="任务不存在"
            )
        
        if not task.can_retry():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="已达到最大重试次数"
            )
        
        # 重置任务状态
        task.increment_retry()
        task.progress = 0
        task.started_at = None
        task.completed_at = None
        
        await db.flush()
        await db.refresh(task)
        
        # 推送到客户端
        await TaskService.push_task_to_client(db, task)
        
        log_info(f"任务重试: {task_id}, 重试次数: {task.retry_count}")
        return task

