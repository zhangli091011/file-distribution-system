#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试更新API路由
"""

import requests
import sys


def test_update_routes():
    """测试更新相关的API路由"""
    base_url = "http://localhost:8000"
    
    print("\n" + "="*60)
    print("  测试更新API路由")
    print("="*60)
    
    # 测试路由
    routes = [
        "/api/updates/check",
        "/api/updates/config",
    ]
    
    print("\n测试路由可访问性（不需要认证的OPTIONS请求）:")
    
    for route in routes:
        url = f"{base_url}{route}"
        try:
            # 使用OPTIONS请求测试路由是否存在
            response = requests.options(url, timeout=5)
            
            if response.status_code in [200, 405]:  # 405表示方法不允许但路由存在
                print(f"  ✅ {route} - 路由存在")
            elif response.status_code == 404:
                print(f"  ❌ {route} - 路由不存在 (404)")
            else:
                print(f"  ⚠️  {route} - 状态码: {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            print(f"  ⚠️  无法连接到服务器 {base_url}")
            print(f"     请确保服务端正在运行")
            return False
        except Exception as e:
            print(f"  ❌ {route} - 错误: {e}")
    
    print("\n" + "="*60)
    print("提示: 实际使用时需要提供认证Token")
    print("="*60)
    
    return True


def main():
    """主函数"""
    try:
        test_update_routes()
    except KeyboardInterrupt:
        print("\n\n测试已中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 测试异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
