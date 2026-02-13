# -*- coding: utf-8 -*-
"""
P2P 服务器模块

允许客户端作为文件源，为其他客户端提供文件下载服务
"""

import os
import asyncio
from pathlib import Path
from aiohttp import web
import aiofiles
from typing import Dict, Set

from agent.config import settings
from agent.utils import log_info, log_warning, log_error, calculate_file_hash


class P2PServer:
    """
    P2P 文件服务器
    
    在本地启动 HTTP 服务，为其他客户端提供文件下载
    """
    
    def __init__(self, port: int = None):
        """
        初始化 P2P 服务器
        
        Args:
            port: 监听端口，默认从配置读取
        """
        self.port = port or settings.P2P_PORT
        self.app = web.Application()
        self.runner = None
        self.site = None
        
        # 可用文件列表 {file_hash: file_path}
        self.available_files: Dict[str, str] = {}
        
        # 正在传输的文件
        self.active_transfers: Set[str] = set()
        
        # 设置路由
        self._setup_routes()
    
    def _setup_routes(self):
        """设置路由"""
        self.app.router.add_get('/health', self.health_check)
        self.app.router.add_get('/files', self.list_files)
        self.app.router.add_get('/files/{file_hash}', self.download_file)
        self.app.router.add_get('/files/{file_hash}/chunk/{chunk_index}', self.download_chunk)
        self.app.router.add_get('/files/{file_hash}/info', self.file_info)
    
    async def health_check(self, request):
        """健康检查"""
        return web.json_response({
            'status': 'ok',
            'client_id': settings.CLIENT_ID,
            'available_files': len(self.available_files),
            'active_transfers': len(self.active_transfers)
        })
    
    async def list_files(self, request):
        """列出可用文件"""
        files_info = []
        for file_hash, file_path in self.available_files.items():
            if os.path.exists(file_path):
                stat = os.stat(file_path)
                files_info.append({
                    'hash': file_hash,
                    'name': os.path.basename(file_path),
                    'size': stat.st_size,
                    'path': file_path
                })
        
        return web.json_response({'files': files_info})
    
    async def file_info(self, request):
        """获取文件信息"""
        file_hash = request.match_info['file_hash']
        
        if file_hash not in self.available_files:
            return web.json_response({'error': 'File not found'}, status=404)
        
        file_path = self.available_files[file_hash]
        if not os.path.exists(file_path):
            return web.json_response({'error': 'File not exists'}, status=404)
        
        stat = os.stat(file_path)
        return web.json_response({
            'hash': file_hash,
            'name': os.path.basename(file_path),
            'size': stat.st_size,
            'chunk_size': settings.P2P_CHUNK_SIZE,
            'total_chunks': (stat.st_size + settings.P2P_CHUNK_SIZE - 1) // settings.P2P_CHUNK_SIZE
        })
    
    async def download_file(self, request):
        """下载完整文件"""
        file_hash = request.match_info['file_hash']
        
        if file_hash not in self.available_files:
            return web.json_response({'error': 'File not found'}, status=404)
        
        file_path = self.available_files[file_hash]
        if not os.path.exists(file_path):
            return web.json_response({'error': 'File not exists'}, status=404)
        
        self.active_transfers.add(file_hash)
        
        try:
            return web.FileResponse(file_path)
        finally:
            self.active_transfers.discard(file_hash)
    
    async def download_chunk(self, request):
        """下载文件分片"""
        file_hash = request.match_info['file_hash']
        chunk_index = int(request.match_info['chunk_index'])
        
        if file_hash not in self.available_files:
            return web.json_response({'error': 'File not found'}, status=404)
        
        file_path = self.available_files[file_hash]
        if not os.path.exists(file_path):
            return web.json_response({'error': 'File not exists'}, status=404)
        
        file_size = os.path.getsize(file_path)
        chunk_size = settings.P2P_CHUNK_SIZE
        
        # 计算分片范围
        start = chunk_index * chunk_size
        end = min(start + chunk_size, file_size)
        
        if start >= file_size:
            return web.json_response({'error': 'Invalid chunk index'}, status=400)
        
        self.active_transfers.add(f"{file_hash}:{chunk_index}")
        
        try:
            # 读取分片数据
            async with aiofiles.open(file_path, 'rb') as f:
                await f.seek(start)
                chunk_data = await f.read(end - start)
            
            return web.Response(body=chunk_data, content_type='application/octet-stream')
        
        finally:
            self.active_transfers.discard(f"{file_hash}:{chunk_index}")
    
    def add_file(self, file_path: str) -> str:
        """
        添加文件到可用列表
        
        Args:
            file_path: 文件路径
            
        Returns:
            str: 文件哈希值
        """
        if not os.path.exists(file_path):
            log_warning(f"文件不存在: {file_path}")
            return None
        
        # 计算文件哈希
        file_hash = calculate_file_hash(file_path)
        self.available_files[file_hash] = file_path
        
        # 格式化文件大小
        file_size = os.path.getsize(file_path)
        def format_size(bytes_size):
            for unit in ['B', 'KB', 'MB', 'GB']:
                if bytes_size < 1024.0:
                    return f"{bytes_size:.2f} {unit}"
                bytes_size /= 1024.0
            return f"{bytes_size:.2f} TB"
        
        log_info(f"✅ 添加到P2P共享: {os.path.basename(file_path)} ({format_size(file_size)}) [哈希: {file_hash[:8]}...]")
        return file_hash
    
    def remove_file(self, file_hash: str):
        """
        从可用列表移除文件
        
        Args:
            file_hash: 文件哈希值
        """
        if file_hash in self.available_files:
            del self.available_files[file_hash]
            log_info(f"移除P2P文件: {file_hash[:8]}...")
    
    def scan_download_directory(self):
        """扫描下载目录，添加所有文件到P2P共享"""
        download_dir = Path(settings.DOWNLOAD_DIR)
        if not download_dir.exists():
            log_info("📂 下载目录不存在，跳过扫描")
            return
        
        count = 0
        total_size = 0
        for file_path in download_dir.glob('*'):
            if file_path.is_file() and not file_path.name.endswith('.downloading'):
                self.add_file(str(file_path))
                count += 1
                total_size += file_path.stat().st_size
        
        # 格式化总大小
        def format_size(bytes_size):
            for unit in ['B', 'KB', 'MB', 'GB']:
                if bytes_size < 1024.0:
                    return f"{bytes_size:.2f} {unit}"
                bytes_size /= 1024.0
            return f"{bytes_size:.2f} TB"
        
        if count > 0:
            log_info("")
            log_info("=" * 70)
            log_info(f"📦 P2P共享文件统计")
            log_info("=" * 70)
            log_info(f"📁 共享文件数: {count} 个")
            log_info(f"💾 总大小: {format_size(total_size)}")
            log_info(f"💡 这些文件可供内网其他设备下载")
            log_info("=" * 70)
        else:
            log_info("📂 下载目录为空，暂无可共享文件")
    
    async def start(self):
        """启动 P2P 服务器"""
        try:
            self.runner = web.AppRunner(self.app)
            await self.runner.setup()
            
            self.site = web.TCPSite(self.runner, '0.0.0.0', self.port)
            await self.site.start()
            
            # 打印明显的启动标识
            log_info("")
            log_info("=" * 70)
            log_info("🚀 P2P 服务器启动成功")
            log_info("=" * 70)
            log_info(f"🌐 监听端口: {self.port}")
            log_info(f"🖥️  客户端ID: {settings.CLIENT_ID[:8]}...")
            log_info(f"📡 监听地址: 0.0.0.0:{self.port} (所有网络接口)")
            log_info(f"💡 功能: 为内网其他设备提供文件传输服务")
            log_info("=" * 70)
            log_info("")
            
            # 扫描现有文件
            log_info("🔍 正在扫描下载目录...")
            self.scan_download_directory()
            log_info("")
            
        except Exception as e:
            log_error("")
            log_error("=" * 70)
            log_error(f"❌ P2P 服务器启动失败")
            log_error(f"⚠️  错误: {e}")
            log_error(f"💡 提示: 请检查端口 {self.port} 是否被占用")
            log_error("=" * 70)
            log_error("")
            raise
    
    async def stop(self):
        """停止 P2P 服务器"""
        if self.site:
            await self.site.stop()
        
        if self.runner:
            await self.runner.cleanup()
        
        log_info("P2P 服务器已停止")
    
    def get_stats(self) -> dict:
        """获取服务器统计信息"""
        return {
            'port': self.port,
            'available_files': len(self.available_files),
            'active_transfers': len(self.active_transfers)
        }
