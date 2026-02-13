# -*- coding: utf-8 -*-
"""
更新管理 API 路由

处理客户端更新包的下载和配置同步
"""

import json
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middlewares.auth import get_current_client, get_current_user
from app.models.client import Client
from app.models.user import User

router = APIRouter()

# 更新包存储目录
UPDATES_DIR = Path("updates")
UPDATES_DIR.mkdir(exist_ok=True)


@router.get("/check", summary="检查更新")
async def check_update(
    client_id: str = Query(..., description="客户端ID"),
    current_version: str = Query(..., description="当前版本号"),
    current_client: Client = Depends(get_current_client)
):
    """
    检查是否有可用更新
    
    客户端通过此接口检查是否有新版本
    
    - **client_id**: 客户端ID
    - **current_version**: 当前版本号
    """
    # 验证客户端ID
    if str(current_client.id) != client_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="客户端ID不匹配"
        )
    
    # 读取更新元数据
    metadata_file = UPDATES_DIR / "metadata.json"
    
    if not metadata_file.exists():
        return {
            "has_update": False,
            "message": "没有可用的更新"
        }
    
    import json
    with open(metadata_file, 'r', encoding='utf-8') as f:
        metadata = json.load(f)
    
    # 获取最新版本
    updates = metadata.get("updates", [])
    if not updates:
        return {
            "has_update": False,
            "message": "没有可用的更新"
        }
    
    latest_update = updates[-1]
    latest_version = latest_update["version"]
    
    # 比较版本号（简单字符串比较，实际应该使用版本号比较库）
    if latest_version > current_version:
        return {
            "has_update": True,
            "version": latest_version,
            "download_url": latest_update["download_url"],
            "sha256": latest_update["sha256"],
            "size": latest_update["size"],
            "changelog": latest_update.get("changelog", ""),
            "force_update": latest_update.get("force_update", False)
        }
    
    return {
        "has_update": False,
        "message": "当前已是最新版本"
    }


@router.get("/config", summary="获取客户端配置")
async def get_client_config(
    client_id: str = Query(..., description="客户端ID"),
    db: AsyncSession = Depends(get_db),
    current_client: Client = Depends(get_current_client)
):
    """
    获取客户端配置
    
    客户端通过此接口获取最新配置
    
    - **client_id**: 客户端ID
    """
    # 验证客户端ID
    if str(current_client.id) != client_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="客户端ID不匹配"
        )
    
    # 这里可以从数据库或配置文件中读取客户端特定的配置
    # 目前返回默认配置
    
    default_config = {
        "P2P_ENABLED": True,
        "P2P_PORT": 9000,
        "P2P_CHUNK_SIZE": 1048576,
        "P2P_PRIORITY": True,
        "MAX_RETRIES": 3,
        "RETRY_DELAY": 5,
        "CONCURRENT_DOWNLOADS": 3,
        "AUTO_UPDATE_ENABLED": True,
        "UPDATE_CHECK_INTERVAL": 3600,
        "CONFIG_SYNC_INTERVAL": 300
    }
    
    return default_config


@router.post("/upload", summary="上传更新包")
async def upload_update_package(
    file: UploadFile = File(..., description="更新包文件"),
    version: str = Form(..., description="版本号"),
    changelog: str = Form(default="", description="更新日志"),
    force_update: bool = Form(default=False, description="是否强制更新"),
    current_user: User = Depends(get_current_user)
):
    """
    上传客户端更新包
    
    管理员通过此接口上传更新包到服务器
    
    - **file**: 更新包文件（ZIP格式）
    - **version**: 版本号
    - **changelog**: 更新日志
    - **force_update**: 是否强制更新
    """
    # 验证用户权限（只有管理员可以上传）
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足，只有管理员可以上传更新包"
        )
    
    # 验证文件类型
    if not file.filename.endswith('.zip'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="只支持ZIP格式的更新包"
        )
    
    # 生成文件名
    filename = f"client_update_{version}.zip"
    file_path = UPDATES_DIR / filename
    
    # 保存文件
    try:
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"保存文件失败: {str(e)}"
        )
    
    # 计算文件哈希
    import hashlib
    sha256_hash = hashlib.sha256(content).hexdigest()
    file_size = len(content)
    
    # 更新元数据
    metadata_file = UPDATES_DIR / "metadata.json"
    
    if metadata_file.exists():
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
    else:
        metadata = {
            "updates": [],
            "current_version": "1.0.0"
        }
    
    # 添加新版本信息
    from datetime import datetime
    update_info = {
        "version": version,
        "filename": filename,
        "sha256": sha256_hash,
        "size": file_size,
        "changelog": changelog,
        "force_update": force_update,
        "created_at": datetime.now().isoformat(),
        "download_url": f"/api/updates/{filename}"
    }
    
    # 检查是否已存在该版本
    existing_index = None
    for i, update in enumerate(metadata["updates"]):
        if update["version"] == version:
            existing_index = i
            break
    
    if existing_index is not None:
        # 替换现有版本
        metadata["updates"][existing_index] = update_info
    else:
        # 添加新版本
        metadata["updates"].append(update_info)
    
    metadata["current_version"] = version
    
    # 保存元数据
    with open(metadata_file, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    
    return {
        "success": True,
        "message": "更新包上传成功",
        "update_info": update_info
    }


@router.get("/{filename}", summary="下载更新包")
async def download_update(
    filename: str,
    current_client: Client = Depends(get_current_client)
):
    """
    下载客户端更新包
    
    客户端通过此接口下载更新包文件
    
    - **filename**: 更新包文件名
    """
    # 验证文件名（防止路径遍历攻击）
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="无效的文件名"
        )
    
    file_path = UPDATES_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="更新包不存在"
        )
    
    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type="application/zip"
    )
