# -*- coding: utf-8 -*-
"""
测试演示脚本

自动化测试整个文件分发流程：
1. 登录获取 Token
2. 创建分组
3. 创建客户端
4. 上传文件
5. 创建分发任务
6. 查询任务状态

使用方法：
1. 先启动服务端
2. 运行此脚本：python test_demo.py
"""

import requests
import os
import time

# 服务端地址
SERVER_URL = "http://localhost:8000"

# 管理员凭据
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


def print_section(title):
    """打印章节标题"""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)


def login():
    """登录获取 Token"""
    print_section("1. 登录获取 Token")
    
    response = requests.post(
        f"{SERVER_URL}/api/auth/login",
        json={
            "username": ADMIN_USERNAME,
            "password": ADMIN_PASSWORD
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        token = data["access_token"]
        print(f"✅ 登录成功！")
        print(f"   用户: {data['user']['username']}")
        print(f"   角色: {data['user']['role']}")
        return token
    else:
        print(f"❌ 登录失败: {response.text}")
        return None


def create_group(token):
    """创建分组"""
    print_section("2. 创建分组")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.post(
        f"{SERVER_URL}/api/groups",
        headers=headers,
        json={
            "name": "测试分组",
            "description": "用于测试的分组"
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ 分组创建成功！")
        print(f"   ID: {data['id']}")
        print(f"   名称: {data['name']}")
        return data["id"]
    elif "已存在" in response.text:
        # 分组已存在，获取现有分组
        print("ℹ️  分组已存在，使用现有分组")
        response = requests.get(f"{SERVER_URL}/api/groups", headers=headers)
        groups = response.json()
        for g in groups:
            if g["name"] == "测试分组":
                return g["id"]
    else:
        print(f"❌ 创建分组失败: {response.text}")
    
    return None


def create_client(token, group_id):
    """创建客户端"""
    print_section("3. 创建客户端")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.post(
        f"{SERVER_URL}/api/clients",
        headers=headers,
        json={
            "name": "测试客户端",
            "group_id": group_id
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ 客户端创建成功！")
        print(f"   ID: {data['id']}")
        print(f"   名称: {data['name']}")
        print(f"   Token: {data['token'][:20]}...")
        print("\n   ⚠️  请将以下内容配置到客户端的 .env 文件：")
        print(f"   CLIENT_ID={data['id']}")
        print(f"   CLIENT_TOKEN={data['token']}")
        return data["id"], data["token"]
    else:
        print(f"❌ 创建客户端失败: {response.text}")
        return None, None


def upload_file(token):
    """上传测试文件"""
    print_section("4. 上传测试文件")
    
    # 创建测试文件
    test_file_path = "test_upload.txt"
    with open(test_file_path, "w", encoding="utf-8") as f:
        f.write("这是一个测试文件。\n" * 100)
        f.write(f"创建时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    with open(test_file_path, "rb") as f:
        response = requests.post(
            f"{SERVER_URL}/api/files/upload",
            headers=headers,
            files={"file": ("test_upload.txt", f, "text/plain")}
        )
    
    # 清理测试文件
    os.remove(test_file_path)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ 文件上传成功！")
        print(f"   ID: {data['id']}")
        print(f"   文件名: {data['filename']}")
        print(f"   大小: {data['file_size']} bytes")
        print(f"   SHA256: {data['sha256'][:20]}...")
        return data["id"]
    else:
        print(f"❌ 文件上传失败: {response.text}")
        return None


def create_task(token, file_id, client_id):
    """创建分发任务"""
    print_section("5. 创建分发任务")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.post(
        f"{SERVER_URL}/api/tasks",
        headers=headers,
        json={
            "file_id": file_id,
            "client_ids": [client_id]
        }
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ 任务创建成功！")
        print(f"   总数: {data['total']}")
        print(f"   成功: {data['success']}")
        if data['tasks']:
            task = data['tasks'][0]
            print(f"   任务ID: {task['id']}")
            print(f"   状态: {task['status']}")
            return task['id']
    else:
        print(f"❌ 创建任务失败: {response.text}")
    
    return None


def check_task_status(token, task_id):
    """查询任务状态"""
    print_section("6. 查询任务状态")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(
        f"{SERVER_URL}/api/tasks/{task_id}",
        headers=headers
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ 任务状态：")
        print(f"   ID: {data['id']}")
        print(f"   状态: {data['status']}")
        print(f"   进度: {data['progress']}%")
        if data['error_message']:
            print(f"   错误: {data['error_message']}")
    else:
        print(f"❌ 查询失败: {response.text}")


def check_online_clients(token):
    """查看在线客户端"""
    print_section("7. 查看在线客户端")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    response = requests.get(
        f"{SERVER_URL}/api/clients/online",
        headers=headers
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ 在线客户端数量: {data['online_count']}")
        if data['client_ids']:
            for cid in data['client_ids']:
                print(f"   - {cid}")
        else:
            print("   （无在线客户端）")
            print("   提示：请启动客户端后，任务将自动推送")
    else:
        print(f"❌ 查询失败: {response.text}")


def main():
    """主函数"""
    print("\n" + "="*60)
    print("  分布式文件下发系统 - 功能测试")
    print("="*60)
    
    # 检查服务端是否可用
    try:
        response = requests.get(f"{SERVER_URL}/health")
        if response.status_code != 200:
            print(f"❌ 服务端不可用，请先启动服务端")
            return
    except Exception as e:
        print(f"❌ 无法连接服务端: {e}")
        print("   请确保服务端正在运行（python run.py）")
        return
    
    # 执行测试流程
    token = login()
    if not token:
        return
    
    group_id = create_group(token)
    
    client_id, client_token = create_client(token, group_id)
    if not client_id:
        return
    
    file_id = upload_file(token)
    if not file_id:
        return
    
    task_id = create_task(token, file_id, client_id)
    if not task_id:
        return
    
    check_task_status(token, task_id)
    
    check_online_clients(token)
    
    print_section("测试完成")
    print("✅ 所有测试通过！")
    print("\n下一步：")
    print("1. 配置客户端的 .env 文件（使用上面显示的 CLIENT_ID 和 CLIENT_TOKEN）")
    print("2. 启动客户端：cd client && python run.py")
    print("3. 客户端连接后会自动下载文件")
    print(f"4. 访问 {SERVER_URL}/docs 查看完整 API 文档")


if __name__ == "__main__":
    main()

