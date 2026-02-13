#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证更新API是否正确配置
"""

import sys
import asyncio
from pathlib import Path

# 添加 server 到路径
sys.path.insert(0, str(Path(__file__).parent / "server"))

from app.api import api_router


def check_routes():
    """检查API路由"""
    print("\n" + "="*70)
    print("  验证更新API路由配置")
    print("="*70)
    
    # 获取所有路由
    all_routes = []
    for route in api_router.routes:
        if hasattr(route, 'path'):
            all_routes.append(route.path)
    
    print(f"\n找到 {len(all_routes)} 个API路由\n")
    
    # 检查更新相关的路由
    update_routes = [r for r in all_routes if '/updates' in r]
    
    if update_routes:
        print("✅ 更新API路由已注册:")
        for route in update_routes:
            print(f"   - /api{route}")
    else:
        print("❌ 未找到更新API路由")
        return False
    
    # 检查必需的路由
    required_routes = [
        '/updates/check',
        '/updates/config',
        '/updates/{filename}'
    ]
    
    print("\n检查必需的路由:")
    all_ok = True
    for required in required_routes:
        if required in update_routes:
            print(f"   ✅ {required}")
        else:
            print(f"   ❌ {required} - 缺失")
            all_ok = False
    
    print("\n" + "="*70)
    
    if all_ok:
        print("\n✅ 所有更新API路由配置正确")
        print("\n完整的API端点:")
        print("   - GET  /api/updates/check?client_id=xxx&current_version=1.0.0")
        print("   - GET  /api/updates/config?client_id=xxx")
        print("   - GET  /api/updates/{filename}")
        print("\n注意: 所有端点都需要JWT认证")
    else:
        print("\n❌ 部分路由配置有问题")
    
    print("="*70)
    
    return all_ok


def check_update_module():
    """检查更新模块"""
    print("\n" + "="*70)
    print("  验证更新模块")
    print("="*70)
    
    try:
        from app.api import updates
        
        print("\n✅ 更新模块导入成功")
        print(f"\n模块路径: {updates.__file__}")
        
        # 检查路由器
        if hasattr(updates, 'router'):
            print(f"✅ 路由器存在")
            print(f"\n路由器中的路由:")
            for route in updates.router.routes:
                if hasattr(route, 'path') and hasattr(route, 'methods'):
                    methods = ', '.join(route.methods)
                    print(f"   - {methods:6} {route.path}")
        else:
            print("❌ 路由器不存在")
            return False
        
        # 检查更新目录
        from app.api.updates import UPDATES_DIR
        print(f"\n更新包目录: {UPDATES_DIR}")
        if UPDATES_DIR.exists():
            print(f"✅ 目录存在")
        else:
            print(f"⚠️  目录不存在（将在首次使用时创建）")
        
        print("\n" + "="*70)
        return True
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("\n" + "="*70)
    print("  更新API验证工具")
    print("="*70)
    
    results = []
    
    # 检查更新模块
    results.append(("更新模块", check_update_module()))
    
    # 检查路由配置
    results.append(("路由配置", check_routes()))
    
    # 总结
    print("\n" + "="*70)
    print("  验证总结")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\n通过: {passed}/{total}\n")
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {name}: {status}")
    
    if passed == total:
        print("\n" + "="*70)
        print("✅ 服务端更新API配置正确")
        print("="*70)
        print("\n客户端需要重启才能使用新的API路径")
        print("请停止并重新启动客户端程序")
        print("="*70)
        return 0
    else:
        print("\n❌ 发现配置问题，请检查")
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n验证已中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 验证异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
