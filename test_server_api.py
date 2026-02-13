# -*- coding: utf-8 -*-
"""
服务器端 API 测试脚本

测试新增的消息推送、P2P节点列表、更新管理等API
"""

import requests
import json


class APITester:
    """API测试器"""
    
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.token = None
    
    def login(self, username="admin", password="admin123"):
        """登录获取token"""
        print("\n" + "="*60)
        print("1. 测试登录")
        print("="*60)
        
        response = requests.post(
            f"{self.base_url}/api/auth/login",
            json={"username": username, "password": password}
        )
        
        if response.status_code == 200:
            self.token = response.json()["access_token"]
            print(f"✓ 登录成功")
            print(f"  Token: {self.token[:20]}...")
            return True
        else:
            print(f"✗ 登录失败: {response.status_code}")
            print(f"  {response.text}")
            return False
    
    def get_headers(self):
        """获取请求头"""
        return {"Authorization": f"Bearer {self.token}"}
    
    def test_get_clients(self):
        """测试获取客户端列表"""
        print("\n" + "="*60)
        print("2. 测试获取客户端列表")
        print("="*60)
        
        response = requests.get(
            f"{self.base_url}/api/clients",
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            clients = response.json()
            print(f"✓ 获取成功，共 {len(clients)} 个客户端")
            for client in clients[:3]:  # 只显示前3个
                print(f"  - {client['name']} ({client['id'][:8]}...) "
                      f"{'🟢在线' if client['is_online'] else '⚫离线'}")
            return clients
        else:
            print(f"✗ 获取失败: {response.status_code}")
            return []
    
    def test_get_p2p_peers(self):
        """测试获取P2P节点列表"""
        print("\n" + "="*60)
        print("3. 测试获取P2P节点列表")
        print("="*60)
        
        response = requests.get(
            f"{self.base_url}/api/clients/p2p/peers",
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            data = response.json()
            peers = data.get("peers", [])
            print(f"✓ 获取成功，共 {len(peers)} 个P2P节点")
            for peer in peers:
                print(f"  - {peer['name']}: {peer['ip']}:{peer['port']}")
            return peers
        else:
            print(f"✗ 获取失败: {response.status_code}")
            return []
    
    def test_send_message(self, client_id):
        """测试发送消息到客户端"""
        print("\n" + "="*60)
        print("4. 测试发送消息到客户端")
        print("="*60)
        
        message = {
            "type": "test_message",
            "content": "这是一条测试消息",
            "timestamp": "2025-01-10T12:00:00"
        }
        
        print(f"  目标客户端: {client_id[:8]}...")
        print(f"  消息类型: {message['type']}")
        
        response = requests.post(
            f"{self.base_url}/api/clients/{client_id}/message",
            json=message,
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✓ 消息发送成功")
            print(f"  状态: {result['status']}")
            return True
        elif response.status_code == 400:
            print(f"⚠ 客户端不在线")
            return False
        else:
            print(f"✗ 发送失败: {response.status_code}")
            print(f"  {response.text}")
            return False
    
    def test_broadcast_message(self):
        """测试广播消息"""
        print("\n" + "="*60)
        print("5. 测试广播消息")
        print("="*60)
        
        message = {
            "type": "broadcast_test",
            "content": "这是一条广播测试消息",
            "timestamp": "2025-01-10T12:00:00"
        }
        
        print(f"  消息类型: {message['type']}")
        
        response = requests.post(
            f"{self.base_url}/api/clients/broadcast",
            json=message,
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✓ 广播成功")
            print(f"  发送数量: {result['sent_count']}")
            return True
        else:
            print(f"✗ 广播失败: {response.status_code}")
            print(f"  {response.text}")
            return False
    
    def test_check_update(self, client_id="test-client"):
        """测试检查更新"""
        print("\n" + "="*60)
        print("6. 测试检查更新")
        print("="*60)
        
        response = requests.get(
            f"{self.base_url}/api/updates/check",
            params={
                "client_id": client_id,
                "current_version": "1.0.0"
            },
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get("has_update"):
                print(f"✓ 发现新版本: {result['version']}")
                print(f"  下载地址: {result['download_url']}")
                print(f"  文件大小: {result['size']} bytes")
            else:
                print(f"✓ 当前已是最新版本")
                print(f"  {result.get('message', '')}")
            return result
        else:
            print(f"✗ 检查失败: {response.status_code}")
            return None
    
    def test_get_config(self, client_id="test-client"):
        """测试获取配置"""
        print("\n" + "="*60)
        print("7. 测试获取客户端配置")
        print("="*60)
        
        response = requests.get(
            f"{self.base_url}/api/updates/config",
            params={"client_id": client_id},
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            config = response.json()
            print(f"✓ 获取配置成功")
            print(f"  P2P启用: {config.get('P2P_ENABLED')}")
            print(f"  P2P端口: {config.get('P2P_PORT')}")
            print(f"  自动更新: {config.get('AUTO_UPDATE_ENABLED')}")
            return config
        else:
            print(f"✗ 获取失败: {response.status_code}")
            return None
    
    def test_health_check(self):
        """测试健康检查"""
        print("\n" + "="*60)
        print("8. 测试健康检查")
        print("="*60)
        
        response = requests.get(f"{self.base_url}/health")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✓ 服务器健康")
            print(f"  状态: {result['status']}")
            print(f"  数据库: {result['database']}")
            return True
        else:
            print(f"✗ 健康检查失败: {response.status_code}")
            return False


def main():
    """主函数"""
    print("\n" + "="*60)
    print("  服务器端 API 测试")
    print("="*60)
    print()
    print("此脚本将测试新增的API端点：")
    print("  - 消息推送")
    print("  - 广播消息")
    print("  - P2P节点列表")
    print("  - 更新检查")
    print("  - 配置获取")
    print()
    
    # 获取服务器地址
    base_url = input("请输入服务器地址 (默认: http://localhost:8000): ").strip()
    if not base_url:
        base_url = "http://localhost:8000"
    
    tester = APITester(base_url)
    
    # 1. 登录
    if not tester.login():
        print("\n登录失败，无法继续测试")
        return
    
    # 2. 获取客户端列表
    clients = tester.test_get_clients()
    
    # 3. 获取P2P节点列表
    peers = tester.test_get_p2p_peers()
    
    # 4. 发送消息（如果有在线客户端）
    online_clients = [c for c in clients if c.get('is_online')]
    if online_clients:
        tester.test_send_message(online_clients[0]['id'])
    else:
        print("\n⚠ 没有在线客户端，跳过消息发送测试")
    
    # 5. 广播消息
    tester.test_broadcast_message()
    
    # 6. 检查更新
    tester.test_check_update()
    
    # 7. 获取配置
    tester.test_get_config()
    
    # 8. 健康检查
    tester.test_health_check()
    
    print("\n" + "="*60)
    print("  测试完成！")
    print("="*60)
    print()
    print("如果所有测试都通过，说明服务器端API已正确实现。")
    print()
    print("下一步：")
    print("  1. 启动客户端测试P2P功能")
    print("  2. 在服务端GUI中测试远程更新功能")
    print("  3. 查看完整文档: README.md")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n测试已中断")
    except Exception as e:
        print(f"\n\n测试出错: {e}")
        import traceback
        traceback.print_exc()
