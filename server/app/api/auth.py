# -*- coding: utf-8 -*-
"""
认证 API 路由

处理用户登录、注册、令牌管理
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.user import (
    UserCreate, UserLogin, UserResponse, UserUpdate, TokenResponse
)
from app.services.auth_service import AuthService
from app.middlewares.auth import get_current_user, require_admin
from app.models.user import User
from app.config import settings

router = APIRouter()


@router.post("/login", response_model=TokenResponse, summary="用户登录")
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """
    用户登录接口
    
    验证用户名和密码，返回 JWT 令牌
    
    - **username**: 用户名
    - **password**: 密码
    """
    # 验证用户凭据
    user = await AuthService.authenticate_user(
        db, credentials.username, credentials.password
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 生成访问令牌
    access_token = AuthService.create_access_token(
        data={"sub": user.id, "username": user.username, "role": user.role.value}
    )
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.JWT_EXPIRE_HOURS * 3600,
        user=UserResponse.model_validate(user)
    )


@router.post("/register", response_model=UserResponse, summary="用户注册")
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    用户注册接口（仅管理员可用）
    
    创建新用户账户
    
    - **username**: 用户名（3-50字符）
    - **password**: 密码（至少6字符）
    - **role**: 用户角色（admin/user）
    """
    user = await AuthService.create_user(
        db,
        username=user_data.username,
        password=user_data.password,
        role=user_data.role
    )
    
    return UserResponse.model_validate(user)


@router.get("/me", response_model=UserResponse, summary="获取当前用户信息")
async def get_me(
    current_user: User = Depends(get_current_user)
):
    """
    获取当前登录用户的信息
    """
    return UserResponse.model_validate(current_user)


@router.put("/me", response_model=UserResponse, summary="更新当前用户信息")
async def update_me(
    user_data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    更新当前用户的信息
    
    - **username**: 新用户名（可选）
    - **password**: 新密码（可选）
    """
    from app.utils.hash import hash_password
    
    if user_data.username:
        current_user.username = user_data.username
    
    if user_data.password:
        current_user.password_hash = hash_password(user_data.password)
    
    # 普通用户不能修改自己的角色
    # 只有管理员可以修改角色
    
    await db.flush()
    await db.refresh(current_user)
    
    return UserResponse.model_validate(current_user)

