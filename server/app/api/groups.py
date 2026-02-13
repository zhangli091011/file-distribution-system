# -*- coding: utf-8 -*-
"""
分组管理 API 路由

处理客户端分组的创建、查询、管理
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.schemas.group import GroupCreate, GroupResponse, GroupUpdate
from app.middlewares.auth import get_current_user, require_admin
from app.models.user import User
from app.models.group import Group
from app.models.client import Client

router = APIRouter()


@router.post("/", response_model=GroupResponse, summary="创建分组")
async def create_group(
    group_data: GroupCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    创建新分组（仅管理员可用）
    
    - **name**: 分组名称
    - **description**: 分组描述（可选）
    """
    # 检查分组名是否已存在
    result = await db.execute(
        select(Group).where(Group.name == group_data.name)
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="分组名称已存在"
        )
    
    # 创建分组
    group = Group(
        name=group_data.name,
        description=group_data.description
    )
    
    db.add(group)
    await db.flush()
    await db.refresh(group)
    
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        created_at=group.created_at,
        client_count=0
    )


@router.get("/", response_model=List[GroupResponse], summary="获取分组列表")
async def get_groups(
    skip: int = Query(0, ge=0, description="跳过数量"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取所有分组列表
    
    包含每个分组的客户端数量
    """
    # 查询分组及客户端数量
    result = await db.execute(
        select(Group)
        .order_by(Group.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    groups = result.scalars().all()
    
    response_list = []
    for group in groups:
        # 获取客户端数量
        count_result = await db.execute(
            select(func.count(Client.id)).where(Client.group_id == group.id)
        )
        client_count = count_result.scalar() or 0
        
        response = GroupResponse(
            id=group.id,
            name=group.name,
            description=group.description,
            created_at=group.created_at,
            client_count=client_count
        )
        response_list.append(response)
    
    return response_list


@router.get("/{group_id}", response_model=GroupResponse, summary="获取分组详情")
async def get_group(
    group_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取指定分组的详细信息
    
    - **group_id**: 分组ID
    """
    result = await db.execute(
        select(Group).where(Group.id == group_id)
    )
    group = result.scalar_one_or_none()
    
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分组不存在"
        )
    
    # 获取客户端数量
    count_result = await db.execute(
        select(func.count(Client.id)).where(Client.group_id == group.id)
    )
    client_count = count_result.scalar() or 0
    
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        created_at=group.created_at,
        client_count=client_count
    )


@router.put("/{group_id}", response_model=GroupResponse, summary="更新分组信息")
async def update_group(
    group_id: str,
    group_data: GroupUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    更新分组信息（仅管理员可用）
    
    - **group_id**: 分组ID
    - **name**: 新名称（可选）
    - **description**: 新描述（可选）
    """
    result = await db.execute(
        select(Group).where(Group.id == group_id)
    )
    group = result.scalar_one_or_none()
    
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分组不存在"
        )
    
    # 检查新名称是否与其他分组冲突
    if group_data.name and group_data.name != group.name:
        result = await db.execute(
            select(Group).where(Group.name == group_data.name)
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="分组名称已存在"
            )
        
        group.name = group_data.name
    
    if group_data.description is not None:
        group.description = group_data.description
    
    await db.flush()
    await db.refresh(group)
    
    # 获取客户端数量
    count_result = await db.execute(
        select(func.count(Client.id)).where(Client.group_id == group.id)
    )
    client_count = count_result.scalar() or 0
    
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        created_at=group.created_at,
        client_count=client_count
    )


@router.delete("/{group_id}", summary="删除分组")
async def delete_group(
    group_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    删除分组（仅管理员可用）
    
    删除分组不会删除分组下的客户端，只是将客户端的分组设为空
    
    - **group_id**: 分组ID
    """
    result = await db.execute(
        select(Group).where(Group.id == group_id)
    )
    group = result.scalar_one_or_none()
    
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分组不存在"
        )
    
    # 将分组下的客户端的分组设为空
    await db.execute(
        Client.__table__.update()
        .where(Client.group_id == group_id)
        .values(group_id=None)
    )
    
    await db.delete(group)
    await db.flush()
    
    return {"message": "分组已删除"}

