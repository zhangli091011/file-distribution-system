# -*- coding: utf-8 -*-
"""
WebSocket 路由模块

处理客户端的 WebSocket 连接和消息
"""

import json
from datetime import datetime
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import async_session_maker
from app.services.ws_manager import ws_manager
from app.services.task_service import TaskService
from app.services.auth_service import AuthService
from app.models.client import Client
from app.models.task import TaskStatus
from app.utils.logger import log_info, log_warning, log_error

router = APIRouter()


@router.websocket("/ws/{client_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    client_id: str,
    token: str = Query(..., description="客户端认证令牌")
):
    """
    WebSocket 连接端点
    
    客户端连接后会自动接收任务推送，并上报任务状态
    
    - **client_id**: 客户端ID
    - **token**: 认证令牌（Query参数）
    
    消息协议：
    - 服务端 -> 客户端：任务消息 {"type": "task", ...}
    - 客户端 -> 服务端：状态消息 {"type": "status", ...}
    - 双向：心跳消息 {"type": "heartbeat", ...}
    """
    # 使用独立的数据库会话
    async with async_session_maker() as db:
        # 验证客户端令牌
        client = await AuthService.verify_client_token(db, client_id, token)
        
        if not client:
            await websocket.close(code=4001, reason="认证失败")
            return
        
        # 获取客户端IP
        client_ip = websocket.client.host if websocket.client else None
        
        # 更新客户端在线状态
        client.update_online_status(True, client_ip)
        await db.commit()
        
        # 建立 WebSocket 连接
        await ws_manager.connect(websocket, client_id, client.group_id)
        
        log_info(f"客户端连接成功: {client_id} ({client.name}), IP: {client_ip}")
        
        try:
            # 发送待处理的任务
            await send_pending_tasks(db, client_id)
            
            # 消息处理循环
            while True:
                # 接收消息
                data = await websocket.receive_text()
                
                try:
                    message = json.loads(data)
                    await handle_client_message(db, client_id, message)
                except json.JSONDecodeError:
                    log_warning(f"无效的 JSON 消息: {data}")
                except Exception as e:
                    log_error(f"处理消息失败: {e}")
                    
        except WebSocketDisconnect:
            log_info(f"客户端断开连接: {client_id}")
        except Exception as e:
            log_error(f"WebSocket 错误: {client_id}, {e}")
        finally:
            # 清理连接
            ws_manager.disconnect(client_id)
            
            # 更新客户端离线状态（使用新会话）
            async with async_session_maker() as new_db:
                result = await new_db.execute(
                    select(Client).where(Client.id == client_id)
                )
                client = result.scalar_one_or_none()
                if client:
                    client.update_online_status(False)
                    await new_db.commit()


async def send_pending_tasks(db: AsyncSession, client_id: str):
    """
    发送客户端的待处理任务
    
    当客户端连接或重连时调用
    
    Args:
        db: 数据库会话
        client_id: 客户端ID
    """
    # 获取待处理任务
    tasks = await TaskService.get_pending_tasks_for_client(db, client_id)
    
    log_info(f"发送待处理任务: 客户端 {client_id}, 数量 {len(tasks)}")
    
    # 推送每个任务
    for task in tasks:
        await TaskService.push_task_to_client(db, task)


async def handle_client_message(db: AsyncSession, client_id: str, message: dict):
    """
    处理客户端发送的消息
    
    Args:
        db: 数据库会话
        client_id: 客户端ID
        message: 消息内容
    """
    msg_type = message.get("type")
    
    if msg_type == "status":
        # 任务状态更新
        await handle_status_message(db, client_id, message)
    
    elif msg_type == "heartbeat":
        # 心跳消息，回复心跳
        await ws_manager.send_heartbeat(client_id)
    
    elif msg_type == "ping":
        # Ping 消息，回复 Pong
        await ws_manager.send_to_client(client_id, {"type": "pong"})
    
    elif msg_type == "p2p_info":
        # P2P信息上报
        await handle_p2p_info(db, client_id, message)
    
    else:
        log_warning(f"未知消息类型: {msg_type}, 客户端: {client_id}")


async def handle_status_message(db: AsyncSession, client_id: str, message: dict):
    """
    处理任务状态更新消息
    
    Args:
        db: 数据库会话
        client_id: 客户端ID
        message: 状态消息
    """
    task_id = message.get("task_id")
    status_str = message.get("status")
    progress = message.get("progress", 0)
    error_message = message.get("message")
    
    if not task_id or not status_str:
        log_warning(f"无效的状态消息: {message}")
        return
    
    # 转换状态
    try:
        status = TaskStatus(status_str)
    except ValueError:
        log_warning(f"无效的任务状态: {status_str}")
        return
    
    # 更新任务状态
    task = await TaskService.update_task_status(
        db, task_id, status, progress, error_message
    )
    
    if task:
        await db.commit()
        log_info(f"任务状态已更新: {task_id}, 状态: {status}, 进度: {progress}%")
    else:
        log_warning(f"任务不存在: {task_id}")


async def handle_p2p_info(db: AsyncSession, client_id: str, message: dict):
    """
    处理P2P信息上报消息
    
    客户端上报其P2P端口信息，服务器存储并推送节点列表
    
    Args:
        db: 数据库会话
        client_id: 客户端ID
        message: P2P信息消息
    """
    p2p_port = message.get("port", 9000)
    
    # 存储P2P端口信息到WebSocket管理器
    ws_manager.set_client_p2p_port(client_id, p2p_port)
    
    log_info(f"客户端P2P信息已更新: {client_id}, 端口: {p2p_port}")
    
    # 推送P2P节点列表给该客户端
    await push_peer_list_to_client(db, client_id)


async def push_peer_list_to_client(db: AsyncSession, client_id: str):
    """
    推送P2P节点列表给指定客户端
    
    Args:
        db: 数据库会话
        client_id: 客户端ID
    """
    # 获取所有在线客户端
    connected_client_ids = ws_manager.get_connected_clients()
    
    if not connected_client_ids:
        return
    
    # 查询客户端信息
    result = await db.execute(
        select(Client).where(Client.id.in_(connected_client_ids))
    )
    clients = result.scalars().all()
    
    # 构建P2P节点列表（排除自己）
    peers = []
    for client in clients:
        if client.id != client_id and client.ip_address:
            p2p_port = ws_manager.get_client_p2p_port(client.id)
            peers.append({
                "client_id": client.id,
                "name": client.name,
                "ip": client.ip_address,
                "port": p2p_port
            })
    
    # 发送节点列表
    if peers:
        message = {
            "type": "peer_list",
            "peers": peers
        }
        await ws_manager.send_to_client(client_id, message)
        log_info(f"已推送P2P节点列表给客户端: {client_id}, 节点数: {len(peers)}")

