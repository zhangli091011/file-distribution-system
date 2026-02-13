# -*- coding: utf-8 -*-
"""
客户端管理 API 路由

处理客户端的注册、查询、管理
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.schemas.client import (
    ClientCreate, ClientResponse, ClientListResponse, ClientUpdate
)
from app.middlewares.auth import get_current_user, require_admin
from app.models.user import User
from app.models.client import Client
from app.models.group import Group
from app.services.ws_manager import ws_manager

router = APIRouter()


@router.post("/", response_model=ClientResponse, summary="注册客户端")
async def create_client(
    client_data: ClientCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    注册新客户端（仅管理员可用）
    
    创建客户端并生成认证令牌
    
    - **name**: 客户端名称
    - **group_id**: 所属分组ID（可选）
    """
    # 如果指定了分组，验证分组存在
    group_name = None
    if client_data.group_id:
        result = await db.execute(
            select(Group).where(Group.id == client_data.group_id)
        )
        group = result.scalar_one_or_none()
        
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="分组不存在"
            )
        group_name = group.name
    
    # 创建客户端
    client = Client(
        name=client_data.name,
        group_id=client_data.group_id
    )
    
    db.add(client)
    await db.flush()
    await db.refresh(client)
    
    return ClientResponse(
        id=client.id,
        name=client.name,
        group_id=client.group_id,
        token=client.token,
        is_online=client.is_online,
        last_seen=client.last_seen,
        ip_address=client.ip_address,
        created_at=client.created_at,
        group_name=group_name
    )


@router.get("/", response_model=List[ClientListResponse], summary="获取客户端列表")
async def get_clients(
    group_id: Optional[str] = Query(None, description="按分组ID过滤"),
    is_online: Optional[bool] = Query(None, description="按在线状态过滤"),
    skip: int = Query(0, ge=0, description="跳过数量"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取客户端列表
    
    支持按分组和在线状态过滤
    """
    query = select(Client)
    
    if group_id:
        query = query.where(Client.group_id == group_id)
    
    if is_online is not None:
        query = query.where(Client.is_online == is_online)
    
    query = query.order_by(Client.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    clients = result.scalars().all()
    
    response_list = []
    for client in clients:
        response = ClientListResponse(
            id=client.id,
            name=client.name,
            group_id=client.group_id,
            is_online=client.is_online,
            last_seen=client.last_seen,
            ip_address=client.ip_address,
            created_at=client.created_at,
            group_name=client.group.name if client.group else None
        )
        response_list.append(response)
    
    return response_list


@router.get("/online", summary="获取在线客户端统计")
async def get_online_stats(
    current_user: User = Depends(get_current_user)
):
    """
    获取在线客户端统计信息
    """
    connected_clients = ws_manager.get_connected_clients()
    
    return {
        "online_count": len(connected_clients),
        "client_ids": connected_clients
    }


@router.post("/broadcast", summary="广播消息到所有在线客户端")
async def broadcast_message(
    message: dict,
    current_user: User = Depends(require_admin)
):
    """
    广播消息到所有在线客户端（仅管理员可用）
    
    通过WebSocket广播消息到所有在线的客户端
    
    - **message**: 消息内容（JSON对象）
    
    支持的消息类型：
    - update_notification: 更新通知
    - config_update: 配置更新
    - peer_list: P2P节点列表
    - 自定义消息类型
    """
    # 广播消息
    sent_count = await ws_manager.broadcast(message)
    
    return {
        "status": "broadcasted",
        "sent_count": sent_count,
        "message_type": message.get("type", "unknown")
    }


@router.get("/p2p/peers", summary="获取P2P节点列表")
async def get_p2p_peers(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取所有在线客户端的P2P节点信息
    
    返回所有在线客户端的IP和P2P端口，用于P2P文件分发
    """
    # 获取所有在线客户端
    connected_client_ids = ws_manager.get_connected_clients()
    
    if not connected_client_ids:
        return {
            "peers": [],
            "total": 0
        }
    
    # 查询客户端信息
    result = await db.execute(
        select(Client).where(Client.id.in_(connected_client_ids))
    )
    clients = result.scalars().all()
    
    # 构建P2P节点列表
    peers = []
    for client in clients:
        if client.ip_address:
            peers.append({
                "client_id": client.id,
                "name": client.name,
                "ip": client.ip_address,
                "port": 9000  # 默认P2P端口，可以从客户端配置中获取
            })
    
    return {
        "peers": peers,
        "total": len(peers)
    }


@router.get("/{client_id}", response_model=ClientResponse, summary="获取客户端详情")
async def get_client(
    client_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    获取指定客户端的详细信息（包含令牌，仅管理员可用）
    
    - **client_id**: 客户端ID
    """
    result = await db.execute(
        select(Client).where(Client.id == client_id)
    )
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="客户端不存在"
        )
    
    return ClientResponse(
        id=client.id,
        name=client.name,
        group_id=client.group_id,
        token=client.token,
        is_online=client.is_online,
        last_seen=client.last_seen,
        ip_address=client.ip_address,
        created_at=client.created_at,
        group_name=client.group.name if client.group else None
    )


@router.put("/{client_id}", response_model=ClientListResponse, summary="更新客户端信息")
async def update_client(
    client_id: str,
    client_data: ClientUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    更新客户端信息（仅管理员可用）
    
    - **client_id**: 客户端ID
    - **name**: 新名称（可选）
    - **group_id**: 新分组ID（可选）
    """
    result = await db.execute(
        select(Client).where(Client.id == client_id)
    )
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="客户端不存在"
        )
    
    # 更新字段
    if client_data.name:
        client.name = client_data.name
    
    if client_data.group_id is not None:
        # 验证分组存在
        if client_data.group_id:
            result = await db.execute(
                select(Group).where(Group.id == client_data.group_id)
            )
            group = result.scalar_one_or_none()
            
            if not group:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="分组不存在"
                )
        
        client.group_id = client_data.group_id if client_data.group_id else None
    
    await db.flush()
    await db.refresh(client)
    
    return ClientListResponse(
        id=client.id,
        name=client.name,
        group_id=client.group_id,
        is_online=client.is_online,
        last_seen=client.last_seen,
        ip_address=client.ip_address,
        created_at=client.created_at,
        group_name=client.group.name if client.group else None
    )


@router.delete("/{client_id}", summary="删除客户端")
async def delete_client(
    client_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    删除客户端（仅管理员可用）
    
    - **client_id**: 客户端ID
    """
    result = await db.execute(
        select(Client).where(Client.id == client_id)
    )
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="客户端不存在"
        )
    
    # 断开 WebSocket 连接
    if ws_manager.is_connected(client_id):
        ws_manager.disconnect(client_id)
    
    await db.delete(client)
    await db.flush()
    
    return {"message": "客户端已删除"}


@router.post("/{client_id}/regenerate-token", response_model=ClientResponse, summary="重新生成令牌")
async def regenerate_token(
    client_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    重新生成客户端令牌（仅管理员可用）
    
    生成新的认证令牌，旧令牌将失效
    
    - **client_id**: 客户端ID
    """
    import secrets
    
    result = await db.execute(
        select(Client).where(Client.id == client_id)
    )
    client = result.scalar_one_or_none()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="客户端不存在"
        )
    
    # 生成新令牌
    client.token = secrets.token_hex(32)
    
    # 断开现有连接
    if ws_manager.is_connected(client_id):
        ws_manager.disconnect(client_id)
    
    await db.flush()
    await db.refresh(client)
    
    return ClientResponse(
        id=client.id,
        name=client.name,
        group_id=client.group_id,
        token=client.token,
        is_online=client.is_online,
        last_seen=client.last_seen,
        ip_address=client.ip_address,
        created_at=client.created_at,
        group_name=client.group.name if client.group else None
    )


@router.post("/{client_id}/message", summary="发送消息到客户端")
async def send_message_to_client(
    client_id: str,
    message: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    发送消息到指定客户端（仅管理员可用）
    
    通过WebSocket发送消息到在线的客户端
    
    - **client_id**: 客户端ID
    - **message**: 消息内容（JSON对象）
    
    支持的消息类型：
    - update_notification: 更新通知
    - config_update: 配置更新
    - peer_list: P2P节点列表
    - 自定义消息类型
    """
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
    
    # 检查客户端是否在线
    if not ws_manager.is_connected(client_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="客户端不在线"
        )
    
    # 发送消息
    success = await ws_manager.send_to_client(client_id, message)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="消息发送失败"
        )
    
    return {
        "status": "sent",
        "client_id": client_id,
        "message_type": message.get("type", "unknown")
    }
