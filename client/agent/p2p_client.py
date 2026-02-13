# -*- coding: utf-8 -*-
"""
P2P 客户端模块

从其他客户端下载文件，实现内网文件传递
支持自动扫描内网P2P节点
"""

import os
import asyncio
import aiohttp
import aiofiles
from typing import List, Optional, Dict
from dataclasses import dataclass

from agent.config import settings
from agent.utils import log_info, log_warning, log_error, verify_file_integrity
from agent.network_scanner import NetworkScanner, P2PNodeInfo, get_local_ip


@dataclass
class P2PPeer:
    """P2P 对等节点"""
    client_id: str      # 客户端ID
    ip: str             # IP地址
    port: int           # 端口
    available: bool = True  # 是否可用


class P2PClient:
    """
    P2P 客户端
    
    从其他客户端下载文件，支持自动扫描内网节点
    """
    
    def __init__(self):
        """初始化 P2P 客户端"""
        self.peers: Dict[str, P2PPeer] = {}  # 可用的对等节点
        self.download_dir = settings.DOWNLOAD_DIR
        os.makedirs(self.download_dir, exist_ok=True)
        
        # 内网扫描器
        scan_subnet = getattr(settings, 'P2P_SCAN_SUBNET', '') or None
        scan_timeout = getattr(settings, 'P2P_SCAN_TIMEOUT', 0.3)
        
        self.scanner = NetworkScanner(
            port=settings.P2P_PORT,
            timeout=scan_timeout,
            max_workers=100,
            subnet=scan_subnet if scan_subnet else None
        )
        
        # 自动扫描开关
        self.auto_scan_enabled = getattr(settings, 'P2P_AUTO_SCAN', True)
        
        # 本机IP
        self.local_ip = get_local_ip()
    
    def add_peer(self, client_id: str, ip: str, port: int):
        """
        添加对等节点
        
        Args:
            client_id: 客户端ID
            ip: IP地址
            port: 端口
        """
        self.peers[client_id] = P2PPeer(
            client_id=client_id,
            ip=ip,
            port=port
        )
        log_info(f"添加P2P节点: {client_id} ({ip}:{port})")
    
    def remove_peer(self, client_id: str):
        """
        移除对等节点
        
        Args:
            client_id: 客户端ID
        """
        if client_id in self.peers:
            del self.peers[client_id]
            log_info(f"移除P2P节点: {client_id}")
    
    async def check_peer_health(self, peer: P2PPeer) -> bool:
        """
        检查节点健康状态
        
        Args:
            peer: 对等节点
            
        Returns:
            bool: 是否健康
        """
        url = f"http://{peer.ip}:{peer.port}/health"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('status') == 'ok'
        except Exception as e:
            log_warning(f"节点健康检查失败: {peer.client_id}, {e}")
        
        return False
    
    async def get_peer_files(self, peer: P2PPeer) -> List[dict]:
        """
        获取节点的可用文件列表
        
        Args:
            peer: 对等节点
            
        Returns:
            List[dict]: 文件列表
        """
        url = f"http://{peer.ip}:{peer.port}/files"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('files', [])
        except Exception as e:
            log_warning(f"获取节点文件列表失败: {peer.client_id}, {e}")
        
        return []
    
    async def find_file_in_peers(self, file_hash: str) -> Optional[P2PPeer]:
        """
        在对等节点中查找文件
        
        Args:
            file_hash: 文件哈希值
            
        Returns:
            Optional[P2PPeer]: 拥有该文件的节点，未找到返回None
        """
        # 1. 先在已知节点中查找
        for peer in self.peers.values():
            if not peer.available:
                continue
            
            files = await self.get_peer_files(peer)
            for file_info in files:
                if file_info.get('hash') == file_hash:
                    log_info(f"在已知节点 {peer.client_id[:8]}... ({peer.ip}:{peer.port}) 找到文件")
                    return peer
        
        # 2. 如果启用了自动扫描，扫描内网查找
        if self.auto_scan_enabled:
            log_info("")
            log_info("🔍 在已知节点中未找到文件，启动内网自动扫描...")
            
            node = await self.scanner.find_file_in_network(file_hash, silent=False)
            
            if node:
                # 将扫描到的节点添加到peers列表
                peer_id = f"scan_{node.ip}_{node.port}"
                peer = P2PPeer(
                    client_id=peer_id,
                    ip=node.ip,
                    port=node.port,
                    available=True
                )
                self.peers[peer_id] = peer
                
                log_info(f"✅ 通过内网扫描找到文件: {node.ip}:{node.port}")
                return peer
            else:
                log_info("ℹ️  内网扫描未找到拥有该文件的节点")
        
        return None
    
    async def scan_network_for_peers(self, silent: bool = False) -> List[P2PPeer]:
        """
        扫描内网查找P2P节点
        
        Args:
            silent: 是否静默模式
            
        Returns:
            List[P2PPeer]: 发现的节点列表
        """
        if not self.auto_scan_enabled:
            return []
        
        nodes = await self.scanner.scan(silent=silent)
        
        new_peers = []
        for node in nodes:
            peer_id = f"scan_{node.ip}_{node.port}"
            
            if peer_id not in self.peers:
                peer = P2PPeer(
                    client_id=peer_id,
                    ip=node.ip,
                    port=node.port,
                    available=True
                )
                self.peers[peer_id] = peer
                new_peers.append(peer)
        
        return new_peers
    
    async def find_file_by_auto_scan(self, file_hash: str) -> Optional[P2PPeer]:
        """
        通过自动扫描查找拥有指定文件的节点
        
        Args:
            file_hash: 文件哈希值
            
        Returns:
            Optional[P2PPeer]: 拥有该文件的节点
        """
        if not self.auto_scan_enabled:
            return None
        
        node = await self.scanner.find_file_in_network(file_hash, silent=False)
        
        if node:
            peer_id = f"scan_{node.ip}_{node.port}"
            peer = P2PPeer(
                client_id=peer_id,
                ip=node.ip,
                port=node.port,
                available=True
            )
            self.peers[peer_id] = peer
            return peer
        
        return None
    
    async def download_from_peer(
        self,
        peer: P2PPeer,
        file_hash: str,
        filename: str,
        expected_sha256: str = None,
        on_progress: Optional[callable] = None
    ) -> bool:
        """
        从对等节点下载文件
        
        Args:
            peer: 对等节点
            file_hash: 文件哈希值
            filename: 文件名
            expected_sha256: 期望的SHA256值（用于校验）
            on_progress: 进度回调函数
            
        Returns:
            bool: 是否下载成功
        """
        file_path = os.path.join(self.download_dir, filename)
        temp_path = f"{file_path}.p2p_downloading"
        
        # 打印明显的P2P下载标识
        log_info("=" * 70)
        log_info("🔄 P2P 内网传输模式")
        log_info("=" * 70)
        log_info(f"📁 文件名: {filename}")
        log_info(f"🖥️  源设备: {peer.client_id[:8]}...")
        log_info(f"🌐 设备地址: {peer.ip}:{peer.port}")
        log_info("=" * 70)
        
        try:
            # 获取文件信息
            info_url = f"http://{peer.ip}:{peer.port}/files/{file_hash}/info"
            
            import time
            start_time = time.time()
            last_update_time = start_time
            last_downloaded_bytes = 0
            
            async with aiohttp.ClientSession() as session:
                async with session.get(info_url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status != 200:
                        log_error(f"❌ 获取文件信息失败: {response.status}")
                        return False
                    
                    file_info = await response.json()
                    file_size = file_info['size']
                    chunk_size = file_info['chunk_size']
                    total_chunks = file_info['total_chunks']
                
                # 格式化文件大小
                def format_size(bytes_size):
                    for unit in ['B', 'KB', 'MB', 'GB']:
                        if bytes_size < 1024.0:
                            return f"{bytes_size:.2f} {unit}"
                        bytes_size /= 1024.0
                    return f"{bytes_size:.2f} TB"
                
                # 格式化速度
                def format_speed(bytes_per_sec):
                    return format_size(bytes_per_sec) + "/s"
                
                log_info(f"📦 文件大小: {format_size(file_size)}")
                log_info(f"🔢 分片数量: {total_chunks}")
                log_info("")
                
                # 下载文件分片
                async with aiofiles.open(temp_path, 'wb') as f:
                    downloaded_bytes = 0
                    
                    for chunk_index in range(total_chunks):
                        # 下载分片
                        chunk_url = f"http://{peer.ip}:{peer.port}/files/{file_hash}/chunk/{chunk_index}"
                        
                        async with session.get(chunk_url, timeout=aiohttp.ClientTimeout(total=60)) as chunk_response:
                            if chunk_response.status != 200:
                                log_error(f"❌ 下载分片 {chunk_index} 失败: {chunk_response.status}")
                                return False
                            
                            chunk_data = await chunk_response.read()
                            await f.write(chunk_data)
                            
                            downloaded_bytes += len(chunk_data)
                            progress = int((downloaded_bytes / file_size) * 100)
                            
                            # 计算速度（每秒更新一次）
                            current_time = time.time()
                            time_diff = current_time - last_update_time
                            
                            if time_diff >= 1.0 or chunk_index == total_chunks - 1:
                                bytes_diff = downloaded_bytes - last_downloaded_bytes
                                speed = bytes_diff / time_diff if time_diff > 0 else 0
                                
                                # 计算剩余时间
                                remaining_bytes = file_size - downloaded_bytes
                                eta_seconds = remaining_bytes / speed if speed > 0 else 0
                                eta_str = f"{int(eta_seconds)}秒" if eta_seconds < 60 else f"{int(eta_seconds/60)}分{int(eta_seconds%60)}秒"
                                
                                # 打印详细进度
                                log_info(
                                    f"⚡ P2P传输中: {progress}% | "
                                    f"已下载: {format_size(downloaded_bytes)}/{format_size(file_size)} | "
                                    f"速度: {format_speed(speed)} | "
                                    f"剩余: {eta_str} | "
                                    f"源: {peer.ip}"
                                )
                                
                                last_update_time = current_time
                                last_downloaded_bytes = downloaded_bytes
                            
                            if on_progress:
                                await on_progress(progress)
            
            # 计算总耗时和平均速度
            total_time = time.time() - start_time
            avg_speed = file_size / total_time if total_time > 0 else 0
            
            # 校验文件（如果提供了SHA256）
            if expected_sha256:
                log_info("")
                log_info("🔍 正在校验文件完整性...")
                if not verify_file_integrity(temp_path, expected_sha256):
                    log_error("❌ 文件校验失败，SHA256 不匹配")
                    os.remove(temp_path)
                    return False
                log_info("✅ 文件校验通过")
            
            # 重命名为最终文件
            if os.path.exists(file_path):
                os.remove(file_path)
            os.rename(temp_path, file_path)
            
            # 打印成功信息
            log_info("")
            log_info("=" * 70)
            log_info("✅ P2P下载成功！")
            log_info("=" * 70)
            log_info(f"📁 文件: {filename}")
            log_info(f"📦 大小: {format_size(file_size)}")
            log_info(f"🖥️  源设备: {peer.client_id[:8]}... ({peer.ip}:{peer.port})")
            log_info(f"⏱️  耗时: {int(total_time)}秒")
            log_info(f"⚡ 平均速度: {format_speed(avg_speed)}")
            log_info(f"💡 提示: 使用P2P内网传输，节省服务器带宽")
            log_info("=" * 70)
            log_info("")
            
            return True
            
        except Exception as e:
            log_error("")
            log_error("=" * 70)
            log_error(f"❌ P2P下载失败: {filename}")
            log_error(f"🖥️  源设备: {peer.client_id[:8]}... ({peer.ip}:{peer.port})")
            log_error(f"⚠️  错误: {e}")
            log_error("=" * 70)
            log_error("")
            if os.path.exists(temp_path):
                os.remove(temp_path)
            return False
    
    async def download_with_fallback(
        self,
        file_hash: str,
        filename: str,
        expected_sha256: str = None,
        server_download_func: Optional[callable] = None,
        on_progress: Optional[callable] = None
    ) -> bool:
        """
        智能下载：优先从P2P下载，失败则从服务器下载
        
        下载策略：
        1. 先在已知P2P节点中查找文件
        2. 如果未找到且启用了自动扫描，扫描内网查找
        3. 如果找到P2P节点，从P2P下载
        4. 如果P2P下载失败或未找到节点，从服务器下载
        
        Args:
            file_hash: 文件哈希值
            filename: 文件名
            expected_sha256: 期望的SHA256值
            server_download_func: 服务器下载函数（回退方案）
            on_progress: 进度回调函数
            
        Returns:
            bool: 是否下载成功
        """
        # 1. 尝试从P2P节点下载（包含自动扫描）
        if settings.P2P_ENABLED and settings.P2P_PRIORITY:
            log_info("")
            log_info("🔍 正在搜索P2P节点...")
            
            # find_file_in_peers 已经包含了自动扫描逻辑
            peer = await self.find_file_in_peers(file_hash)
            
            if peer:
                # 判断是通过服务端推送还是自动扫描找到的
                if peer.client_id.startswith('scan_'):
                    log_info(f"✅ 通过内网自动扫描找到节点: {peer.ip}:{peer.port}")
                else:
                    log_info(f"✅ 找到P2P节点: {peer.client_id[:8]}... ({peer.ip}:{peer.port})")
                
                log_info("💡 将使用内网P2P传输，速度更快且节省服务器带宽")
                log_info("")
                
                success = await self.download_from_peer(
                    peer, file_hash, filename, expected_sha256, on_progress
                )
                
                if success:
                    return True
                else:
                    log_warning("")
                    log_warning("⚠️  P2P下载失败，正在切换到服务器下载...")
                    log_warning("")
            else:
                log_info("ℹ️  未找到P2P节点，将从服务器下载")
                log_info("💡 提示: 第一台设备需要从服务器下载，后续设备可以使用P2P")
                log_info("")
        
        # 2. 回退到服务器下载
        if server_download_func:
            log_info("=" * 70)
            log_info("📡 服务器下载模式")
            log_info("=" * 70)
            log_info(f"📁 文件名: {filename}")
            log_info("=" * 70)
            log_info("")
            return await server_download_func()
        
        return False
    
    async def refresh_peers(self):
        """刷新对等节点状态"""
        for peer in list(self.peers.values()):
            peer.available = await self.check_peer_health(peer)
            
            if not peer.available:
                log_warning(f"节点不可用: {peer.client_id}")
    
    def get_stats(self) -> dict:
        """获取统计信息"""
        available_peers = sum(1 for p in self.peers.values() if p.available)
        scanned_peers = sum(1 for p in self.peers.values() if p.client_id.startswith('scan_'))
        
        return {
            'total_peers': len(self.peers),
            'available_peers': available_peers,
            'scanned_peers': scanned_peers,
            'auto_scan_enabled': self.auto_scan_enabled,
            'local_ip': self.local_ip,
            'peers': [
                {
                    'client_id': p.client_id,
                    'ip': p.ip,
                    'port': p.port,
                    'available': p.available,
                    'from_scan': p.client_id.startswith('scan_')
                }
                for p in self.peers.values()
            ]
        }
