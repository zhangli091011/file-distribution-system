# -*- coding: utf-8 -*-
"""
任务管理 API 路由

处理文件分发任务的创建、查询、管理
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.task import (
    TaskCreate, TaskCreateByGroup, TaskResponse, TaskBatchResponse
)
from app.services.task_service import TaskService
from app.middlewares.auth import get_current_user
from app.models.user import User
from app.models.task import TaskStatus

router = APIRouter()


@router.post("/", response_model=TaskBatchResponse, summary="创建分发任务")
async def create_tasks(
    task_data: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    创建文件分发任务
    
    向指定的客户端列表分发文件
    
    - **file_id**: 要分发的文件ID
    - **client_ids**: 目标客户端ID列表
    """
    # 创建任务
    tasks = await TaskService.create_tasks_for_clients(
        db, task_data.file_id, task_data.client_ids
    )
    
    # 构建响应
    task_responses = []
    for task in tasks:
        response = TaskResponse(
            id=task.id,
            file_id=task.file_id,
            client_id=task.client_id,
            client_name=task.client.name if task.client else None,
            filename=task.file.filename if task.file else None,
            status=task.status,
            progress=task.progress,
            retry_count=task.retry_count,
            error_message=task.error_message,
            created_at=task.created_at,
            started_at=task.started_at,
            completed_at=task.completed_at
        )
        task_responses.append(response)
    
    return TaskBatchResponse(
        total=len(task_data.client_ids),
        success=len(tasks),
        failed=len(task_data.client_ids) - len(tasks),
        tasks=task_responses
    )


@router.post("/by-group", response_model=TaskBatchResponse, summary="按分组创建任务")
async def create_tasks_by_group(
    task_data: TaskCreateByGroup,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    按分组创建文件分发任务
    
    向指定分组的所有客户端分发文件
    
    - **file_id**: 要分发的文件ID
    - **group_id**: 目标分组ID
    """
    # 创建任务
    tasks = await TaskService.create_tasks_for_group(
        db, task_data.file_id, task_data.group_id
    )
    
    # 构建响应
    task_responses = []
    for task in tasks:
        response = TaskResponse(
            id=task.id,
            file_id=task.file_id,
            client_id=task.client_id,
            client_name=task.client.name if task.client else None,
            filename=task.file.filename if task.file else None,
            status=task.status,
            progress=task.progress,
            retry_count=task.retry_count,
            error_message=task.error_message,
            created_at=task.created_at,
            started_at=task.started_at,
            completed_at=task.completed_at
        )
        task_responses.append(response)
    
    return TaskBatchResponse(
        total=len(tasks),
        success=len(tasks),
        failed=0,
        tasks=task_responses
    )


@router.get("/", response_model=List[TaskResponse], summary="获取任务列表")
async def get_tasks(
    client_id: Optional[str] = Query(None, description="按客户端ID过滤"),
    status: Optional[TaskStatus] = Query(None, description="按状态过滤"),
    skip: int = Query(0, ge=0, description="跳过数量"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取任务列表
    
    支持按客户端和状态过滤
    """
    tasks = await TaskService.get_tasks(
        db, client_id=client_id, status=status, skip=skip, limit=limit
    )
    
    result = []
    for task in tasks:
        response = TaskResponse(
            id=task.id,
            file_id=task.file_id,
            client_id=task.client_id,
            client_name=task.client.name if task.client else None,
            filename=task.file.filename if task.file else None,
            status=task.status,
            progress=task.progress,
            retry_count=task.retry_count,
            error_message=task.error_message,
            created_at=task.created_at,
            started_at=task.started_at,
            completed_at=task.completed_at
        )
        result.append(response)
    
    return result


@router.get("/{task_id}", response_model=TaskResponse, summary="获取任务详情")
async def get_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取指定任务的详细信息
    
    - **task_id**: 任务ID
    """
    task = await TaskService.get_task_by_id(db, task_id)
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    return TaskResponse(
        id=task.id,
        file_id=task.file_id,
        client_id=task.client_id,
        client_name=task.client.name if task.client else None,
        filename=task.file.filename if task.file else None,
        status=task.status,
        progress=task.progress,
        retry_count=task.retry_count,
        error_message=task.error_message,
        created_at=task.created_at,
        started_at=task.started_at,
        completed_at=task.completed_at
    )


@router.post("/{task_id}/retry", response_model=TaskResponse, summary="重试任务")
async def retry_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    重试失败的任务
    
    重置任务状态并重新推送到客户端
    
    - **task_id**: 任务ID
    """
    task = await TaskService.retry_failed_task(db, task_id)
    
    return TaskResponse(
        id=task.id,
        file_id=task.file_id,
        client_id=task.client_id,
        client_name=task.client.name if task.client else None,
        filename=task.file.filename if task.file else None,
        status=task.status,
        progress=task.progress,
        retry_count=task.retry_count,
        error_message=task.error_message,
        created_at=task.created_at,
        started_at=task.started_at,
        completed_at=task.completed_at
    )


@router.delete("/{task_id}", summary="取消任务")
async def cancel_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    取消指定任务
    
    将任务状态设置为已取消
    
    - **task_id**: 任务ID
    """
    task = await TaskService.get_task_by_id(db, task_id)
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="任务不存在"
        )
    
    if task.status == TaskStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="任务已完成，无法取消"
        )
    
    task.status = TaskStatus.CANCELLED
    await db.flush()
    
    return {"message": "任务已取消"}

