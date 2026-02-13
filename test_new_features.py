#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
新功能测试脚本

测试 v1.3.0 新增的功能
"""

import sys
import os
from pathlib import Path

# 添加路径
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "server"))


def test_firewall_manager():
    """测试防火墙管理器"""
    print("\n" + "="*60)
    print("测试 1: 防火墙管理器")
    print("="*60)
    
    try:
        from utils.firewall_manager import FirewallManager
        
        # 测试管理员权限检查
        print("\n[1.1] 检查管理员权限")
        is_admin = FirewallManager.is_admin()
        print(f"  当前是否为管理员: {'是' if is_admin else '否'}")
        
        # 测试防火墙规则检查
        print("\n[1.2] 检查防火墙规则")
        rule_name = "FileDistribution_Test"
        exists = FirewallManager.check_firewall_rule(rule_name)
        print(f"  规则 '{rule_name}' 是否存在: {'是' if exists else '否'}")
        
        # 测试检查并请求权限
        print("\n[1.3] 测试权限检查功能")
        success, message = FirewallManager.check_and_request_firewall_permission(
            "Test",
            8888
        )
        print(f"  结果: {'成功' if success else '失败'}")
        print(f"  消息: {message}")
        
        print("\n✅ 防火墙管理器测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 防火墙管理器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_package_builder():
    """测试打包构建器"""
    print("\n" + "="*60)
    print("测试 2: 打包构建器")
    print("="*60)
    
    try:
        sys.path.insert(0, str(Path(__file__).parent / "server-gui"))
        from gui.package_builder import ClientPackageBuilder
        
        # 创建构建器
        print("\n[2.1] 创建打包构建器")
        builder = ClientPackageBuilder()
        print(f"  项目根目录: {builder.project_root}")
        print(f"  客户端GUI目录: {builder.client_gui_dir}")
        print(f"  客户端目录: {builder.client_dir}")
        
        # 检查依赖
        print("\n[2.2] 检查打包依赖")
        deps = builder.check_dependencies()
        print(f"  PyInstaller: {'✓' if deps['pyinstaller'] else '✗'}")
        print(f"  客户端GUI: {'✓' if deps['client_gui_exists'] else '✗'}")
        print(f"  客户端核心: {'✓' if deps['client_exists'] else '✗'}")
        
        # 测试配置文件生成
        print("\n[2.3] 测试配置文件生成")
        env_content = builder._generate_env_file(
            "http://test.com:8000",
            "test-client-id",
            "test-token"
        )
        print(f"  配置文件长度: {len(env_content)} 字符")
        print(f"  包含CLIENT_ID: {'CLIENT_ID=test-client-id' in env_content}")
        
        print("\n✅ 打包构建器测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 打包构建器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_batch_builder():
    """测试批量打包构建器"""
    print("\n" + "="*60)
    print("测试 3: 批量打包构建器")
    print("="*60)
    
    try:
        sys.path.insert(0, str(Path(__file__).parent / "server-gui"))
        from batch_package_builder import BatchPackageBuilder
        
        # 创建批量构建器
        print("\n[3.1] 创建批量打包构建器")
        batch_builder = BatchPackageBuilder()
        print(f"  成功计数: {batch_builder.success_count}")
        print(f"  失败计数: {batch_builder.failed_count}")
        
        # 测试配置文件生成
        print("\n[3.2] 测试示例配置文件生成")
        from batch_package_builder import generate_example_config
        generate_example_config()
        
        config_path = Path("batch_package_config.example.json")
        if config_path.exists():
            print(f"  ✓ 配置文件已生成: {config_path}")
            import json
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            print(f"  客户端数量: {len(config.get('clients', []))}")
        else:
            print(f"  ✗ 配置文件未生成")
        
        print("\n✅ 批量打包构建器测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 批量打包构建器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_user_manager():
    """测试用户管理器"""
    print("\n" + "="*60)
    print("测试 4: 用户管理器")
    print("="*60)
    
    try:
        from user_manager import UserManager
        
        # 创建用户管理器
        print("\n[4.1] 创建用户管理器")
        manager = UserManager()
        print(f"  用户管理器类型: {type(manager).__name__}")
        
        # 检查方法是否存在
        print("\n[4.2] 检查管理器方法")
        methods = [
            'list_users',
            'add_user',
            'delete_user',
            'change_password',
            'change_role'
        ]
        
        for method in methods:
            has_method = hasattr(manager, method)
            print(f"  {method}: {'✓' if has_method else '✗'}")
        
        print("\n✅ 用户管理器测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 用户管理器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_startup_scripts():
    """测试启动脚本"""
    print("\n" + "="*60)
    print("测试 5: 启动脚本")
    print("="*60)
    
    scripts = [
        "user_manager.bat",
        "batch_package_builder.bat",
        "start_server.bat",
        "start_client.bat",
        "start_server_gui.bat",
        "start_client_gui.bat"
    ]
    
    print("\n[5.1] 检查启动脚本是否存在")
    all_exist = True
    for script in scripts:
        script_path = Path(__file__).parent / script
        exists = script_path.exists()
        print(f"  {script}: {'✓' if exists else '✗'}")
        if not exists:
            all_exist = False
    
    if all_exist:
        print("\n✅ 所有启动脚本存在")
        return True
    else:
        print("\n⚠️  部分启动脚本缺失")
        return False


def test_documentation():
    """测试文档"""
    print("\n" + "="*60)
    print("测试 6: 文档")
    print("="*60)
    
    docs = [
        "NEW_FEATURES_GUIDE.md",
        "CHANGELOG_v1.3.md",
        "README.md"
    ]
    
    print("\n[6.1] 检查文档是否存在")
    all_exist = True
    for doc in docs:
        doc_path = Path(__file__).parent / doc
        exists = doc_path.exists()
        if exists:
            size = doc_path.stat().st_size
            print(f"  {doc}: ✓ ({size} 字节)")
        else:
            print(f"  {doc}: ✗")
            all_exist = False
    
    if all_exist:
        print("\n✅ 所有文档存在")
        return True
    else:
        print("\n⚠️  部分文档缺失")
        return False


def main():
    """主函数"""
    print("\n" + "="*60)
    print("  文件分发系统 v1.3.0 - 新功能测试")
    print("="*60)
    
    results = []
    
    # 运行所有测试
    results.append(("防火墙管理器", test_firewall_manager()))
    results.append(("打包构建器", test_package_builder()))
    results.append(("批量打包构建器", test_batch_builder()))
    results.append(("用户管理器", test_user_manager()))
    results.append(("启动脚本", test_startup_scripts()))
    results.append(("文档", test_documentation()))
    
    # 打印总结
    print("\n" + "="*60)
    print("  测试总结")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\n通过: {passed}/{total}")
    print()
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {name}: {status}")
    
    print("\n" + "="*60)
    
    if passed == total:
        print("\n🎉 所有测试通过！")
        return 0
    else:
        print(f"\n⚠️  {total - passed} 个测试失败")
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n测试已中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 测试异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
