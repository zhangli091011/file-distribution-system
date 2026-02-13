# -*- coding: utf-8 -*-
"""
API 路由包
"""

from fastapi import APIRouter
from app.api import auth, files, tasks, clients, groups, websocket, updates

# 创建主路由
api_router = APIRouter()

# 注册子路由
api_router.include_router(auth.router, prefix="/auth", tags=["认证"])
api_router.include_router(files.router, prefix="/files", tags=["文件管理"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["任务管理"])
api_router.include_router(clients.router, prefix="/clients", tags=["客户端管理"])
api_router.include_router(groups.router, prefix="/groups", tags=["分组管理"])
api_router.include_router(updates.router, prefix="/updates", tags=["更新管理"])

