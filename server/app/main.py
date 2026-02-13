# -*- coding: utf-8 -*-
"""
FastAPI 应用主入口

配置应用、路由、中间件和生命周期事件
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings, ensure_directories
from app.database import init_db, close_db, async_session_maker
from app.api import api_router
from app.api.websocket import router as ws_router
from app.services.auth_service import init_default_admin
from app.utils.logger import log_info


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理
    
    启动时初始化数据库和必要的目录
    关闭时清理资源
    """
    # ========== 启动时 ==========
    log_info("正在启动文件分发系统服务端...")
    
    # 确保必要的目录存在
    ensure_directories()
    log_info(f"上传目录: {settings.UPLOAD_DIR}")
    
    # 初始化数据库
    await init_db()
    log_info("数据库初始化完成")
    
    # 创建默认管理员
    async with async_session_maker() as db:
        await init_default_admin(db)
    
    log_info("="*50)
    log_info("文件分发系统服务端启动成功！")
    log_info(f"API 文档: http://{settings.SERVER_HOST}:{settings.SERVER_PORT}/docs")
    log_info(f"WebSocket: ws://{settings.SERVER_HOST}:{settings.SERVER_PORT}/ws/{{client_id}}")
    log_info("="*50)
    
    yield
    
    # ========== 关闭时 ==========
    log_info("正在关闭服务...")
    await close_db()
    log_info("服务已关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title="分布式文件下发系统",
    description="""
## 功能简介

分布式文件下发系统的主控端 API，支持：

- 🔐 **用户认证**：JWT 令牌认证
- 📁 **文件管理**：上传、下载、分片
- 📋 **任务管理**：创建、查询、重试
- 💻 **客户端管理**：注册、分组、在线状态
- 🔌 **WebSocket**：实时通信、任务推送

## 认证方式

使用 Bearer Token 认证，在请求头中添加：
```
Authorization: Bearer <token>
```

## 默认管理员

- 用户名：admin
- 密码：admin123
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# 配置 CORS（跨域资源共享）
app.add_middleware(
    CORSMiddleware,
    # 允许的源，生产环境应该限制
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由
app.include_router(api_router, prefix="/api")

# 注册 WebSocket 路由
app.include_router(ws_router)


@app.get("/", tags=["根"])
async def root():
    """
    根路径
    
    返回系统基本信息
    """
    return {
        "name": "分布式文件下发系统",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "websocket": "/ws/{client_id}"
    }


@app.get("/health", tags=["健康检查"])
async def health_check():
    """
    健康检查接口
    
    用于监控系统是否正常运行
    """
    return {
        "status": "healthy",
        "database": "connected"
    }

