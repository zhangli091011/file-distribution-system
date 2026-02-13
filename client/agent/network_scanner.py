# -*- coding: utf-8 -*-
"""
内网扫描模块

自动扫描内网中的P2P节点，无需服务端推送节点列表
"""

import socket
import asyncio
import ipaddress
import concurrent.futures
from typing import List, Dict, Optional
from dataclasses import dataclass

try:
    import aiohttp
except ImportError:
    aiohttp = None

from agent.utils import log_info, log_warning, log_error


def get_local_ip() -> str:
    """获取本机内网IP"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"


def get_network_range(local_ip: str, subnet: str = None) -> List[str]:
    """
    根据本机IP或指定网段获取IP范围
    
    Args:
        local_ip: 本机IP
        subnet: 指定网段，支持格式：
                - CIDR: 192.168.1.0/24
                - 范围: 192.168.1.1-192.168.1.100
                - 网段: 192.168.1 (自动补全为 /24)
        
    Returns:
        List[str]: IP地址列表
    """
    try:
        if subnet:
            if '/' in subnet:
                # CIDR格式
                network = ipaddress.ip_network(subnet, strict=False)
                return [str(ip) for ip in network.hosts()]
            
            elif '-' in subnet:
                # 范围格式
                parts = subnet.split('-')
                if len(parts) == 2:
                    start_ip = parts[0].strip()
                    end_part = parts[1].strip()
                    
                    if '.' not in end_part:
                        base = '.'.join(start_ip.split('.')[:-1])
                        end_ip = f"{base}.{end_part}"
                    else:
                        end_ip = end_part
                    
                    start = ipaddress.ip_address(start_ip)
                    end = ipaddress.ip_address(end_ip)
                    
                    ip_list = []
                    current = start
                    while current <= end:
                        ip_list.append(str(current))
                        current = ipaddress.ip_address(int(current) + 1)
                    return ip_list
            
            else:
                # 简写格式
                parts = subnet.split('.')
                if len(parts) == 3:
                    network = ipaddress.ip_network(f"{subnet}.0/24", strict=False)
                    return [str(ip) for ip in network.hosts()]
                elif len(parts) == 4:
                    return [subnet]
        
        # 默认：使用本机IP的网段
        ip_parts = local_ip.split('.')
        if len(ip_parts) != 4:
            return []
        
        base_ip = '.'.join(ip_parts[:3])
        return [f"{base_ip}.{i}" for i in range(1, 255)]
        
    except Exception as e:
        log_error(f"解析网段失败: {e}")
        return []


def check_port_sync(ip: str, port: int, timeout: float = 0.3) -> bool:
    """同步检查端口是否开放"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except:
        return False


@dataclass
class P2PNodeInfo:
    """P2P节点信息"""
    ip: str
    port: int
    files: List[Dict] = None
    file_count: int = 0
    
    def __post_init__(self):
        if self.files is None:
            self.files = []


class NetworkScanner:
    """
    内网P2P节点扫描器
    
    自动扫描内网中运行P2P服务的设备
    """
    
    def __init__(
        self,
        port: int = 9000,
        timeout: float = 0.3,
        max_workers: int = 100,
        subnet: str = None
    ):
        """
        初始化扫描器
        
        Args:
            port: P2P端口
            timeout: 连接超时时间
            max_workers: 最大并发数
            subnet: 指定网段
        """
        self.port = port
        self.timeout = timeout
        self.max_workers = max_workers
        self.subnet = subnet
        self.local_ip = get_local_ip()
        
        # 缓存扫描结果
        self._cached_nodes: List[P2PNodeInfo] = []
        self._last_scan_time: float = 0
        self._cache_ttl: float = 60  # 缓存60秒
    
    def scan_ports_fast(self, ip_list: List[str], silent: bool = False) -> List[str]:
        """
        快速扫描端口（多线程）
        
        Args:
            ip_list: IP列表
            silent: 是否静默模式
            
        Returns:
            List[str]: 端口开放的IP列表
        """
        open_ips = []
        total = len(ip_list)
        
        if not silent:
            log_info(f"🔍 快速扫描 {total} 个IP地址 (端口: {self.port})")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_ip = {
                executor.submit(check_port_sync, ip, self.port, self.timeout): ip 
                for ip in ip_list
            }
            
            for future in concurrent.futures.as_completed(future_to_ip):
                ip = future_to_ip[future]
                try:
                    if future.result():
                        open_ips.append(ip)
                except:
                    pass
        
        return open_ips
    
    async def verify_p2p_node(self, ip: str) -> Optional[P2PNodeInfo]:
        """
        验证是否是P2P节点
        
        Args:
            ip: IP地址
            
        Returns:
            P2PNodeInfo: 节点信息，如果不是P2P节点则返回None
        """
        if not aiohttp:
            return None
            
        try:
            async with aiohttp.ClientSession() as session:
                # 检查健康状态
                url = f"http://{ip}:{self.port}/health"
                async with session.get(
                    url, 
                    timeout=aiohttp.ClientTimeout(total=2)
                ) as response:
                    if response.status != 200:
                        return None
                    data = await response.json()
                    if data.get('status') != 'ok':
                        return None
                
                # 获取文件列表
                files_url = f"http://{ip}:{self.port}/files"
                async with session.get(
                    files_url,
                    timeout=aiohttp.ClientTimeout(total=2)
                ) as files_response:
                    files = []
                    if files_response.status == 200:
                        files_data = await files_response.json()
                        files = files_data.get('files', [])
                    
                    return P2PNodeInfo(
                        ip=ip,
                        port=self.port,
                        files=files,
                        file_count=len(files)
                    )
        except:
            return None
    
    async def verify_p2p_nodes(self, ip_list: List[str]) -> List[P2PNodeInfo]:
        """
        批量验证P2P节点
        
        Args:
            ip_list: IP列表
            
        Returns:
            List[P2PNodeInfo]: P2P节点列表
        """
        if not ip_list:
            return []
        
        tasks = [self.verify_p2p_node(ip) for ip in ip_list]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        nodes = []
        for result in results:
            if isinstance(result, P2PNodeInfo) and result:
                nodes.append(result)
        
        return nodes
    
    async def scan(self, silent: bool = False) -> List[P2PNodeInfo]:
        """
        执行完整扫描
        
        Args:
            silent: 是否静默模式
            
        Returns:
            List[P2PNodeInfo]: 发现的P2P节点列表
        """
        import time
        
        # 检查缓存
        current_time = time.time()
        if self._cached_nodes and (current_time - self._last_scan_time) < self._cache_ttl:
            if not silent:
                log_info(f"📋 使用缓存的扫描结果 ({len(self._cached_nodes)} 个节点)")
            return self._cached_nodes
        
        if not silent:
            log_info("")
            log_info("=" * 60)
            log_info("🌐 P2P内网扫描")
            log_info("=" * 60)
            log_info(f"📍 本机IP: {self.local_ip}")
            log_info(f"🔌 扫描端口: {self.port}")
            if self.subnet:
                log_info(f"🎯 指定网段: {self.subnet}")
            log_info("=" * 60)
        
        # 获取IP范围
        ip_list = get_network_range(self.local_ip, self.subnet)
        
        if not ip_list:
            if not silent:
                log_error("❌ 无法获取内网IP范围")
            return []
        
        # 排除本机
        ip_list = [ip for ip in ip_list if ip != self.local_ip]
        
        # 快速端口扫描
        start_time = time.time()
        open_ips = self.scan_ports_fast(ip_list, silent)
        scan_time = time.time() - start_time
        
        if not silent:
            log_info(f"✅ 端口扫描完成 ({scan_time:.1f}秒), 发现 {len(open_ips)} 个开放端口")
        
        if not open_ips:
            self._cached_nodes = []
            self._last_scan_time = current_time
            return []
        
        # 验证P2P节点
        nodes = await self.verify_p2p_nodes(open_ips)
        
        if not silent:
            if nodes:
                log_info(f"✅ 发现 {len(nodes)} 个P2P节点:")
                for node in nodes:
                    log_info(f"   - {node.ip}:{node.port} (共享 {node.file_count} 个文件)")
            else:
                log_info("ℹ️  未发现P2P节点")
            log_info("=" * 60)
            log_info("")
        
        # 更新缓存
        self._cached_nodes = nodes
        self._last_scan_time = current_time
        
        return nodes
    
    async def find_file_in_network(
        self, 
        file_hash: str, 
        silent: bool = True
    ) -> Optional[P2PNodeInfo]:
        """
        在内网中查找拥有指定文件的节点
        
        Args:
            file_hash: 文件哈希值
            silent: 是否静默模式
            
        Returns:
            P2PNodeInfo: 拥有该文件的节点，未找到返回None
        """
        nodes = await self.scan(silent=silent)
        
        for node in nodes:
            for file_info in node.files:
                if file_info.get('hash') == file_hash:
                    if not silent:
                        log_info(f"✅ 在 {node.ip}:{node.port} 找到文件")
                    return node
        
        return None
    
    def clear_cache(self):
        """清除缓存"""
        self._cached_nodes = []
        self._last_scan_time = 0
