# -*- coding: utf-8 -*-
"""
测试客户端任务处理

用于验证客户端代码是否正常工作
"""

import asyncio
import json
import sys
import os

# 添加路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'client'))

def test_task_message():
    """测试任务消息处理"""
    print("=" * 60)
    print("测试任务消息处理")
    print("=" * 60)
    
    # 模拟服务端发送的任务消息
    task_message = {
        "type": "task",
        "task_id": "test-task-001",
        "file_id": "test-file-001",
        "filename": "test.zip",
        "file_size": 104857600,  # 100MB
        "chunk_size": 1048576,   # 1MB
        "total_chunks": 100,
        "sha256": "abc123def456",
        # 新增的P2P字段
        "p2p_peers": [
            {
                "client_id": "client-001",
                "name": "测试客户端1",
                "ip": "192.168.1.100",
                "port": 9000
            }
        ],
        "batch_size": 3,
        "is_first_in_batch": False
    }
    
    print(f"任务消息: {json.dumps(task_message, indent=2, ensure_ascii=False)}")
    print()
    
    # 测试解析
    task_id = task_message.get("task_id")
    p2p_peers = task_message.get("p2p_peers", []) or []
    batch_size = task_message.get("batch_size", 1) or 1
    is_first_in_batch = task_message.get("is_first_in_batch", False)
    
    print(f"解析结果:")
    print(f"  task_id: {task_id}")
    print(f"  p2p_peers: {len(p2p_peers)} 个")
    print(f"  batch_size: {batch_size}")
    print(f"  is_first_in_batch: {is_first_in_batch}")
    print()
    
    # 测试没有P2P字段的消息（旧版本服务端）
    old_task_message = {
        "type": "task",
        "task_id": "test-task-002",
        "file_id": "test-file-002",
        "filename": "test2.zip",
        "file_size": 52428800,
        "chunk_size": 1048576,
        "total_chunks": 50,
        "sha256": "xyz789"
        # 没有P2P字段
    }
    
    print("测试旧版本消息（无P2P字段）:")
    p2p_peers_old = old_task_message.get("p2p_peers", []) or []
    batch_size_old = old_task_message.get("batch_size", 1) or 1
    
    print(f"  p2p_peers: {len(p2p_peers_old)} 个")
    print(f"  batch_size: {batch_size_old}")
    print()
    
    print("✅ 任务消息解析测试通过")
    print()


def test_download_task():
    """测试DownloadTask创建"""
    print("=" * 60)
    print("测试DownloadTask创建")
    print("=" * 60)
    
    try:
        from agent.downloader import DownloadTask
        
        task = DownloadTask(
            task_id="test-001",
            file_id="file-001",
            filename="test.zip",
            file_size=104857600,
            chunk_size=1048576,
            total_chunks=100,
            sha256="abc123"
        )
        
        print(f"创建成功:")
        print(f"  task_id: {task.task_id}")
        print(f"  filename: {task.filename}")
        print(f"  file_size: {task.file_size}")
        print()
        print("✅ DownloadTask创建测试通过")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    
    print()


def test_p2p_peer():
    """测试P2PPeer创建"""
    print("=" * 60)
    print("测试P2PPeer创建")
    print("=" * 60)
    
    try:
        from agent.p2p_client import P2PPeer
        
        peer = P2PPeer(
            client_id="client-001",
            ip="192.168.1.100",
            port=9000
        )
        
        print(f"创建成功:")
        print(f"  client_id: {peer.client_id}")
        print(f"  ip: {peer.ip}")
        print(f"  port: {peer.port}")
        print()
        print("✅ P2PPeer创建测试通过")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    
    print()


def test_config():
    """测试配置加载"""
    print("=" * 60)
    print("测试配置加载")
    print("=" * 60)
    
    try:
        from agent.config import settings
        
        print(f"配置加载成功:")
        print(f"  P2P_ENABLED: {settings.P2P_ENABLED}")
        print(f"  P2P_PORT: {settings.P2P_PORT}")
        print(f"  P2P_PRIORITY: {settings.P2P_PRIORITY}")
        print(f"  AUTO_UPDATE_ENABLED: {settings.AUTO_UPDATE_ENABLED}")
        print()
        print("✅ 配置加载测试通过")
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    
    print()


def test_imports():
    """测试导入"""
    print("=" * 60)
    print("测试模块导入")
    print("=" * 60)
    
    try:
        print("导入 ws_client...")
        from agent.ws_client import WebSocketClient
        print("  ✅ WebSocketClient 导入成功")
        
        print("导入 p2p_client...")
        from agent.p2p_client import P2PClient, P2PPeer
        print("  ✅ P2PClient, P2PPeer 导入成功")
        
        print("导入 p2p_server...")
        from agent.p2p_server import P2PServer
        print("  ✅ P2PServer 导入成功")
        
        print("导入 downloader...")
        from agent.downloader import FileDownloader, DownloadTask
        print("  ✅ FileDownloader, DownloadTask 导入成功")
        
        print()
        print("✅ 所有模块导入测试通过")
        
    except Exception as e:
        print(f"❌ 导入失败: {e}")
        import traceback
        traceback.print_exc()
    
    print()


if __name__ == "__main__":
    print()
    print("=" * 60)
    print("客户端代码测试")
    print("=" * 60)
    print()
    
    test_imports()
    test_config()
    test_download_task()
    test_p2p_peer()
    test_task_message()
    
    print("=" * 60)
    print("所有测试完成")
    print("=" * 60)
