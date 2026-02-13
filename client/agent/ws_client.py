# -*- coding: utf-8 -*-
"""
WebSocket 客户端模块

与服务端建立持久连接，接收任务推送，上报状态
"""

import json
import asyncio
import websockets
from typing import Optional, Callable
from datetime import datetime

from agent.config import settings
from agent.downloader import FileDownloader, DownloadTask
from agent.utils import log_info, log_warning, log_error
from agent.p2p_server import P2PServer
from agent.p2p_client import P2PClient, P2PPeer
from agent.updater import ClientUpdater, ConfigUpdater


class WebSocketClient:
    """
    WebSocket 客户端
    
    自动连接、断线重连、心跳保活
    """
    
    def __init__(self):
        """
        初始化 WebSocket 客户端
        """
        self.client_id = settings.CLIENT_ID
        self.client_token = settings.CLIENT_TOKEN
        self.ws_url = settings.WS_URL.rstrip('/')
        
        # WebSocket 连接
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
        self.connected = False
        
        # 下载器
        self.downloader = FileDownloader(
            server_url=settings.SERVER_URL,
            on_progress=self._on_download_progress,
            on_complete=self._on_download_complete,
            on_error=self._on_download_error
        )
        
        # P2P 服务器和客户端
        self.p2p_server = None
        self.p2p_client = None
        if settings.P2P_ENABLED:
            self.p2p_server = P2PServer()
            self.p2p_client = P2PClient()
            log_info("P2P功能已启用")
        
        # 更新器
        self.updater = None
        self.config_updater = None
        if settings.AUTO_UPDATE_ENABLED:
            self.updater = ClientUpdater()
            self.config_updater = ConfigUpdater()
            log_info("自动更新功能已启用")
        
        # 当前任务
        self.current_tasks: dict = {}
        
        # 控制标志
        self.running = False
        self.reconnect_delay = settings.RECONNECT_DELAY
    
    async def connect(self):
        """
        建立 WebSocket 连接
        """
        # 构建连接URL（带认证令牌）
        url = f"{self.ws_url}/ws/{self.client_id}?token={self.client_token}"
        
        try:
            log_info(f"正在连接服务端: {self.ws_url}")
            
            self.websocket = await websockets.connect(
                url,
                ping_interval=settings.HEARTBEAT_INTERVAL,
                ping_timeout=10,
                close_timeout=5
            )
            
            self.connected = True
            log_info("WebSocket 连接成功！")
            
        except Exception as e:
            self.connected = False
            log_error(f"WebSocket 连接失败: {e}")
            raise
    
    async def disconnect(self):
        """
        断开 WebSocket 连接
        """
        if self.websocket:
            await self.websocket.close()
            self.websocket = None
        self.connected = False
        log_info("WebSocket 连接已断开")
    
    async def send_message(self, message: dict):
        """
        发送消息到服务端
        
        Args:
            message: 消息内容（字典）
        """
        if not self.connected or not self.websocket:
            log_warning("未连接，无法发送消息")
            return
        
        try:
            await self.websocket.send(json.dumps(message))
        except Exception as e:
            log_error(f"发送消息失败: {e}")
    
    async def send_status(
        self,
        task_id: str,
        status: str,
        progress: int = 0,
        message: str = None
    ):
        """
        发送任务状态更新
        
        Args:
            task_id: 任务ID
            status: 状态
            progress: 进度
            message: 附加消息
        """
        status_message = {
            "type": "status",
            "task_id": task_id,
            "status": status,
            "progress": progress
        }
        
        if message:
            status_message["message"] = message
        
        await self.send_message(status_message)
    
    async def send_heartbeat(self):
        """
        发送心跳消息
        """
        heartbeat = {
            "type": "heartbeat",
            "timestamp": int(datetime.utcnow().timestamp())
        }
        await self.send_message(heartbeat)
    
    async def _handle_message(self, message_str: str):
        """
        处理收到的消息
        
        Args:
            message_str: JSON 消息字符串
        """
        try:
            message = json.loads(message_str)
            msg_type = message.get("type")
            
            if msg_type == "task":
                # 收到新任务
                await self._handle_task_message(message)
            
            elif msg_type == "heartbeat":
                # 心跳响应
                log_info("收到心跳响应")
            
            elif msg_type == "pong":
                # Pong 响应
                pass
            
            elif msg_type == "peer_list":
                # 收到P2P节点列表
                await self._handle_peer_list(message)
            
            elif msg_type == "p2p_available":
                # 收到P2P节点可用通知
                await self._handle_p2p_available(message)
            
            elif msg_type == "update_notification":
                # 收到更新通知
                await self._handle_update_notification(message)
            
            elif msg_type == "config_update":
                # 收到配置更新
                await self._handle_config_update(message)
            
            else:
                log_warning(f"未知消息类型: {msg_type}")
                
        except json.JSONDecodeError:
            log_error(f"无效的 JSON 消息: {message_str}")
        except Exception as e:
            log_error(f"处理消息失败: {e}")
            import traceback
            log_error(traceback.format_exc())
    
    async def _handle_task_message(self, message: dict):
        """
        处理任务消息
        
        实现智能下载策略：
        1. 先查询是否有P2P节点有该文件，有则从P2P下载
        2. 如果是单个设备传输，直接从服务器下载
        3. 如果是多设备同时传输且没有P2P节点，第一个从服务器下载，其他等待P2P
        
        Args:
            message: 任务消息
        """
        try:
            task_id = message.get("task_id")
            p2p_peers = message.get("p2p_peers", []) or []  # 确保不是None
            batch_size = message.get("batch_size", 1) or 1
            is_first_in_batch = message.get("is_first_in_batch", False)
            
            file_size = message.get('file_size', 0) or 0
            total_chunks = message.get('total_chunks', 0) or 0
            
            log_info("")
            log_info("=" * 70)
            log_info(f"📥 收到新的下载任务")
            log_info("=" * 70)
            log_info(f"📋 任务ID: {task_id}")
            log_info(f"📁 文件名: {message.get('filename')}")
            log_info(f"📦 文件大小: {self._format_size(file_size)}")
            log_info(f"🔢 分片数: {total_chunks}")
            log_info(f"🖥️  同批次设备数: {batch_size}")
            
            if p2p_peers:
                log_info(f"🔗 可用P2P节点: {len(p2p_peers)} 个")
                for i, peer in enumerate(p2p_peers, 1):
                    log_info(f"   {i}. {peer.get('name', '未知')} ({peer.get('ip')}:{peer.get('port')})")
            else:
                log_info(f"🔗 可用P2P节点: 无")
            
            log_info("=" * 70)
            log_info("")
            
            # 创建下载任务
            download_task = DownloadTask(
                task_id=task_id,
                file_id=message.get("file_id"),
                filename=message.get("filename"),
                file_size=file_size,
                chunk_size=message.get("chunk_size", 1048576),
                total_chunks=total_chunks,
                sha256=message.get("sha256", "")
            )
            
            # 保存任务和P2P信息
            self.current_tasks[task_id] = {
                'task': download_task,
                'p2p_peers': p2p_peers,
                'batch_size': batch_size,
                'is_first_in_batch': is_first_in_batch,
                'waiting_for_p2p': False
            }
            
            # 发送开始状态
            await self.send_status(task_id, "downloading", 0)
            
            # 异步执行下载（使用智能策略）
            asyncio.create_task(self._execute_smart_download(task_id))
            
        except Exception as e:
            log_error(f"处理任务消息失败: {e}")
            import traceback
            log_error(traceback.format_exc())
    
    def _format_size(self, bytes_size: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.2f} {unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.2f} TB"
    
    async def _execute_smart_download(self, task_id: str):
        """
        执行智能下载策略
        
        策略：
        1. 如果服务端推送了P2P节点列表 -> 从P2P下载
        2. 如果没有推送但启用了自动扫描 -> 扫描内网查找P2P节点
        3. 如果是单设备传输 -> 直接从服务器下载
        4. 如果是多设备同时传输且无P2P节点：
           - 第一个设备从服务器下载
           - 其他设备等待或直接下载
        
        Args:
            task_id: 任务ID
        """
        task_info = self.current_tasks.get(task_id)
        if not task_info:
            log_error(f"任务不存在: {task_id}")
            return
        
        task = task_info['task']
        p2p_peers = task_info.get('p2p_peers') or []
        batch_size = task_info.get('batch_size', 1) or 1
        is_first_in_batch = task_info.get('is_first_in_batch', False)
        
        try:
            success = False
            
            # 策略1: 如果服务端推送了P2P节点，优先从P2P下载
            if p2p_peers and self.p2p_client and settings.P2P_ENABLED:
                log_info("")
                log_info("=" * 70)
                log_info("🔄 下载策略: P2P内网传输 (服务端推送节点)")
                log_info("=" * 70)
                log_info(f"💡 服务端推送了 {len(p2p_peers)} 个P2P节点")
                log_info("💡 将从内网P2P节点下载，速度更快且节省服务器带宽")
                log_info("=" * 70)
                log_info("")
                
                # 更新P2P客户端的节点列表
                for peer in p2p_peers:
                    self.p2p_client.add_peer(
                        peer['client_id'],
                        peer['ip'],
                        peer['port']
                    )
                
                # 尝试P2P下载
                try:
                    success = await self._try_p2p_download(task, p2p_peers)
                except Exception as e:
                    log_error(f"P2P下载异常: {e}")
                    success = False
                
                if success:
                    await self._on_download_success(task)
                    return
                else:
                    log_warning("⚠️  P2P下载失败，尝试自动扫描内网...")
            
            # 策略2: 如果启用了自动扫描，扫描内网查找P2P节点
            if self.p2p_client and settings.P2P_ENABLED and getattr(settings, 'P2P_AUTO_SCAN', True):
                if not p2p_peers:  # 服务端没有推送节点
                    log_info("")
                    log_info("=" * 70)
                    log_info("🔍 下载策略: 自动扫描内网P2P节点")
                    log_info("=" * 70)
                    log_info("💡 服务端未推送P2P节点，启动内网自动扫描...")
                    log_info("=" * 70)
                    log_info("")
                
                # 使用自动扫描查找文件
                try:
                    scanned_peer = await self.p2p_client.find_file_by_auto_scan(task.sha256)
                    
                    if scanned_peer:
                        log_info("")
                        log_info("=" * 70)
                        log_info("🔄 下载策略: P2P内网传输 (自动扫描发现)")
                        log_info("=" * 70)
                        log_info(f"✅ 通过内网扫描找到节点: {scanned_peer.ip}:{scanned_peer.port}")
                        log_info("💡 将从内网P2P节点下载")
                        log_info("=" * 70)
                        log_info("")
                        
                        # 尝试从扫描到的节点下载
                        success = await self._try_p2p_download(task, [{
                            'client_id': scanned_peer.client_id,
                            'ip': scanned_peer.ip,
                            'port': scanned_peer.port,
                            'name': f'扫描节点 {scanned_peer.ip}'
                        }])
                        
                        if success:
                            await self._on_download_success(task)
                            return
                        else:
                            log_warning("⚠️  P2P下载失败，回退到服务器下载")
                except Exception as e:
                    log_warning(f"自动扫描异常: {e}")
            
            # 策略3: 单设备传输或无P2P配置，直接从服务器下载
            if batch_size <= 1 or not settings.P2P_ENABLED:
                log_info("")
                log_info("=" * 70)
                log_info("📡 下载策略: 服务器直接下载")
                log_info("=" * 70)
                log_info("💡 直接从服务器下载")
                log_info("=" * 70)
                log_info("")
                
                success = await self.downloader.download_file(task)
                
                if success:
                    await self._on_download_success(task)
                else:
                    await self.send_status(
                        task.task_id, "failed",
                        task.downloaded_chunks * 100 // task.total_chunks if task.total_chunks > 0 else 0,
                        task.error_message or "下载失败"
                    )
                return
            
            # 策略4: 多设备同时传输，无P2P节点
            if batch_size > 1:
                if is_first_in_batch:
                    # 第一个设备从服务器下载
                    log_info("")
                    log_info("=" * 70)
                    log_info("📡 下载策略: 首台设备从服务器下载")
                    log_info("=" * 70)
                    log_info(f"💡 同批次共 {batch_size} 台设备需要此文件")
                    log_info("💡 您是第一台设备，将从服务器下载")
                    log_info("💡 下载完成后，其他设备将从您这里P2P下载")
                    log_info("=" * 70)
                    log_info("")
                    
                    success = await self.downloader.download_file(task)
                    
                    if success:
                        await self._on_download_success(task)
                    else:
                        await self.send_status(
                            task.task_id, "failed",
                            task.downloaded_chunks * 100 // task.total_chunks if task.total_chunks > 0 else 0,
                            task.error_message or "下载失败"
                        )
                    return
                else:
                    # 其他设备：直接从服务器下载
                    log_info("")
                    log_info("=" * 70)
                    log_info("📡 下载策略: 服务器下载")
                    log_info("=" * 70)
                    log_info(f"💡 同批次共 {batch_size} 台设备需要此文件")
                    log_info("💡 从服务器下载")
                    log_info("=" * 70)
                    log_info("")
                    
                    success = await self.downloader.download_file(task)
                    
                    if success:
                        await self._on_download_success(task)
                    else:
                        await self.send_status(
                            task.task_id, "failed",
                            task.downloaded_chunks * 100 // task.total_chunks if task.total_chunks > 0 else 0,
                            task.error_message or "下载失败"
                        )
                    return
            
            # 默认：从服务器下载
            log_info("")
            log_info("=" * 70)
            log_info("📡 下载策略: 服务器下载")
            log_info("=" * 70)
            log_info("")
            
            success = await self.downloader.download_file(task)
            
            if success:
                await self._on_download_success(task)
            else:
                await self.send_status(
                    task.task_id, "failed",
                    task.downloaded_chunks * 100 // task.total_chunks if task.total_chunks > 0 else 0,
                    task.error_message or "下载失败"
                )
                    
        except Exception as e:
            log_error(f"下载执行异常: {e}")
            import traceback
            log_error(traceback.format_exc())
            await self.send_status(task.task_id, "failed", 0, str(e))
        
        finally:
            # 清理任务
            if task_id in self.current_tasks:
                del self.current_tasks[task_id]
    
    async def _try_p2p_download(self, task: DownloadTask, peers: list) -> bool:
        """
        尝试从P2P节点下载
        
        Args:
            task: 下载任务
            peers: P2P节点列表
            
        Returns:
            bool: 是否下载成功
        """
        if not self.p2p_client:
            return False
        
        for peer in peers:
            log_info(f"🔄 尝试从P2P节点下载: {peer.get('name', '未知')} ({peer['ip']}:{peer['port']})")
            
            try:
                # 创建P2P节点对象
                p2p_peer = P2PPeer(
                    client_id=peer['client_id'],
                    ip=peer['ip'],
                    port=peer['port']
                )
                
                # 创建进度回调
                task_id = task.task_id
                ws_client = self
                
                async def progress_callback(progress):
                    try:
                        await ws_client.send_status(task_id, "downloading", progress)
                    except Exception as e:
                        log_warning(f"发送进度失败: {e}")
                
                success = await self.p2p_client.download_from_peer(
                    p2p_peer,
                    task.sha256,
                    task.filename,
                    task.sha256,
                    progress_callback
                )
                
                if success:
                    return True
                    
            except Exception as e:
                log_warning(f"从节点 {peer['ip']} 下载失败: {e}")
                import traceback
                log_warning(traceback.format_exc())
                continue
        
        return False
    
    async def _on_download_success(self, task: DownloadTask):
        """
        下载成功后的处理
        
        Args:
            task: 下载任务
        """
        await self.send_status(task.task_id, "completed", 100)
        
        # 下载完成后，添加到P2P共享
        if self.p2p_server:
            file_path = self.downloader.get_download_path(task.filename)
            self.p2p_server.add_file(file_path)
            
            log_info("")
            log_info("=" * 70)
            log_info("✅ 文件已添加到P2P共享")
            log_info("=" * 70)
            log_info(f"📁 文件: {task.filename}")
            log_info("💡 其他设备现在可以从您这里下载此文件")
            log_info("=" * 70)
            log_info("")
    
    async def _handle_p2p_available(self, message: dict):
        """
        处理P2P节点可用通知
        
        当其他设备下载完成后，服务器会通知等待的设备
        
        Args:
            message: P2P可用通知消息
        """
        file_hash = message.get('file_hash')
        file_id = message.get('file_id')
        peer = message.get('peer', {})
        
        log_info("")
        log_info("=" * 70)
        log_info("📡 收到P2P节点可用通知")
        log_info("=" * 70)
        log_info(f"🖥️  新节点: {peer.get('name', '未知')} ({peer.get('ip')}:{peer.get('port')})")
        log_info("=" * 70)
        log_info("")
        
        # 更新等待中的任务
        for task_id, task_info in self.current_tasks.items():
            task = task_info.get('task')
            if task and task.sha256 == file_hash and task_info.get('waiting_for_p2p'):
                # 添加新的P2P节点
                if 'p2p_peers' not in task_info:
                    task_info['p2p_peers'] = []
                task_info['p2p_peers'].append(peer)
                
                log_info(f"✅ 任务 {task_id} 现在可以使用P2P下载")
                break
        
        # 同时更新P2P客户端的节点列表
        if self.p2p_client and peer:
            self.p2p_client.add_peer(
                peer['client_id'],
                peer['ip'],
                peer['port']
            )
    
    async def _on_download_progress(self, task_id: str, progress: int):
        """
        下载进度回调
        
        Args:
            task_id: 任务ID
            progress: 进度
        """
        await self.send_status(task_id, "downloading", progress)
    
    async def _on_download_complete(self, task_id: str):
        """
        下载完成回调
        
        Args:
            task_id: 任务ID
        """
        log_info(f"任务完成: {task_id}")
    
    async def _on_download_error(self, task_id: str, error: str):
        """
        下载错误回调
        
        Args:
            task_id: 任务ID
            error: 错误信息
        """
        log_error(f"任务失败: {task_id}, 错误: {error}")
    
    async def run(self):
        """
        运行客户端（主循环）
        
        自动连接、接收消息、断线重连
        """
        self.running = True
        
        # 启动后台任务
        background_tasks = await self.start_background_tasks()
        
        while self.running:
            try:
                # 建立连接
                await self.connect()
                
                # 消息接收循环
                async for message in self.websocket:
                    await self._handle_message(message)
                    
            except websockets.exceptions.ConnectionClosed as e:
                log_warning(f"连接已关闭: {e}")
            except Exception as e:
                log_error(f"连接错误: {e}")
            finally:
                self.connected = False
            
            # 断线重连
            if self.running:
                log_info(f"将在 {self.reconnect_delay} 秒后重连...")
                await asyncio.sleep(self.reconnect_delay)
        
        # 停止后台任务
        for task in background_tasks:
            task.cancel()
        
        # 停止P2P服务器
        await self.stop_p2p_server()
    
    def stop(self):
        """
        停止客户端
        """
        self.running = False
        log_info("客户端正在停止...")
    
    async def _handle_peer_list(self, message: dict):
        """
        处理P2P节点列表消息
        
        Args:
            message: 节点列表消息
        """
        if not self.p2p_client:
            return
        
        peers = message.get("peers", [])
        
        if len(peers) > 0:
            log_info("")
            log_info("=" * 70)
            log_info(f"📡 收到P2P节点列表更新")
            log_info("=" * 70)
            log_info(f"🖥️  可用节点数: {len(peers)} 个")
            log_info("")
            
            # 更新节点列表
            for i, peer_info in enumerate(peers, 1):
                self.p2p_client.add_peer(
                    peer_info['client_id'],
                    peer_info['ip'],
                    peer_info['port']
                )
                log_info(f"  {i}. 设备ID: {peer_info['client_id'][:8]}... | IP: {peer_info['ip']}:{peer_info['port']}")
            
            log_info("")
            log_info("💡 这些设备可用于P2P文件传输")
            log_info("=" * 70)
            log_info("")
        else:
            log_info("📡 收到P2P节点列表更新: 当前无可用节点")
    
    async def _handle_update_notification(self, message: dict):
        """
        处理更新通知消息
        
        Args:
            message: 更新通知消息
        """
        if not self.updater:
            log_warning("收到更新通知，但自动更新功能未启用")
            return
        
        version = message.get('version', '未知版本')
        changelog = message.get('changelog', '')
        force_update = message.get('force_update', False)
        
        log_info("="*60)
        log_info("📢 收到服务器推送的更新通知")
        log_info("="*60)
        log_info(f"  新版本: {version}")
        log_info(f"  当前版本: {self.updater.current_version}")
        if changelog:
            log_info(f"  更新说明: {changelog}")
        if force_update:
            log_info("  ⚠️  这是强制更新")
        log_info("="*60)
        
        # 执行自动更新
        if settings.AUTO_UPDATE_ENABLED:
            log_info("开始自动更新流程...")
            asyncio.create_task(self.updater.auto_update())
        else:
            log_info("自动更新已禁用，请手动更新")
    
    async def _handle_config_update(self, message: dict):
        """
        处理配置更新消息
        
        Args:
            message: 配置更新消息
        """
        if not self.config_updater:
            log_warning("收到配置更新通知，但配置同步功能未启用")
            return
        
        config_keys = message.get('config_keys', [])
        
        log_info("="*60)
        log_info("⚙️  收到服务器推送的配置更新通知")
        log_info("="*60)
        if config_keys:
            log_info(f"  更新的配置项: {', '.join(config_keys)}")
        else:
            log_info("  全量配置更新")
        log_info("="*60)
        
        # 获取并应用新配置
        log_info("正在从服务器获取最新配置...")
        config_data = await self.config_updater.fetch_latest_config()
        if config_data:
            log_info("正在应用新配置...")
            success = await self.config_updater.apply_config(config_data)
            if success:
                log_info("✅ 配置更新成功")
            else:
                log_error("❌ 配置更新失败")
        else:
            log_error("❌ 获取配置失败")
    
    async def start_p2p_server(self):
        """启动P2P服务器"""
        if self.p2p_server:
            await self.p2p_server.start()
            
            # 通知服务器P2P端口
            await self.send_message({
                'type': 'p2p_info',
                'port': self.p2p_server.port
            })
    
    async def stop_p2p_server(self):
        """停止P2P服务器"""
        if self.p2p_server:
            await self.p2p_server.stop()
    
    async def start_background_tasks(self):
        """启动后台任务"""
        tasks = []
        
        # P2P服务器
        if self.p2p_server:
            tasks.append(asyncio.create_task(self.start_p2p_server()))
        
        # 配置同步
        if self.config_updater and settings.CONFIG_SYNC_INTERVAL > 0:
            tasks.append(asyncio.create_task(
                self.config_updater.watch_config_changes(settings.CONFIG_SYNC_INTERVAL)
            ))
        
        # 更新检查
        if self.updater and settings.UPDATE_CHECK_INTERVAL > 0:
            tasks.append(asyncio.create_task(self._periodic_update_check()))
        
        return tasks
    
    async def _periodic_update_check(self):
        """定期检查更新"""
        while self.running:
            try:
                await asyncio.sleep(settings.UPDATE_CHECK_INTERVAL)
                
                update_info = await self.updater.check_update()
                if update_info:
                    log_info(f"发现新版本: {update_info['version']}")
                    # 可以在这里添加用户确认逻辑
                    
            except Exception as e:
                log_error(f"更新检查异常: {e}")

