# -*- coding: utf-8 -*-
"""
客户端主模块

启动 WebSocket 客户端，连接服务端
"""

import asyncio
import signal
from agent.config import settings, ensure_directories, validate_config
from agent.ws_client import WebSocketClient
from agent.utils import log_info, log_error


async def main():
    """
    客户端主函数
    """
    print("="*60)
    print("  分布式文件下发系统 - 客户端代理")
    print("="*60)
    print(f"  服务端地址: {settings.SERVER_URL}")
    print(f"  客户端ID: {settings.CLIENT_ID}")
    print(f"  下载目录: {settings.DOWNLOAD_DIR}")
    print("="*60)
    
    # 验证配置
    if not validate_config():
        log_error("配置验证失败，请检查 .env 文件")
        return
    
    # 确保目录存在
    ensure_directories()
    
    # 创建 WebSocket 客户端
    client = WebSocketClient()
    
    # 设置信号处理（优雅退出）
    def signal_handler(sig, frame):
        log_info("收到退出信号，正在关闭...")
        client.stop()
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 运行客户端
    log_info("客户端启动中...")
    
    try:
        await client.run()
    except Exception as e:
        log_error(f"客户端运行错误: {e}")
    finally:
        await client.disconnect()
        log_info("客户端已退出")


def run():
    """
    运行入口
    """
    asyncio.run(main())


if __name__ == "__main__":
    run()

