#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
客户端打包脚本

命令行工具，用于生成预配置的客户端安装包
"""

import sys
import argparse
from pathlib import Path

# 添加 server-gui 到路径
sys.path.insert(0, str(Path(__file__).parent / "server-gui"))

from gui.package_builder import ClientPackageBuilder


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="文件分发系统 - 客户端打包工具"
    )
    
    parser.add_argument(
        "client_name",
        help="客户端名称"
    )
    
    parser.add_argument(
        "client_id",
        help="客户端ID"
    )
    
    parser.add_argument(
        "client_token",
        help="客户端Token"
    )
    
    parser.add_argument(
        "--server-url",
        default="http://localhost:8000",
        help="服务器地址 (默认: http://localhost:8000)"
    )
    
    parser.add_argument(
        "--output-dir",
        default=None,
        help="输出目录 (默认: ./dist_packages)"
    )
    
    args = parser.parse_args()
    
    print("\n" + "=" * 60)
    print("  文件分发系统 - 客户端打包工具")
    print("=" * 60)
    print()
    
    # 创建打包器
    builder = ClientPackageBuilder()
    
    # 检查依赖
    print("[1/5] 检查依赖...")
    deps = builder.check_dependencies()
    
    if not deps['pyinstaller']:
        print("  ❌ PyInstaller 未安装")
        print("  请运行: pip install pyinstaller")
        return 1
    
    if not deps['client_gui_exists']:
        print("  ❌ 找不到 client-gui 目录")
        return 1
    
    if not deps['client_exists']:
        print("  ❌ 找不到 client 目录")
        return 1
    
    print("  ✅ 所有依赖检查通过")
    print()
    
    # 执行打包
    def progress_callback(msg):
        print(f"  {msg}")
    
    try:
        print(f"[2/5] 开始打包客户端: {args.client_name}")
        print(f"      服务器地址: {args.server_url}")
        print(f"      客户端ID: {args.client_id}")
        print()
        
        output_path = builder.build_package(
            args.client_name,
            args.client_id,
            args.client_token,
            args.server_url,
            args.output_dir,
            progress_callback=progress_callback
        )
        
        print()
        print("=" * 60)
        print("  ✅ 打包成功！")
        print("=" * 60)
        print()
        print(f"安装包位置: {output_path}")
        print()
        print("使用说明:")
        print("1. 将安装包发送给用户")
        print("2. 用户解压后双击 .exe 文件即可运行")
        print("3. 客户端会自动连接到服务器")
        print()
        
        return 0
        
    except Exception as e:
        print()
        print("=" * 60)
        print("  ❌ 打包失败！")
        print("=" * 60)
        print()
        print(f"错误信息: {str(e)}")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())


