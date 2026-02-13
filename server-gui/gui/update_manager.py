# -*- coding: utf-8 -*-
"""
远程更新管理器

管理客户端更新包，推送更新通知
"""

import os
import json
import hashlib
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from gui.api_client import APIClient


class UpdateManager:
    """
    更新管理器
    
    功能：
    - 管理更新包
    - 推送更新通知
    - 推送配置更新
    """
    
    def __init__(self, api_client: APIClient):
        """
        初始化更新管理器
        
        Args:
            api_client: API客户端
        """
        self.api_client = api_client
        self.updates_dir = Path("updates")
        self.updates_dir.mkdir(exist_ok=True)
        
        # 更新包元数据文件
        self.metadata_file = self.updates_dir / "metadata.json"
        self.metadata = self._load_metadata()
    
    def _load_metadata(self) -> dict:
        """加载更新包元数据"""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        
        return {
            "updates": [],
            "current_version": "1.0.0"
        }
    
    def _save_metadata(self):
        """保存更新包元数据"""
        with open(self.metadata_file, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, indent=2, ensure_ascii=False)
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """计算文件SHA256哈希"""
        sha256_hash = hashlib.sha256()
        
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256_hash.update(chunk)
        
        return sha256_hash.hexdigest()
    
    def add_update_package(
        self,
        version: str,
        file_path: str,
        changelog: str = "",
        force_update: bool = False,
        progress_callback=None
    ) -> dict:
        """
        添加更新包（上传到服务端）
        
        Args:
            version: 版本号
            file_path: 更新包文件路径
            changelog: 更新日志
            force_update: 是否强制更新
            progress_callback: 进度回调函数 callback(current, total, speed)
            
        Returns:
            dict: 更新包信息
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"更新包文件不存在: {file_path}")
        
        file_size = os.path.getsize(file_path)
        
        # 上传到服务端
        try:
            import time
            
            # 创建自定义的上传监控
            class UploadMonitor:
                def __init__(self, file_path, callback):
                    self.file_path = file_path
                    self.callback = callback
                    self.uploaded = 0
                    self.total = os.path.getsize(file_path)
                    self.start_time = time.time()
                    self.last_update_time = self.start_time
                    self.last_uploaded = 0
                
                def read(self, size=-1):
                    chunk = self.file.read(size)
                    if chunk:
                        self.uploaded += len(chunk)
                        
                        # 计算速度（每0.5秒更新一次）
                        current_time = time.time()
                        if self.callback and (current_time - self.last_update_time >= 0.5 or self.uploaded == self.total):
                            elapsed = current_time - self.start_time
                            if elapsed > 0:
                                speed = self.uploaded / elapsed  # 字节/秒
                            else:
                                speed = 0
                            
                            self.callback(self.uploaded, self.total, speed)
                            self.last_update_time = current_time
                            self.last_uploaded = self.uploaded
                    
                    return chunk
                
                def __enter__(self):
                    self.file = open(self.file_path, 'rb')
                    return self
                
                def __exit__(self, *args):
                    self.file.close()
            
            with UploadMonitor(file_path, progress_callback) as monitor:
                files = {
                    'file': (os.path.basename(file_path), monitor, 'application/zip')
                }
                data = {
                    'version': version,
                    'changelog': changelog,
                    'force_update': 'true' if force_update else 'false'
                }
                
                headers = {}
                if self.api_client.token:
                    headers['Authorization'] = f'Bearer {self.api_client.token}'
                
                response = self.api_client.session.post(
                    f"{self.api_client.base_url}/api/updates/upload",
                    files=files,
                    data=data,
                    headers=headers,
                    timeout=300  # 5分钟超时
                )
                
                if response.status_code != 200:
                    error_msg = response.text
                    try:
                        error_data = response.json()
                        error_msg = error_data.get("detail", error_msg)
                    except:
                        pass
                    raise Exception(f"上传失败 ({response.status_code}): {error_msg}")
                
                result = response.json()
                update_info = result.get('update_info', {})
                
                # 同时保存到本地（用于备份）
                filename = f"client_update_{version}.zip"
                dest_path = self.updates_dir / filename
                
                import shutil
                shutil.copy2(file_path, dest_path)
                
                # 更新本地元数据
                self.metadata["updates"].append(update_info)
                self.metadata["current_version"] = version
                self._save_metadata()
                
                return update_info
                
        except Exception as e:
            raise Exception(f"上传更新包到服务端失败: {str(e)}")
    
    def get_updates(self) -> List[dict]:
        """获取所有更新包"""
        return self.metadata.get("updates", [])
    
    def get_latest_update(self) -> Optional[dict]:
        """获取最新更新包"""
        updates = self.get_updates()
        if not updates:
            return None
        
        return updates[-1]
    
    def delete_update(self, version: str) -> bool:
        """
        删除更新包
        
        Args:
            version: 版本号
            
        Returns:
            bool: 是否成功
        """
        updates = self.metadata.get("updates", [])
        
        for i, update in enumerate(updates):
            if update["version"] == version:
                # 删除文件
                file_path = Path(update["file_path"])
                if file_path.exists():
                    file_path.unlink()
                
                # 从元数据中移除
                updates.pop(i)
                self._save_metadata()
                
                return True
        
        return False
    
    def push_update_notification(
        self,
        client_ids: List[str] = None,
        update_info: dict = None
    ) -> dict:
        """
        推送更新通知到客户端
        
        Args:
            client_ids: 客户端ID列表，None表示所有在线客户端
            update_info: 更新信息，None表示使用最新版本
            
        Returns:
            dict: 推送结果
        """
        if update_info is None:
            update_info = self.get_latest_update()
            if not update_info:
                raise ValueError("没有可用的更新包")
        
        # 构建更新通知消息
        message = {
            "type": "update_notification",
            "version": update_info["version"],
            "download_url": update_info["download_url"],
            "sha256": update_info["sha256"],
            "size": update_info["size"],
            "changelog": update_info["changelog"],
            "force_update": update_info.get("force_update", False)
        }
        
        # 推送到客户端
        if client_ids:
            # 推送到指定客户端
            results = []
            for client_id in client_ids:
                try:
                    result = self.api_client.send_message_to_client(
                        client_id,
                        message
                    )
                    results.append({
                        "client_id": client_id,
                        "success": True,
                        "result": result
                    })
                except Exception as e:
                    results.append({
                        "client_id": client_id,
                        "success": False,
                        "error": str(e)
                    })
            
            return {
                "total": len(client_ids),
                "success": sum(1 for r in results if r["success"]),
                "failed": sum(1 for r in results if not r["success"]),
                "results": results
            }
        else:
            # 广播到所有在线客户端
            try:
                result = self.api_client.broadcast_message(message)
                return {
                    "total": result.get("sent_count", 0),
                    "success": result.get("sent_count", 0),
                    "failed": 0,
                    "result": result
                }
            except Exception as e:
                return {
                    "total": 0,
                    "success": 0,
                    "failed": 0,
                    "error": str(e)
                }
    
    def push_config_update(
        self,
        config_data: dict,
        client_ids: List[str] = None
    ) -> dict:
        """
        推送配置更新到客户端
        
        Args:
            config_data: 配置数据
            client_ids: 客户端ID列表，None表示所有在线客户端
            
        Returns:
            dict: 推送结果
        """
        # 构建配置更新消息
        message = {
            "type": "config_update",
            "config": config_data,
            "timestamp": datetime.now().isoformat()
        }
        
        # 推送到客户端
        if client_ids:
            # 推送到指定客户端
            results = []
            for client_id in client_ids:
                try:
                    result = self.api_client.send_message_to_client(
                        client_id,
                        message
                    )
                    results.append({
                        "client_id": client_id,
                        "success": True,
                        "result": result
                    })
                except Exception as e:
                    results.append({
                        "client_id": client_id,
                        "success": False,
                        "error": str(e)
                    })
            
            return {
                "total": len(client_ids),
                "success": sum(1 for r in results if r["success"]),
                "failed": sum(1 for r in results if not r["success"]),
                "results": results
            }
        else:
            # 广播到所有在线客户端
            try:
                result = self.api_client.broadcast_message(message)
                return {
                    "total": result.get("sent_count", 0),
                    "success": result.get("sent_count", 0),
                    "failed": 0,
                    "result": result
                }
            except Exception as e:
                return {
                    "total": 0,
                    "success": 0,
                    "failed": 0,
                    "error": str(e)
                }
    
    def get_update_stats(self) -> dict:
        """获取更新统计信息"""
        updates = self.get_updates()
        
        total_size = sum(u.get("size", 0) for u in updates)
        
        return {
            "total_updates": len(updates),
            "current_version": self.metadata.get("current_version", "1.0.0"),
            "total_size": total_size,
            "latest_update": self.get_latest_update()
        }
