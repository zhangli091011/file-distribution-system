# -*- coding: utf-8 -*-
"""
P2P 功能测试脚本

测试P2P服务器和客户端的基本功能
"""

import asyncio
import sys
import os
from pathlib import Path

# 添加客户端模块到路径
sys.path.insert(0, str(Path(__file__).parent / "client"))

from agent.p2p_server import P2PServer
from agent.p2p_client import P2PClient, P2PPeer


async def test_p2p_server():
    """测试P2P服务器"""
    print("\n" + "=" * 60)
    print("测试 P2P 服务器")
    print("=" * 60)
    
    # 创建测试文件
    test_file = Path("test_file.txt")
    test_file.write_text("这是一个测试文件，用于P2P传输测试。\n" * 100)
    
    # 启动P2P服务器
    server = P2PServer(port=9001)
    await server.start()
    
    # 添加测试文件
    file_hash = server.add_file(str(test_file))
    print(f"\n✓ 文件已添加到P2P共享")
    print(f"  文件哈希: {file_hash}")
    
    # 获取统计信息
    stats = server.get_stats()
    print(f"\n✓ P2P服务器统计:")
    print(f"  监听端口: {stats['port']}")
    print(f"  共享文件数: {stats['available_files']}")
    print(f"  活跃传输: {stats['active_transfers']}")
    
    # 保持服务器运行一段时间
    print(f"\n✓ P2P服务器正在运行...")
    print(f"  访问 http://localhost:9001/health 查看状态")
    print(f"  访问 http://localhost:9001/files 查看文件列表")
    print(f"\n按 Ctrl+C 停止服务器")
    
    try:
        await asyncio.sleep(3600)  # 运行1小时
    except KeyboardInterrupt:
        print("\n\n正在停止服务器...")
    
    # 停止服务器
    await server.stop()
    
    # 清理测试文件
    test_file.unlink()
    
    print("✓ 测试完成")


async def test_p2p_client():
    """测试P2P客户端"""
    print("\n" + "=" * 60)
    print("测试 P2P 客户端")
    print("=" * 60)
    
    # 创建P2P客户端
    client = P2PClient()
    
    # 添加测试节点
    client.add_peer("test-peer-1", "localhost", 9001)
    print(f"\n✓ 已添加测试节点")
    
    # 检查节点健康
    peer = client.peers["test-peer-1"]
    is_healthy = await client.check_peer_health(peer)
    print(f"\n✓ 节点健康检查: {'在线' if is_healthy else '离线'}")
    
    if is_healthy:
        # 获取节点文件列表
        files = await client.get_peer_files(peer)
        print(f"\n✓ 节点文件列表 ({len(files)} 个文件):")
        for file_info in files:
            print(f"  - {file_info['name']}")
            print(f"    大小: {file_info['size']} bytes")
            print(f"    哈希: {file_info['hash'][:16]}...")
    
    # 获取统计信息
    stats = client.get_stats()
    print(f"\n✓ P2P客户端统计:")
    print(f"  总节点数: {stats['total_peers']}")
    print(f"  可用节点: {stats['available_peers']}")
    
    print("\n✓ 测试完成")


async def test_p2p_download():
    """测试P2P下载"""
    print("\n" + "=" * 60)
    print("测试 P2P 下载")
    print("=" * 60)
    
    # 创建测试文件
    test_file = Path("test_download_source.txt")
    test_content = "这是一个测试文件，用于P2P下载测试。\n" * 1000
    test_file.write_text(test_content)
    
    # 启动P2P服务器
    print("\n[1/4] 启动P2P服务器...")
    server = P2PServer(port=9002)
    await server.start()
    
    # 添加文件到服务器
    print("[2/4] 添加文件到P2P共享...")
    file_hash = server.add_file(str(test_file))
    print(f"  文件哈希: {file_hash[:16]}...")
    
    # 创建P2P客户端
    print("[3/4] 创建P2P客户端并下载文件...")
    client = P2PClient()
    client.add_peer("test-server", "localhost", 9002)
    
    # 下载文件
    download_path = Path("downloads")
    download_path.mkdir(exist_ok=True)
    
    success = await client.download_from_peer(
        client.peers["test-server"],
        file_hash,
        "downloaded_file.txt",
        on_progress=lambda p: print(f"  下载进度: {p}%")
    )
    
    if success:
        print("\n✓ 文件下载成功！")
        
        # 验证文件内容
        downloaded_file = download_path / "downloaded_file.txt"
        if downloaded_file.exists():
            downloaded_content = downloaded_file.read_text()
            if downloaded_content == test_content:
                print("✓ 文件内容校验通过")
            else:
                print("✗ 文件内容校验失败")
            
            # 清理下载的文件
            downloaded_file.unlink()
    else:
        print("\n✗ 文件下载失败")
    
    # 停止服务器
    print("[4/4] 停止P2P服务器...")
    await server.stop()
    
    # 清理测试文件
    test_file.unlink()
    
    print("\n✓ 测试完成")


async def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("  P2P 功能测试")
    print("=" * 60)
    print("\n请选择测试项目:")
    print("  1. 测试 P2P 服务器")
    print("  2. 测试 P2P 客户端")
    print("  3. 测试 P2P 下载")
    print("  4. 运行所有测试")
    print()
    
    choice = input("请输入选项 (1-4): ").strip()
    
    if choice == "1":
        await test_p2p_server()
    elif choice == "2":
        # 提示先启动服务器
        print("\n⚠️  请先在另一个终端运行选项1启动P2P服务器")
        input("按回车继续...")
        await test_p2p_client()
    elif choice == "3":
        await test_p2p_download()
    elif choice == "4":
        await test_p2p_download()
        print("\n" + "=" * 60)
        print("如需测试客户端连接，请在另一个终端运行选项1")
    else:
        print("无效的选项")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n测试已中断")
