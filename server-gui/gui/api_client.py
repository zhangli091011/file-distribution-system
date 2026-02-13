# -*- coding: utf-8 -*-
"""
API 客户端模块

封装所有与服务端的 API 交互
"""

import requests
from typing import Optional, Dict, Any, List
from requests.exceptions import RequestException


class APIClient:
    """
    API 客户端类
    
    提供所有 API 调用的封装
    """
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        初始化 API 客户端
        
        Args:
            base_url: 服务端基础 URL
        """
        self.base_url = base_url.rstrip('/')
        self.token: Optional[str] = None
        self.timeout = 10  # 减少超时时间到10秒
        
        # 创建session以复用连接，提高性能
        self.session = requests.Session()
        self.session.headers.update({'Connection': 'keep-alive'})
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        headers = {
            "Content-Type": "application/json",
            "Accept-Encoding": "gzip, deflate",  # 启用压缩
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers
    
    def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        files: Optional[Dict] = None,
        params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        发送 HTTP 请求
        
        Args:
            method: HTTP 方法
            endpoint: API 端点
            data: JSON 数据
            files: 文件数据
            params: URL 参数
            
        Returns:
            响应数据
            
        Raises:
            Exception: 请求失败
        """
        url = f"{self.base_url}{endpoint}"
        
        try:
            headers = self._get_headers() if not files else {"Authorization": f"Bearer {self.token}"} if self.token else {}
            
            # 文件上传使用更长的超时时间（5分钟）
            timeout = 300 if files else self.timeout
            
            # 使用 session 来复用 TCP 连接，提高性能
            response = self.session.request(
                method=method,
                url=url,
                json=data if not files else None,
                files=files,
                params=params,
                headers=headers,
                timeout=timeout
            )
            
            if response.status_code in [200, 201]:
                return response.json()
            else:
                error_msg = response.text
                try:
                    error_data = response.json()
                    error_msg = error_data.get("detail", error_msg)
                except:
                    pass
                raise Exception(f"请求失败 ({response.status_code}): {error_msg}")
                
        except RequestException as e:
            raise Exception(f"网络错误: {str(e)}")
    
    # ==================== 认证 API ====================
    
    def login(self, username: str, password: str) -> Dict[str, Any]:
        """
        用户登录
        
        Args:
            username: 用户名
            password: 密码
            
        Returns:
            登录响应（包含 token 和用户信息）
        """
        response = self._request(
            "POST",
            "/api/auth/login",
            data={"username": username, "password": password}
        )
        self.token = response.get("access_token")
        return response
    
    def get_current_user(self) -> Dict[str, Any]:
        """获取当前用户信息"""
        return self._request("GET", "/api/auth/me")
    
    def register_user(self, username: str, password: str, role: str = "user") -> Dict[str, Any]:
        """
        注册新用户（需要管理员权限）
        
        Args:
            username: 用户名
            password: 密码
            role: 角色（admin/user）
        """
        return self._request(
            "POST",
            "/api/auth/register",
            data={"username": username, "password": password, "role": role}
        )
    
    # ==================== 文件 API ====================
    
    def upload_file(self, file_path: str, progress_callback=None) -> Dict[str, Any]:
        """
        上传文件
        
        Args:
            file_path: 文件路径
            progress_callback: 进度回调函数 callback(current, total, speed)
            
        Returns:
            文件信息
        """
        if progress_callback:
            # 使用进度监控
            import os
            import time
            
            class UploadMonitor:
                def __init__(self, file_path, callback):
                    self.file_path = file_path
                    self.callback = callback
                    self.uploaded = 0
                    self.total = os.path.getsize(file_path)
                    self.start_time = time.time()
                    self.last_update_time = self.start_time
                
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
                    
                    return chunk
                
                def __enter__(self):
                    self.file = open(self.file_path, 'rb')
                    return self
                
                def __exit__(self, *args):
                    self.file.close()
            
            with UploadMonitor(file_path, progress_callback) as monitor:
                files = {'file': (os.path.basename(file_path), monitor, 'application/octet-stream')}
                return self._request("POST", "/api/files/upload", files=files)
        else:
            # 普通上传
            with open(file_path, 'rb') as f:
                files = {'file': f}
                return self._request("POST", "/api/files/upload", files=files)
    
    def get_files(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """
        获取文件列表
        
        Args:
            skip: 跳过数量
            limit: 返回数量
        """
        return self._request(
            "GET",
            "/api/files",
            params={"skip": skip, "limit": limit}
        )
    
    def get_file(self, file_id: str) -> Dict[str, Any]:
        """获取文件详情"""
        return self._request("GET", f"/api/files/{file_id}")
    
    def delete_file(self, file_id: str) -> Dict[str, Any]:
        """删除文件"""
        return self._request("DELETE", f"/api/files/{file_id}")
    
    # ==================== 任务 API ====================
    
    def create_task(self, file_id: str, client_ids: List[str]) -> Dict[str, Any]:
        """
        创建分发任务
        
        Args:
            file_id: 文件ID
            client_ids: 客户端ID列表
        """
        return self._request(
            "POST",
            "/api/tasks",
            data={"file_id": file_id, "client_ids": client_ids}
        )
    
    def create_task_by_group(self, file_id: str, group_id: str) -> Dict[str, Any]:
        """
        按分组创建任务
        
        Args:
            file_id: 文件ID
            group_id: 分组ID
        """
        return self._request(
            "POST",
            "/api/tasks/by-group",
            data={"file_id": file_id, "group_id": group_id}
        )
    
    def get_tasks(
        self,
        client_id: Optional[str] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        获取任务列表
        
        Args:
            client_id: 过滤客户端ID
            status: 过滤状态
            skip: 跳过数量
            limit: 返回数量
        """
        params = {"skip": skip, "limit": limit}
        if client_id:
            params["client_id"] = client_id
        if status:
            params["status"] = status
        
        return self._request("GET", "/api/tasks", params=params)
    
    def get_task(self, task_id: str) -> Dict[str, Any]:
        """获取任务详情"""
        return self._request("GET", f"/api/tasks/{task_id}")
    
    def retry_task(self, task_id: str) -> Dict[str, Any]:
        """重试任务"""
        return self._request("POST", f"/api/tasks/{task_id}/retry")
    
    def cancel_task(self, task_id: str) -> Dict[str, Any]:
        """取消任务"""
        return self._request("DELETE", f"/api/tasks/{task_id}")
    
    # ==================== 客户端 API ====================
    
    def create_client(self, name: str, group_id: Optional[str] = None) -> Dict[str, Any]:
        """
        创建客户端
        
        Args:
            name: 客户端名称
            group_id: 分组ID
        """
        data = {"name": name}
        if group_id:
            data["group_id"] = group_id
        return self._request("POST", "/api/clients", data=data)
    
    def get_clients(
        self,
        group_id: Optional[str] = None,
        is_online: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        获取客户端列表
        
        Args:
            group_id: 过滤分组ID
            is_online: 过滤在线状态
            skip: 跳过数量
            limit: 返回数量
        """
        params = {"skip": skip, "limit": limit}
        if group_id:
            params["group_id"] = group_id
        if is_online is not None:
            params["is_online"] = is_online
        
        return self._request("GET", "/api/clients", params=params)
    
    def get_client(self, client_id: str) -> Dict[str, Any]:
        """获取客户端详情"""
        return self._request("GET", f"/api/clients/{client_id}")
    
    def update_client(
        self,
        client_id: str,
        name: Optional[str] = None,
        group_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        更新客户端
        
        Args:
            client_id: 客户端ID
            name: 新名称
            group_id: 新分组ID
        """
        data = {}
        if name:
            data["name"] = name
        if group_id is not None:
            data["group_id"] = group_id
        
        return self._request("PUT", f"/api/clients/{client_id}", data=data)
    
    def delete_client(self, client_id: str) -> Dict[str, Any]:
        """删除客户端"""
        return self._request("DELETE", f"/api/clients/{client_id}")
    
    def regenerate_token(self, client_id: str) -> Dict[str, Any]:
        """重新生成客户端令牌"""
        return self._request("POST", f"/api/clients/{client_id}/regenerate-token")
    
    def get_online_clients(self) -> Dict[str, Any]:
        """获取在线客户端统计"""
        return self._request("GET", "/api/clients/online")
    
    # ==================== 分组 API ====================
    
    def create_group(self, name: str, description: Optional[str] = None) -> Dict[str, Any]:
        """
        创建分组
        
        Args:
            name: 分组名称
            description: 描述
        """
        data = {"name": name}
        if description:
            data["description"] = description
        return self._request("POST", "/api/groups", data=data)
    
    def get_groups(self, skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """获取分组列表"""
        return self._request(
            "GET",
            "/api/groups",
            params={"skip": skip, "limit": limit}
        )
    
    def get_group(self, group_id: str) -> Dict[str, Any]:
        """获取分组详情"""
        return self._request("GET", f"/api/groups/{group_id}")
    
    def update_group(
        self,
        group_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        更新分组
        
        Args:
            group_id: 分组ID
            name: 新名称
            description: 新描述
        """
        data = {}
        if name:
            data["name"] = name
        if description is not None:
            data["description"] = description
        
        return self._request("PUT", f"/api/groups/{group_id}", data=data)
    
    def delete_group(self, group_id: str) -> Dict[str, Any]:
        """删除分组"""
        return self._request("DELETE", f"/api/groups/{group_id}")
    
    # ==================== 系统 API ====================
    
    def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        return self._request("GET", "/health")
    
    # ==================== 消息推送 API ====================
    
    def send_message_to_client(self, client_id: str, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        发送消息到指定客户端
        
        Args:
            client_id: 客户端ID
            message: 消息内容
            
        Returns:
            发送结果
        """
        return self._request(
            "POST",
            f"/api/clients/{client_id}/message",
            data=message
        )
    
    def broadcast_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        广播消息到所有在线客户端
        
        Args:
            message: 消息内容
            
        Returns:
            广播结果
        """
        return self._request(
            "POST",
            "/api/clients/broadcast",
            data=message
        )

