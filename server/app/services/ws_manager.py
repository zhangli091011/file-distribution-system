# -*- coding: utf-8 -*-
"""
WebSocket 连接管理器

管理客户端的 WebSocket 连接，提供消息发送功能
"""

import json
from typing import Dict, Optional
from datetime import datetime
from fastapi import WebSocket
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.utils.logger import log_info, log_warning, log_error


class WebSocketManager:
    """
    WebSocket 连接管理器
    
    管理所有客户端的 WebSocket 连接
    提供单播、组播、广播功能
    """
    
    def __init__(self):
        # 存储活跃连接：{client_id: WebSocket}
        self.active_connections: Dict[str, WebSocket] = {}
        # 存储客户端分组信息：{client_id: group_id}
        self.client_groups: Dict[str, str] = {}
        # 存储客户端P2P端口：{client_id: port}
        self.client_p2p_ports: Dict[str, int] = {}
    
    async def connect(self, websocket: WebSocket, client_id: str, group_id: str = None):
        """
        接受新的 WebSocket 连接
        
        Args:
            websocket: WebSocket 连接对象
            client_id: 客户端ID
            group_id: 分组ID
        """
        await websocket.accept()
        self.active_connections[client_id] = websocket
        
        if group_id:
            self.client_groups[client_id] = group_id
        
        log_info(f"WebSocket 连接建立: {client_id}")
    
    def disconnect(self, client_id: str):
        """
        断开 WebSocket 连接
        
        Args:
            client_id: 客户端ID
        """
        if client_id in self.active_connections:
            del self.active_connections[client_id]
        
        if client_id in self.client_groups:
            del self.client_groups[client_id]
        
        if client_id in self.client_p2p_ports:
            del self.client_p2p_ports[client_id]
        
        log_info(f"WebSocket 连接断开: {client_id}")
    
    def is_connected(self, client_id: str) -> bool:
        """
        检查客户端是否已连接
        
        Args:
            client_id: 客户端ID
            
        Returns:
            bool: 是否已连接
        """
        return client_id in self.active_connections
    
    def get_connected_clients(self) -> list[str]:
        """
        获取所有已连接的客户端ID列表
        
        Returns:
            list[str]: 客户端ID列表
        """
        return list(self.active_connections.keys())
    
    def get_connection_count(self) -> int:
        """
        获取当前连接数
        
        Returns:
            int: 连接数量
        """
        return len(self.active_connections)
    
    async def send_to_client(self, client_id: str, message: dict) -> bool:
        """
        向指定客户端发送消息
        
        Args:
            client_id: 客户端ID
            message: 消息内容（字典）
            
        Returns:
            bool: 是否发送成功
        """
        if client_id not in self.active_connections:
            log_warning(f"客户端不在线，无法发送消息: {client_id}")
            return False
        
        websocket = self.active_connections[client_id]
        
        try:
            await websocket.send_json(message)
            return True
        except Exception as e:
            log_error(f"发送消息失败: {client_id}, 错误: {e}")
            # 移除断开的连接
            self.disconnect(client_id)
            return False
    
    async def send_to_group(self, group_id: str, message: dict) -> int:
        """
        向指定分组的所有客户端发送消息
        
        Args:
            group_id: 分组ID
            message: 消息内容
            
        Returns:
            int: 成功发送的数量
        """
        success_count = 0
        
        # 找出属于该分组的客户端
        group_clients = [
            client_id for client_id, gid in self.client_groups.items()
            if gid == group_id
        ]
        
        for client_id in group_clients:
            if await self.send_to_client(client_id, message):
                success_count += 1
        
        log_info(f"组播消息发送完成: 分组 {group_id}, 成功 {success_count}/{len(group_clients)}")
        return success_count
    
    async def broadcast(self, message: dict) -> int:
        """
        广播消息到所有连接的客户端
        
        Args:
            message: 消息内容
            
        Returns:
            int: 成功发送的数量
        """
        success_count = 0
        client_ids = list(self.active_connections.keys())
        
        for client_id in client_ids:
            if await self.send_to_client(client_id, message):
                success_count += 1
        
        log_info(f"广播消息发送完成: 成功 {success_count}/{len(client_ids)}")
        return success_count
    
    async def send_heartbeat(self, client_id: str) -> bool:
        """
        向客户端发送心跳消息
        
        Args:
            client_id: 客户端ID
            
        Returns:
            bool: 是否发送成功
        """
        message = {
            "type": "heartbeat",
            "timestamp": int(datetime.utcnow().timestamp())
        }
        return await self.send_to_client(client_id, message)
    
    def set_client_p2p_port(self, client_id: str, port: int):
        """
        设置客户端的P2P端口
        
        Args:
            client_id: 客户端ID
            port: P2P端口
        """
        self.client_p2p_ports[client_id] = port
        log_info(f"设置客户端P2P端口: {client_id} -> {port}")
    
    def get_client_p2p_port(self, client_id: str) -> int:
        """
        获取客户端的P2P端口
        
        Args:
            client_id: 客户端ID
            
        Returns:
            int: P2P端口，默认9000
        """
        return self.client_p2p_ports.get(client_id, 9000)


# 创建全局 WebSocket 管理器实例
ws_manager = WebSocketManager()

