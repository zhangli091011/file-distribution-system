# -*- coding: utf-8 -*-
"""
数据库连接管理模块

使用 SQLAlchemy 2.0 异步模式
支持 SQLite 和其他数据库
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import settings


# 创建异步数据库引擎
# echo=True 会打印SQL语句，生产环境建议设为False
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    # SQLite 特殊配置
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

# 创建异步会话工厂
# expire_on_commit=False 避免提交后对象过期
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


class Base(DeclarativeBase):
    """
    SQLAlchemy 模型基类
    
    所有数据模型都应该继承此类
    """
    pass


async def get_db() -> AsyncSession:
    """
    获取数据库会话的依赖函数
    
    用于 FastAPI 的依赖注入系统
    使用 async with 确保会话正确关闭
    
    Yields:
        AsyncSession: 数据库会话对象
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """
    初始化数据库
    
    创建所有表结构
    注意：需要先导入所有模型
    """
    async with engine.begin() as conn:
        # 导入所有模型以注册到 Base.metadata
        from app.models import user, client, task, log, file, group
        # 创建所有表
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """
    关闭数据库连接
    
    应用关闭时调用
    """
    await engine.dispose()

