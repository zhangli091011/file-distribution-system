# -*- coding: utf-8 -*-
"""
认证服务模块

处理用户认证、JWT令牌生成和验证
"""

from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.config import settings
from app.models.user import User, UserRole
from app.models.client import Client
from app.utils.hash import hash_password, verify_password
from app.utils.logger import log_info, log_warning


class AuthService:
    """
    认证服务类
    
    提供用户认证、JWT令牌管理功能
    """
    
    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """
        创建 JWT 访问令牌
        
        Args:
            data: 要编码到令牌中的数据
            expires_delta: 过期时间间隔
            
        Returns:
            str: JWT 令牌字符串
        """
        to_encode = data.copy()
        
        # 设置过期时间
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRE_HOURS)
        
        to_encode.update({"exp": expire})
        
        # 生成令牌
        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET,
            algorithm=settings.JWT_ALGORITHM
        )
        
        return encoded_jwt
    
    @staticmethod
    def decode_token(token: str) -> Optional[dict]:
        """
        解码 JWT 令牌
        
        Args:
            token: JWT 令牌字符串
            
        Returns:
            dict: 解码后的数据，失败返回 None
        """
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET,
                algorithms=[settings.JWT_ALGORITHM]
            )
            return payload
        except JWTError as e:
            log_warning(f"JWT 解码失败: {e}")
            return None
    
    @staticmethod
    async def authenticate_user(
        db: AsyncSession,
        username: str,
        password: str
    ) -> Optional[User]:
        """
        验证用户凭据
        
        Args:
            db: 数据库会话
            username: 用户名
            password: 密码
            
        Returns:
            User: 验证成功返回用户对象，失败返回 None
        """
        # 查询用户
        result = await db.execute(
            select(User).where(User.username == username)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            return None
        
        # 验证密码
        if not verify_password(password, user.password_hash):
            return None
        
        log_info(f"用户登录成功: {username}")
        return user
    
    @staticmethod
    async def create_user(
        db: AsyncSession,
        username: str,
        password: str,
        role: UserRole = UserRole.USER
    ) -> User:
        """
        创建新用户
        
        Args:
            db: 数据库会话
            username: 用户名
            password: 密码
            role: 用户角色
            
        Returns:
            User: 创建的用户对象
            
        Raises:
            HTTPException: 用户名已存在
        """
        # 检查用户名是否已存在
        result = await db.execute(
            select(User).where(User.username == username)
        )
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="用户名已存在"
            )
        
        # 创建用户
        user = User(
            username=username,
            password_hash=hash_password(password),
            role=role
        )
        
        db.add(user)
        await db.flush()
        await db.refresh(user)
        
        log_info(f"创建用户成功: {username}, 角色: {role}")
        return user
    
    @staticmethod
    async def get_user_by_id(db: AsyncSession, user_id: str) -> Optional[User]:
        """
        根据ID获取用户
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            
        Returns:
            User: 用户对象，不存在返回 None
        """
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def verify_client_token(db: AsyncSession, client_id: str, token: str) -> Optional[Client]:
        """
        验证客户端令牌
        
        Args:
            db: 数据库会话
            client_id: 客户端ID
            token: 客户端令牌
            
        Returns:
            Client: 验证成功返回客户端对象，失败返回 None
        """
        result = await db.execute(
            select(Client).where(
                Client.id == client_id,
                Client.token == token
            )
        )
        client = result.scalar_one_or_none()
        
        if client:
            log_info(f"客户端令牌验证成功: {client_id}")
        else:
            log_warning(f"客户端令牌验证失败: {client_id}")
        
        return client


async def init_default_admin(db: AsyncSession):
    """
    初始化默认管理员账户
    
    如果不存在管理员，则创建默认账户
    """
    # 检查是否已有管理员
    result = await db.execute(
        select(User).where(User.role == UserRole.ADMIN)
    )
    admin = result.scalar_one_or_none()
    
    if not admin:
        # 创建默认管理员
        admin = User(
            username="admin",
            password_hash=hash_password("admin123"),
            role=UserRole.ADMIN
        )
        db.add(admin)
        await db.commit()
        log_info("创建默认管理员账户: admin / admin123")
    else:
        log_info("管理员账户已存在")

