# -*- coding: utf-8 -*-
"""
P2P 内网测试工具

用于测试P2P文件传输功能，无需服务端即可在内网间测试

使用方法：
1. 在设备A上运行服务端模式：python p2p_test_tool.py server
2. 在设备B上运行客户端模式：python p2p_test_tool.py client <设备A的IP>
3. 自动扫描内网P2P节点：python p2p_test_tool.py scan

功能：
- 服务端模式：启动P2P服务器，共享指定文件
- 客户端模式：从P2P服务器下载文件
- 扫描模式：自动扫描内网中的P2P节点
- 自动测试模式：在本机同时运行服务端和客户端进行测试
"""

import os
import sys
import asyncio
import argparse
import hashlib
import tempfile
import time
import socket
import ipaddress
import concurrent.futures
from pathlib import Path
from typing import List, Dict, Tuple

# 添加client目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'client'))

try:
    import aiohttp
    import aiofiles
    from aiohttp import web
except ImportError:
    print("请先安装依赖: pip install aiohttp aiofiles")
    sys.exit(1)


def get_local_ip():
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
            # 处理指定网段
            if '/' in subnet:
                # CIDR格式: 192.168.1.0/24
                network = ipaddress.ip_network(subnet, strict=False)
                return [str(ip) for ip in network.hosts()]
            
            elif '-' in subnet:
                # 范围格式: 192.168.1.1-192.168.1.100 或 192.168.1.1-100
                parts = subnet.split('-')
                if len(parts) == 2:
                    start_ip = parts[0].strip()
                    end_part = parts[1].strip()
                    
                    # 检查是否是简写格式 (192.168.1.1-100)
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
                # 简写格式: 192.168.1 -> 192.168.1.0/24
                parts = subnet.split('.')
                if len(parts) == 3:
                    network = ipaddress.ip_network(f"{subnet}.0/24", strict=False)
                    return [str(ip) for ip in network.hosts()]
                elif len(parts) == 4:
                    # 单个IP
                    return [subnet]
        
        # 默认：使用本机IP的网段
        ip_parts = local_ip.split('.')
        if len(ip_parts) != 4:
            return []
        
        # 生成同网段的IP列表 (假设是/24网段)
        base_ip = '.'.join(ip_parts[:3])
        ip_list = [f"{base_ip}.{i}" for i in range(1, 255)]
        
        return ip_list
    except Exception as e:
        print(f"解析网段失败: {e}")
        return []


def check_port_sync(ip: str, port: int, timeout: float = 0.5) -> bool:
    """
    同步检查端口是否开放
    
    Args:
        ip: IP地址
        port: 端口
        timeout: 超时时间
        
    Returns:
        bool: 端口是否开放
    """
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except:
        return False


async def check_p2p_server(ip: str, port: int, timeout: float = 2.0) -> Dict:
    """
    检查指定IP是否运行P2P服务器
    
    Args:
        ip: IP地址
        port: 端口
        timeout: 超时时间
        
    Returns:
        Dict: 服务器信息，如果不是P2P服务器则返回None
    """
    try:
        async with aiohttp.ClientSession() as session:
            url = f"http://{ip}:{port}/health"
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('status') == 'ok':
                        # 获取文件列表
                        files_url = f"http://{ip}:{port}/files"
                        async with session.get(files_url, timeout=aiohttp.ClientTimeout(total=timeout)) as files_response:
                            if files_response.status == 200:
                                files_data = await files_response.json()
                                return {
                                    'ip': ip,
                                    'port': port,
                                    'files': files_data.get('files', []),
                                    'file_count': len(files_data.get('files', []))
                                }
    except:
        pass
    return None


class NetworkScanner:
    """内网扫描器"""
    
    def __init__(self, port: int = 9000, timeout: float = 0.5, max_workers: int = 100, subnet: str = None):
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
    
    def scan_ports_fast(self, ip_list: List[str]) -> List[str]:
        """
        快速扫描端口（多线程）
        
        Args:
            ip_list: IP列表
            
        Returns:
            List[str]: 端口开放的IP列表
        """
        open_ips = []
        total = len(ip_list)
        
        print(f"🔍 快速扫描 {total} 个IP地址...")
        print(f"   端口: {self.port}")
        print(f"   超时: {self.timeout}秒")
        print()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_ip = {
                executor.submit(check_port_sync, ip, self.port, self.timeout): ip 
                for ip in ip_list
            }
            
            completed = 0
            for future in concurrent.futures.as_completed(future_to_ip):
                ip = future_to_ip[future]
                completed += 1
                
                # 显示进度
                if completed % 50 == 0 or completed == total:
                    print(f"   进度: {completed}/{total} ({completed*100//total}%)", end='\r')
                
                try:
                    if future.result():
                        open_ips.append(ip)
                except:
                    pass
        
        print()
        return open_ips
    
    async def verify_p2p_servers(self, ip_list: List[str]) -> List[Dict]:
        """
        验证P2P服务器
        
        Args:
            ip_list: 端口开放的IP列表
            
        Returns:
            List[Dict]: P2P服务器信息列表
        """
        if not ip_list:
            return []
        
        print(f"🔍 验证 {len(ip_list)} 个潜在P2P节点...")
        
        servers = []
        tasks = [check_p2p_server(ip, self.port) for ip in ip_list]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, dict) and result:
                servers.append(result)
        
        return servers
    
    async def scan(self) -> List[Dict]:
        """
        执行完整扫描
        
        Returns:
            List[Dict]: 发现的P2P服务器列表
        """
        print()
        print("=" * 60)
        print("🌐 P2P内网扫描")
        print("=" * 60)
        print(f"📍 本机IP: {self.local_ip}")
        print(f"🔌 扫描端口: {self.port}")
        if self.subnet:
            print(f"🎯 指定网段: {self.subnet}")
        print("=" * 60)
        print()
        
        # 获取IP范围
        ip_list = get_network_range(self.local_ip, self.subnet)
        
        if not ip_list:
            print("❌ 无法获取内网IP范围")
            return []
        
        # 排除本机
        ip_list = [ip for ip in ip_list if ip != self.local_ip]
        
        print(f"📊 待扫描IP数量: {len(ip_list)}")
        print()
        
        # 快速端口扫描
        start_time = time.time()
        open_ips = self.scan_ports_fast(ip_list)
        scan_time = time.time() - start_time
        
        print(f"✅ 端口扫描完成，耗时: {scan_time:.2f}秒")
        print(f"   发现 {len(open_ips)} 个IP的端口 {self.port} 开放")
        print()
        
        if not open_ips:
            print("❌ 未发现开放端口的设备")
            return []
        
        # 验证P2P服务器
        servers = await self.verify_p2p_servers(open_ips)
        
        return servers
    
    def print_results(self, servers: List[Dict]):
        """打印扫描结果"""
        print()
        print("=" * 60)
        print("📋 扫描结果")
        print("=" * 60)
        
        if not servers:
            print("❌ 未发现P2P节点")
            print()
            print("💡 提示:")
            print("   1. 确保其他设备已启动P2P服务端")
            print("   2. 确保防火墙允许端口 9000")
            print("   3. 确保设备在同一内网")
        else:
            print(f"✅ 发现 {len(servers)} 个P2P节点:")
            print()
            
            total_files = 0
            for i, server in enumerate(servers, 1):
                print(f"  {i}. {server['ip']}:{server['port']}")
                print(f"     共享文件数: {server['file_count']}")
                
                if server['files']:
                    for f in server['files'][:3]:  # 最多显示3个文件
                        print(f"       - {f['name']} ({format_size(f['size'])})")
                    if len(server['files']) > 3:
                        print(f"       ... 还有 {len(server['files']) - 3} 个文件")
                
                total_files += server['file_count']
                print()
            
            print(f"📊 统计: {len(servers)} 个节点, {total_files} 个文件")
        
        print("=" * 60)
        print()


def calculate_file_hash(file_path: str) -> str:
    """计算文件SHA256哈希"""
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            sha256.update(chunk)
    return sha256.hexdigest()


def format_size(bytes_size: int) -> str:
    """格式化文件大小"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} TB"


def format_speed(bytes_per_sec: float) -> str:
    """格式化速度"""
    return format_size(bytes_per_sec) + "/s"


def create_test_file(size_mb: int = 10) -> str:
    """创建测试文件"""
    test_dir = Path("p2p_test_files")
    test_dir.mkdir(exist_ok=True)
    
    file_path = test_dir / f"test_file_{size_mb}MB.bin"
    
    if file_path.exists():
        print(f"使用已存在的测试文件: {file_path}")
        return str(file_path)
    
    print(f"创建 {size_mb}MB 测试文件: {file_path}")
    
    # 创建随机数据文件
    chunk_size = 1024 * 1024  # 1MB
    with open(file_path, 'wb') as f:
        for i in range(size_mb):
            f.write(os.urandom(chunk_size))
            print(f"  进度: {i+1}/{size_mb} MB", end='\r')
    
    print(f"\n测试文件创建完成: {file_path}")
    return str(file_path)


class P2PTestServer:
    """P2P测试服务器"""
    
    def __init__(self, port: int = 9000, chunk_size: int = 1048576):
        self.port = port
        self.chunk_size = chunk_size
        self.files = {}  # {hash: path}
        self.app = web.Application()
        self.runner = None
        self._setup_routes()
    
    def _setup_routes(self):
        """设置路由"""
        self.app.router.add_get('/health', self.health_check)
        self.app.router.add_get('/files', self.list_files)
        self.app.router.add_get('/files/{file_hash}/info', self.file_info)
        self.app.router.add_get('/files/{file_hash}/chunk/{chunk_index}', self.download_chunk)
    
    async def health_check(self, request):
        """健康检查"""
        return web.json_response({
            'status': 'ok',
            'files': len(self.files),
            'port': self.port
        })
    
    async def list_files(self, request):
        """列出文件"""
        files_info = []
        for file_hash, file_path in self.files.items():
            if os.path.exists(file_path):
                stat = os.stat(file_path)
                files_info.append({
                    'hash': file_hash,
                    'name': os.path.basename(file_path),
                    'size': stat.st_size
                })
        return web.json_response({'files': files_info})
    
    async def file_info(self, request):
        """获取文件信息"""
        file_hash = request.match_info['file_hash']
        
        if file_hash not in self.files:
            return web.json_response({'error': 'File not found'}, status=404)
        
        file_path = self.files[file_hash]
        if not os.path.exists(file_path):
            return web.json_response({'error': 'File not exists'}, status=404)
        
        stat = os.stat(file_path)
        total_chunks = (stat.st_size + self.chunk_size - 1) // self.chunk_size
        
        return web.json_response({
            'hash': file_hash,
            'name': os.path.basename(file_path),
            'size': stat.st_size,
            'chunk_size': self.chunk_size,
            'total_chunks': total_chunks
        })
    
    async def download_chunk(self, request):
        """下载分片"""
        file_hash = request.match_info['file_hash']
        chunk_index = int(request.match_info['chunk_index'])
        
        if file_hash not in self.files:
            return web.json_response({'error': 'File not found'}, status=404)
        
        file_path = self.files[file_hash]
        if not os.path.exists(file_path):
            return web.json_response({'error': 'File not exists'}, status=404)
        
        file_size = os.path.getsize(file_path)
        start = chunk_index * self.chunk_size
        end = min(start + self.chunk_size, file_size)
        
        if start >= file_size:
            return web.json_response({'error': 'Invalid chunk index'}, status=400)
        
        async with aiofiles.open(file_path, 'rb') as f:
            await f.seek(start)
            chunk_data = await f.read(end - start)
        
        return web.Response(body=chunk_data, content_type='application/octet-stream')
    
    def add_file(self, file_path: str) -> str:
        """添加文件"""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        file_hash = calculate_file_hash(file_path)
        self.files[file_hash] = file_path
        
        file_size = os.path.getsize(file_path)
        print(f"✅ 添加文件到P2P共享:")
        print(f"   文件名: {os.path.basename(file_path)}")
        print(f"   大小: {format_size(file_size)}")
        print(f"   哈希: {file_hash[:16]}...")
        
        return file_hash
    
    async def start(self):
        """启动服务器"""
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        
        site = web.TCPSite(self.runner, '0.0.0.0', self.port)
        await site.start()
        
        local_ip = get_local_ip()
        print()
        print("=" * 60)
        print("🚀 P2P测试服务器已启动")
        print("=" * 60)
        print(f"📡 监听地址: 0.0.0.0:{self.port}")
        print(f"🌐 内网地址: {local_ip}:{self.port}")
        print(f"📁 共享文件数: {len(self.files)}")
        print("=" * 60)
        print()
        print("其他设备可以使用以下命令下载:")
        print(f"  python p2p_test_tool.py client {local_ip}")
        print()
    
    async def stop(self):
        """停止服务器"""
        if self.runner:
            await self.runner.cleanup()
        print("P2P服务器已停止")


class P2PTestClient:
    """P2P测试客户端"""
    
    def __init__(self, server_ip: str, server_port: int = 9000):
        self.server_ip = server_ip
        self.server_port = server_port
        self.base_url = f"http://{server_ip}:{server_port}"
        self.download_dir = Path("p2p_downloads")
        self.download_dir.mkdir(exist_ok=True)
    
    async def check_server(self) -> bool:
        """检查服务器是否可用"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/health",
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        print(f"✅ 服务器连接成功: {self.server_ip}:{self.server_port}")
                        print(f"   共享文件数: {data.get('files', 0)}")
                        return True
        except Exception as e:
            print(f"❌ 无法连接服务器: {e}")
        return False
    
    async def list_files(self) -> list:
        """获取文件列表"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/files") as response:
                    if response.status == 200:
                        data = await response.json()
                        return data.get('files', [])
        except Exception as e:
            print(f"获取文件列表失败: {e}")
        return []
    
    async def download_file(self, file_hash: str, filename: str = None) -> bool:
        """下载文件"""
        print()
        print("=" * 60)
        print("🔄 开始P2P下载")
        print("=" * 60)
        print(f"📡 服务器: {self.server_ip}:{self.server_port}")
        print(f"📁 文件哈希: {file_hash[:16]}...")
        
        try:
            async with aiohttp.ClientSession() as session:
                # 获取文件信息
                async with session.get(f"{self.base_url}/files/{file_hash}/info") as response:
                    if response.status != 200:
                        print(f"❌ 获取文件信息失败: {response.status}")
                        return False
                    
                    file_info = await response.json()
                
                file_size = file_info['size']
                chunk_size = file_info['chunk_size']
                total_chunks = file_info['total_chunks']
                filename = filename or file_info['name']
                
                print(f"📁 文件名: {filename}")
                print(f"📦 大小: {format_size(file_size)}")
                print(f"🔢 分片数: {total_chunks}")
                print("=" * 60)
                print()
                
                # 下载文件
                file_path = self.download_dir / filename
                temp_path = self.download_dir / f"{filename}.downloading"
                
                start_time = time.time()
                last_update_time = start_time
                last_downloaded = 0
                
                async with aiofiles.open(temp_path, 'wb') as f:
                    downloaded = 0
                    
                    for chunk_index in range(total_chunks):
                        # 下载分片
                        chunk_url = f"{self.base_url}/files/{file_hash}/chunk/{chunk_index}"
                        
                        async with session.get(chunk_url, timeout=aiohttp.ClientTimeout(total=60)) as chunk_response:
                            if chunk_response.status != 200:
                                print(f"❌ 下载分片 {chunk_index} 失败")
                                return False
                            
                            chunk_data = await chunk_response.read()
                            await f.write(chunk_data)
                            
                            downloaded += len(chunk_data)
                            progress = int((downloaded / file_size) * 100)
                            
                            # 每秒更新一次进度
                            current_time = time.time()
                            if current_time - last_update_time >= 1.0 or chunk_index == total_chunks - 1:
                                speed = (downloaded - last_downloaded) / (current_time - last_update_time)
                                eta = (file_size - downloaded) / speed if speed > 0 else 0
                                
                                print(
                                    f"⚡ 进度: {progress}% | "
                                    f"已下载: {format_size(downloaded)}/{format_size(file_size)} | "
                                    f"速度: {format_speed(speed)} | "
                                    f"剩余: {int(eta)}秒"
                                )
                                
                                last_update_time = current_time
                                last_downloaded = downloaded
                
                # 校验文件
                print()
                print("🔍 校验文件完整性...")
                downloaded_hash = calculate_file_hash(str(temp_path))
                
                if downloaded_hash != file_hash:
                    print(f"❌ 文件校验失败!")
                    print(f"   期望: {file_hash[:16]}...")
                    print(f"   实际: {downloaded_hash[:16]}...")
                    os.remove(temp_path)
                    return False
                
                print("✅ 文件校验通过")
                
                # 重命名
                if file_path.exists():
                    os.remove(file_path)
                os.rename(temp_path, file_path)
                
                # 统计
                total_time = time.time() - start_time
                avg_speed = file_size / total_time if total_time > 0 else 0
                
                print()
                print("=" * 60)
                print("✅ P2P下载成功!")
                print("=" * 60)
                print(f"📁 文件: {filename}")
                print(f"📦 大小: {format_size(file_size)}")
                print(f"⏱️  耗时: {total_time:.2f}秒")
                print(f"⚡ 平均速度: {format_speed(avg_speed)}")
                print(f"📂 保存位置: {file_path}")
                print("=" * 60)
                
                return True
                
        except Exception as e:
            print(f"❌ 下载失败: {e}")
            import traceback
            traceback.print_exc()
            return False


async def run_server(file_path: str = None, port: int = 9000, size_mb: int = 10):
    """运行服务端"""
    server = P2PTestServer(port=port)
    
    # 添加测试文件
    if file_path:
        if os.path.exists(file_path):
            server.add_file(file_path)
        else:
            print(f"文件不存在: {file_path}")
            return
    else:
        # 创建测试文件
        test_file = create_test_file(size_mb)
        server.add_file(test_file)
    
    await server.start()
    
    print("按 Ctrl+C 停止服务器...")
    print()
    
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\n正在停止服务器...")
    finally:
        await server.stop()


async def run_client(server_ip: str, port: int = 9000):
    """运行客户端"""
    client = P2PTestClient(server_ip, port)
    
    # 检查服务器
    if not await client.check_server():
        return
    
    # 获取文件列表
    files = await client.list_files()
    
    if not files:
        print("服务器上没有可下载的文件")
        return
    
    print()
    print("可下载的文件:")
    for i, f in enumerate(files, 1):
        print(f"  {i}. {f['name']} ({format_size(f['size'])})")
    print()
    
    # 下载第一个文件
    file_to_download = files[0]
    print(f"开始下载: {file_to_download['name']}")
    
    await client.download_file(file_to_download['hash'], file_to_download['name'])


async def run_local_test(size_mb: int = 10, port: int = 9000):
    """本地测试（同时运行服务端和客户端）"""
    print()
    print("=" * 60)
    print("🧪 P2P本地测试")
    print("=" * 60)
    print("将在本机同时运行服务端和客户端进行测试")
    print()
    
    # 创建测试文件
    test_file = create_test_file(size_mb)
    file_hash = calculate_file_hash(test_file)
    
    # 启动服务端
    server = P2PTestServer(port=port)
    server.add_file(test_file)
    await server.start()
    
    # 等待服务器启动
    await asyncio.sleep(1)
    
    # 运行客户端下载
    client = P2PTestClient("127.0.0.1", port)
    
    if await client.check_server():
        success = await client.download_file(file_hash)
        
        if success:
            print()
            print("=" * 60)
            print("🎉 P2P测试成功!")
            print("=" * 60)
            print("P2P功能正常工作，可以在内网间传输文件")
        else:
            print()
            print("❌ P2P测试失败")
    
    # 停止服务端
    await server.stop()


async def run_scan(port: int = 9000, timeout: float = 0.5, subnet: str = None):
    """扫描内网P2P节点"""
    scanner = NetworkScanner(port=port, timeout=timeout, subnet=subnet)
    servers = await scanner.scan()
    scanner.print_results(servers)
    
    # 如果发现节点，询问是否下载
    if servers:
        print("💡 使用以下命令从节点下载文件:")
        for server in servers:
            print(f"   python p2p_test_tool.py client {server['ip']}")
        print()
    
    return servers


async def run_scan_and_download(port: int = 9000, subnet: str = None):
    """扫描并自动下载"""
    scanner = NetworkScanner(port=port, subnet=subnet)
    servers = await scanner.scan()
    scanner.print_results(servers)
    
    if not servers:
        return
    
    # 找到有文件的节点
    servers_with_files = [s for s in servers if s['file_count'] > 0]
    
    if not servers_with_files:
        print("❌ 所有节点都没有共享文件")
        return
    
    # 选择第一个有文件的节点
    server = servers_with_files[0]
    print(f"🔄 自动连接到: {server['ip']}:{server['port']}")
    
    # 下载文件
    client = P2PTestClient(server['ip'], server['port'])
    
    if await client.check_server():
        files = await client.list_files()
        if files:
            # 下载第一个文件
            file_to_download = files[0]
            print(f"📥 下载文件: {file_to_download['name']}")
            await client.download_file(file_to_download['hash'], file_to_download['name'])


def main():
    parser = argparse.ArgumentParser(
        description='P2P内网测试工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 本地测试（推荐先运行这个）
  python p2p_test_tool.py test
  
  # 扫描内网P2P节点（自动检测网段）
  python p2p_test_tool.py scan
  
  # 扫描指定网段
  python p2p_test_tool.py scan -n 192.168.1.0/24
  python p2p_test_tool.py scan -n 192.168.1          # 等同于 192.168.1.0/24
  python p2p_test_tool.py scan -n 192.168.1.1-100    # 扫描 1-100
  python p2p_test_tool.py scan -n 10.0.0.1-10.0.0.50 # 扫描范围
  
  # 扫描并自动下载
  python p2p_test_tool.py scan --auto
  
  # 在设备A上启动服务端
  python p2p_test_tool.py server
  
  # 在设备A上启动服务端，共享指定文件
  python p2p_test_tool.py server -f /path/to/file.zip
  
  # 在设备B上连接设备A下载
  python p2p_test_tool.py client 192.168.1.100
  
  # 指定端口
  python p2p_test_tool.py server -p 9001
  python p2p_test_tool.py client 192.168.1.100 -p 9001
  python p2p_test_tool.py scan -p 9001

网段格式说明:
  CIDR格式:    192.168.1.0/24  (扫描254个IP)
  简写格式:    192.168.1       (等同于 192.168.1.0/24)
  范围格式:    192.168.1.1-100 (扫描1到100)
  完整范围:    192.168.1.1-192.168.1.100
"""
    )
    
    subparsers = parser.add_subparsers(dest='mode', help='运行模式')
    
    # 服务端模式
    server_parser = subparsers.add_parser('server', help='启动P2P服务端')
    server_parser.add_argument('-f', '--file', help='要共享的文件路径')
    server_parser.add_argument('-p', '--port', type=int, default=9000, help='监听端口 (默认: 9000)')
    server_parser.add_argument('-s', '--size', type=int, default=10, help='测试文件大小MB (默认: 10)')
    
    # 客户端模式
    client_parser = subparsers.add_parser('client', help='启动P2P客户端')
    client_parser.add_argument('server_ip', help='服务端IP地址')
    client_parser.add_argument('-p', '--port', type=int, default=9000, help='服务端端口 (默认: 9000)')
    
    # 本地测试模式
    test_parser = subparsers.add_parser('test', help='本地测试')
    test_parser.add_argument('-s', '--size', type=int, default=10, help='测试文件大小MB (默认: 10)')
    test_parser.add_argument('-p', '--port', type=int, default=9000, help='测试端口 (默认: 9000)')
    
    # 扫描模式
    scan_parser = subparsers.add_parser('scan', help='扫描内网P2P节点')
    scan_parser.add_argument('-p', '--port', type=int, default=9000, help='扫描端口 (默认: 9000)')
    scan_parser.add_argument('-t', '--timeout', type=float, default=0.5, help='连接超时秒数 (默认: 0.5)')
    scan_parser.add_argument('-n', '--network', '--subnet', dest='subnet', help='指定网段 (如: 192.168.1.0/24, 192.168.1, 192.168.1.1-100)')
    scan_parser.add_argument('--auto', action='store_true', help='自动下载发现的文件')
    
    args = parser.parse_args()
    
    if not args.mode:
        parser.print_help()
        return
    
    if args.mode == 'server':
        asyncio.run(run_server(args.file, args.port, args.size))
    elif args.mode == 'client':
        asyncio.run(run_client(args.server_ip, args.port))
    elif args.mode == 'test':
        asyncio.run(run_local_test(args.size, args.port))
    elif args.mode == 'scan':
        if args.auto:
            asyncio.run(run_scan_and_download(args.port, args.subnet))
        else:
            asyncio.run(run_scan(args.port, args.timeout, args.subnet))


if __name__ == '__main__':
    main()
