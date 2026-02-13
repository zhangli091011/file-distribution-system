# -*- coding: utf-8 -*-
"""
日志工具模块

提供统一的日志记录功能
"""

import logging
import sys
from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.log import Log, LogLevel, LogSource

# 配置 Python 日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger("file-distribution")


async def create_log(
    db: AsyncSession,
    level: LogLevel,
    source: LogSource,
    message: str,
    details: Optional[str] = None,
    user_id: Optional[str] = None,
    client_id: Optional[str] = None,
    task_id: Optional[str] = None,
    ip_address: Optional[str] = None
) -> Log:
    """
    创建日志记录到数据库
    
    Args:
        db: 数据库会话
        level: 日志级别
        source: 日志来源
        message: 日志消息
        details: 详细信息
        user_id: 相关用户ID
        client_id: 相关客户端ID
        task_id: 相关任务ID
        ip_address: IP地址
        
    Returns:
        Log: 创建的日志对象
    """
    log = Log(
        level=level,
        source=source,
        message=message,
        details=details,
        user_id=user_id,
        client_id=client_id,
        task_id=task_id,
        ip_address=ip_address
    )
    
    db.add(log)
    await db.flush()
    
    return log


def log_info(message: str, **kwargs):
    """
    记录 INFO 级别日志（控制台）
    
    Args:
        message: 日志消息
        **kwargs: 额外的上下文信息
    """
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.info(message)


def log_warning(message: str, **kwargs):
    """
    记录 WARNING 级别日志（控制台）
    
    Args:
        message: 日志消息
        **kwargs: 额外的上下文信息
    """
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.warning(message)


def log_error(message: str, **kwargs):
    """
    记录 ERROR 级别日志（控制台）
    
    Args:
        message: 日志消息
        **kwargs: 额外的上下文信息
    """
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.error(message)


def log_debug(message: str, **kwargs):
    """
    记录 DEBUG 级别日志（控制台）
    
    Args:
        message: 日志消息
        **kwargs: 额外的上下文信息
    """
    if kwargs:
        message = f"{message} | {kwargs}"
    logger.debug(message)

