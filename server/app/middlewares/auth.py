# -*- coding: utf-8 -*-
"""
认证中间件模块

提供 JWT 认证和权限检查功能
"""

from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.user import User, UserRole
from app.models.client import Client
from app.services.auth_service import AuthService

# HTTP Bearer 认证方案
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    获取当前登录用户
    
    从 JWT 令牌中解析用户信息
    作为 FastAPI 的依赖项使用
    
    Args:
        credentials: HTTP Authorization 头中的令牌
        db: 数据库会话
        
    Returns:
        User: 当前用户对象
        
    Raises:
        HTTPException: 认证失败
    """
    # 认证失败异常
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # 解码令牌
    token = credentials.credentials
    payload = AuthService.decode_token(token)
    
    if payload is None:
        raise credentials_exception
    
    # 获取用户ID
    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception
    
    # 查询用户
    user = await AuthService.get_user_by_id(db, user_id)
    if user is None:
        raise credentials_exception
    
    return user


async def get_current_client(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Client:
    """
    获取当前客户端
    
    使用客户端token进行认证
    用于客户端API（如更新检查）
    
    Args:
        credentials: HTTP Authorization 头中的令牌
        db: 数据库会话
        
    Returns:
        Client: 当前客户端对象
        
    Raises:
        HTTPException: 认证失败
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的客户端认证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    token = credentials.credentials
    
    # 查询客户端（通过token）
    result = await db.execute(
        select(Client).where(Client.token == token)
    )
    client = result.scalar_one_or_none()
    
    if client is None:
        raise credentials_exception
    
    return client


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """
    获取当前登录用户（可选）
    
    如果没有提供令牌，返回 None 而不是抛出异常
    
    Args:
        credentials: HTTP Authorization 头中的令牌
        db: 数据库会话
        
    Returns:
        Optional[User]: 当前用户对象或 None
    """
    if credentials is None:
        return None
    
    try:
        return await get_current_user(credentials, db)
    except HTTPException:
        return None


async def require_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    要求管理员权限
    
    检查当前用户是否为管理员
    
    Args:
        current_user: 当前用户
        
    Returns:
        User: 当前用户（如果是管理员）
        
    Raises:
        HTTPException: 权限不足
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限"
        )
    
    return current_user

