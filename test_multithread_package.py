#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试多线程打包功能
"""

import sys
from pathlib import Path

# 添加 server-gui 到路径
sys.path.insert(0, str(Path(__file__).parent / "server-gui"))

from gui.package_builder import ClientPackageBuilder


def test_unique_build_dirs():
    """测试每个构建器实例是否有唯一的临时目录"""
    print("\n测试 1: 验证临时目录唯一性")
    print("="*60)
    
    builders = [ClientPackageBuilder() for _ in range(5)]
    build_dirs = [str(b.build_dir) for b in builders]
    
    print(f"创建了 {len(builders)} 个构建器实例")
    print("\n临时目录:")
    for i, build_dir in enumerate(build_dirs, 1):
        print(f"  {i}. {build_dir}")
    
    # 检查是否都不同
    unique_dirs = set(build_dirs)
    
    if len(unique_dirs) == len(build_dirs):
        print(f"\n✅ 通过: 所有 {len(build_dirs)} 个临时目录都是唯一的")
        return True
    else:
        print(f"\n❌ 失败: 发现重复的临时目录")
        print(f"  唯一目录数: {len(unique_dirs)}")
        print(f"  总目录数: {len(build_dirs)}")
        return False


def test_concurrent_builders():
    """测试并发构建器"""
    print("\n测试 2: 并发构建器测试")
    print("="*60)
    
    from concurrent.futures import ThreadPoolExecutor
    import time
    
    def create_builder(index):
        builder = ClientPackageBuilder()
        time.sleep(0.1)  # 模拟一些工作
        return index, str(builder.build_dir)
    
    print("使用线程池创建 10 个构建器...")
    
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(create_builder, i) for i in range(10)]
        results = [f.result() for f in futures]
    
    build_dirs = [r[1] for r in results]
    unique_dirs = set(build_dirs)
    
    print(f"\n创建了 {len(results)} 个构建器")
    print(f"唯一临时目录数: {len(unique_dirs)}")
    
    if len(unique_dirs) == len(build_dirs):
        print(f"\n✅ 通过: 并发创建的所有临时目录都是唯一的")
        return True
    else:
        print(f"\n❌ 失败: 发现重复的临时目录")
        return False


def main():
    """主函数"""
    print("\n" + "="*60)
    print("  多线程打包功能测试")
    print("="*60)
    
    results = []
    
    # 运行测试
    results.append(("临时目录唯一性", test_unique_build_dirs()))
    results.append(("并发构建器", test_concurrent_builders()))
    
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
        print("\n🎉 所有测试通过！多线程打包功能正常")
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
