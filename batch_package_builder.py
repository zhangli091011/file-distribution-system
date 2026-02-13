#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量客户端打包工具

从配置文件或数据库批量生成客户端安装包
"""

import sys
import asyncio
import json
from pathlib import Path
from typing import List, Dict

# 添加 server-gui 到路径
sys.path.insert(0, str(Path(__file__).parent / "server-gui"))
# 添加 server 到路径
sys.path.insert(0, str(Path(__file__).parent / "server"))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / "server" / ".env")

from gui.package_builder import ClientPackageBuilder
from app.database import async_session_maker, init_db
from app.models.client import Client
from sqlalchemy import select


class BatchPackageBuilder:
    """批量打包构建器"""
    
    def __init__(self):
        self.builder = ClientPackageBuilder()
        self.success_count = 0
        self.failed_count = 0
        self.failed_clients = []
    
    async def build_from_database(
        self,
        server_url: str = "http://localhost:8000",
        output_dir: str = None,
        client_ids: List[str] = None
    ):
        """
        从数据库批量生成客户端安装包
        
        Args:
            server_url: 服务器地址
            output_dir: 输出目录
            client_ids: 指定客户端ID列表（为空则生成所有）
        """
        print("\n" + "="*70)
        print("  批量客户端打包工具 - 从数据库")
        print("="*70)
        
        # 初始化数据库
        await init_db()
        
        # 获取客户端列表
        async with async_session_maker() as db:
            if client_ids:
                # 生成指定客户端
                result = await db.execute(
                    select(Client).where(Client.id.in_(client_ids))
                )
            else:
                # 生成所有客户端
                result = await db.execute(select(Client))
            
            clients = result.scalars().all()
        
        if not clients:
            print("\n❌ 没有找到客户端")
            return
        
        print(f"\n找到 {len(clients)} 个客户端")
        print(f"服务器地址: {server_url}")
        print(f"输出目录: {output_dir or './dist_packages'}")
        print()
        
        # 确认
        confirm = input("确认开始批量打包? (yes/no): ").strip().lower()
        if confirm != "yes":
            print("已取消")
            return
        
        print("\n开始批量打包...\n")
        
        # 逐个打包
        for i, client in enumerate(clients, 1):
            print(f"[{i}/{len(clients)}] 正在打包: {client.name}")
            print(f"  客户端ID: {client.id}")
            
            try:
                def progress_callback(msg):
                    print(f"    {msg}")
                
                output_path = self.builder.build_package(
                    client.name,
                    str(client.id),
                    client.token,
                    server_url,
                    output_dir,
                    progress_callback=progress_callback
                )
                
                print(f"  ✅ 成功: {output_path}\n")
                self.success_count += 1
                
            except Exception as e:
                print(f"  ❌ 失败: {str(e)}\n")
                self.failed_count += 1
                self.failed_clients.append({
                    'name': client.name,
                    'id': str(client.id),
                    'error': str(e)
                })
        
        # 打印总结
        self._print_summary()
    
    async def build_from_config(
        self,
        config_file: str,
        server_url: str = "http://localhost:8000",
        output_dir: str = None
    ):
        """
        从配置文件批量生成客户端安装包
        
        Args:
            config_file: 配置文件路径（JSON格式）
            server_url: 服务器地址
            output_dir: 输出目录
        """
        print("\n" + "="*70)
        print("  批量客户端打包工具 - 从配置文件")
        print("="*70)
        
        # 读取配置文件
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
        except Exception as e:
            print(f"\n❌ 读取配置文件失败: {e}")
            return
        
        clients = config.get('clients', [])
        
        if not clients:
            print("\n❌ 配置文件中没有客户端信息")
            return
        
        print(f"\n找到 {len(clients)} 个客户端配置")
        print(f"服务器地址: {server_url}")
        print(f"输出目录: {output_dir or './dist_packages'}")
        print()
        
        # 确认
        confirm = input("确认开始批量打包? (yes/no): ").strip().lower()
        if confirm != "yes":
            print("已取消")
            return
        
        print("\n开始批量打包...\n")
        
        # 逐个打包
        for i, client_config in enumerate(clients, 1):
            client_name = client_config.get('name')
            client_id = client_config.get('id')
            client_token = client_config.get('token')
            
            if not all([client_name, client_id, client_token]):
                print(f"[{i}/{len(clients)}] ⚠️  跳过: 配置不完整")
                self.failed_count += 1
                continue
            
            print(f"[{i}/{len(clients)}] 正在打包: {client_name}")
            print(f"  客户端ID: {client_id}")
            
            try:
                def progress_callback(msg):
                    print(f"    {msg}")
                
                output_path = self.builder.build_package(
                    client_name,
                    client_id,
                    client_token,
                    server_url,
                    output_dir,
                    progress_callback=progress_callback
                )
                
                print(f"  ✅ 成功: {output_path}\n")
                self.success_count += 1
                
            except Exception as e:
                print(f"  ❌ 失败: {str(e)}\n")
                self.failed_count += 1
                self.failed_clients.append({
                    'name': client_name,
                    'id': client_id,
                    'error': str(e)
                })
        
        # 打印总结
        self._print_summary()
    
    def _print_summary(self):
        """打印打包总结"""
        print("\n" + "="*70)
        print("  批量打包完成")
        print("="*70)
        print(f"\n✅ 成功: {self.success_count} 个")
        print(f"❌ 失败: {self.failed_count} 个")
        
        if self.failed_clients:
            print("\n失败的客户端:")
            for client in self.failed_clients:
                print(f"  - {client['name']} ({client['id']})")
                print(f"    错误: {client['error']}")
        
        print()


def print_menu():
    """打印菜单"""
    print("\n" + "="*70)
    print("  文件分发系统 - 批量客户端打包工具")
    print("="*70)
    print("\n请选择打包方式：")
    print("  1. 从数据库批量生成（生成所有客户端）")
    print("  2. 从数据库批量生成（指定客户端ID）")
    print("  3. 从配置文件批量生成")
    print("  4. 生成示例配置文件")
    print("  0. 退出")
    print()


def generate_example_config():
    """生成示例配置文件"""
    example_config = {
        "clients": [
            {
                "name": "客户端1",
                "id": "client-uuid-1",
                "token": "client-token-1"
            },
            {
                "name": "客户端2",
                "id": "client-uuid-2",
                "token": "client-token-2"
            }
        ]
    }
    
    config_path = "batch_package_config.example.json"
    
    try:
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(example_config, f, indent=2, ensure_ascii=False)
        
        print(f"\n✅ 示例配置文件已生成: {config_path}")
        print("\n配置文件格式:")
        print(json.dumps(example_config, indent=2, ensure_ascii=False))
        print("\n请根据实际情况修改配置文件")
        
    except Exception as e:
        print(f"\n❌ 生成配置文件失败: {e}")


async def main():
    """主函数"""
    builder = BatchPackageBuilder()
    
    while True:
        print_menu()
        choice = input("请输入选项 (0-4): ").strip()
        
        if choice == "0":
            print("\n再见！")
            break
        
        elif choice == "1":
            # 从数据库批量生成（所有客户端）
            print("\n--- 从数据库批量生成（所有客户端） ---")
            server_url = input("服务器地址 (默认 http://localhost:8000): ").strip()
            if not server_url:
                server_url = "http://localhost:8000"
            
            output_dir = input("输出目录 (默认 ./dist_packages): ").strip()
            if not output_dir:
                output_dir = None
            
            await builder.build_from_database(server_url, output_dir)
        
        elif choice == "2":
            # 从数据库批量生成（指定客户端）
            print("\n--- 从数据库批量生成（指定客户端） ---")
            server_url = input("服务器地址 (默认 http://localhost:8000): ").strip()
            if not server_url:
                server_url = "http://localhost:8000"
            
            output_dir = input("输出目录 (默认 ./dist_packages): ").strip()
            if not output_dir:
                output_dir = None
            
            client_ids_str = input("客户端ID列表（用逗号分隔）: ").strip()
            client_ids = [id.strip() for id in client_ids_str.split(',') if id.strip()]
            
            if not client_ids:
                print("❌ 请输入至少一个客户端ID")
                continue
            
            await builder.build_from_database(server_url, output_dir, client_ids)
        
        elif choice == "3":
            # 从配置文件批量生成
            print("\n--- 从配置文件批量生成 ---")
            config_file = input("配置文件路径: ").strip()
            
            if not config_file:
                print("❌ 请输入配置文件路径")
                continue
            
            if not Path(config_file).exists():
                print(f"❌ 配置文件不存在: {config_file}")
                continue
            
            server_url = input("服务器地址 (默认 http://localhost:8000): ").strip()
            if not server_url:
                server_url = "http://localhost:8000"
            
            output_dir = input("输出目录 (默认 ./dist_packages): ").strip()
            if not output_dir:
                output_dir = None
            
            await builder.build_from_config(config_file, server_url, output_dir)
        
        elif choice == "4":
            # 生成示例配置文件
            generate_example_config()
        
        else:
            print("\n❌ 无效的选项")
        
        input("\n按回车键继续...")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n程序已中断")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
