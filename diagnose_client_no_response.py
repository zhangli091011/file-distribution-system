# -*- coding: utf-8 -*-
"""
诊断客户端无响应问题

检查客户端为什么收到推送后没反应
"""

import os
import sys
from pathlib import Path


def print_section(title):
    """打印分节标题"""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)


def check_client_env():
    """检查客户端配置"""
    print_section("1. 检查客户端配置文件")
    
    env_file = Path("client/.env")
    
    if not env_file.exists():
        print("❌ 客户端 .env 文件不存在")
        print("   请复制 client/.env.example 为 client/.env")
        return False
    
    print("✅ .env 文件存在")
    
    # 读取配置
    config = {}
    with open(env_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                config[key.strip()] = value.strip()
    
    # 检查关键配置
    print("\n关键配置检查:")
    
    checks = {
        'CLIENT_ID': '客户端ID',
        'CLIENT_TOKEN': '认证令牌',
        'SERVER_URL': '服务端地址',
        'WS_URL': 'WebSocket地址',
        'AUTO_UPDATE_ENABLED': '自动更新开关'
    }
    
    all_ok = True
    for key, desc in checks.items():
        value = config.get(key, '')
        
        if key == 'AUTO_UPDATE_ENABLED':
            # 检查自动更新是否启用
            if not value:
                print(f"  ⚠️  {desc} ({key}): 未配置（默认启用）")
            elif value.lower() in ['true', '1', 'yes']:
                print(f"  ✅ {desc} ({key}): 已启用")
            else:
                print(f"  ❌ {desc} ({key}): 已禁用 ← 这是问题！")
                all_ok = False
        else:
            if not value or value.startswith('your-'):
                print(f"  ❌ {desc} ({key}): 未配置或使用默认值")
                all_ok = False
            else:
                # 隐藏敏感信息
                if 'TOKEN' in key:
                    display_value = value[:10] + '...'
                else:
                    display_value = value
                print(f"  ✅ {desc} ({key}): {display_value}")
    
    return all_ok


def check_client_logs():
    """检查客户端日志"""
    print_section("2. 检查客户端日志")
    
    print("\n请查看客户端运行窗口的日志，检查以下内容：")
    print("\n【连接状态】")
    print("  应该看到:")
    print("    ✅ 'WebSocket 连接成功！'")
    print("    ✅ '收到心跳响应'")
    print("\n  如果看到:")
    print("    ❌ 'WebSocket 连接失败'")
    print("    ❌ '连接已关闭'")
    print("    → 说明客户端未连接到服务端")
    
    print("\n【更新通知】")
    print("  推送后应该看到:")
    print("    ✅ '📢 收到服务器推送的更新通知'")
    print("    ✅ '新版本: X.X.X'")
    print("    ✅ '开始自动更新流程...'")
    print("\n  如果没有看到:")
    print("    → 说明客户端没有收到推送消息")
    
    print("\n【自动更新】")
    print("  应该看到:")
    print("    ✅ '[1/3] 检查更新...'")
    print("    ✅ '[2/3] 下载更新包...'")
    print("    ✅ '下载进度: XX%'")
    print("\n  如果没有看到:")
    print("    → 说明自动更新功能未启动")


def check_server_side():
    """检查服务端"""
    print_section("3. 检查服务端推送")
    
    print("\n在服务端GUI中检查:")
    print("  1. 客户端是否在线（绿色图标）")
    print("  2. 推送时是否选择了该客户端")
    print("  3. 推送结果是否显示'成功'")
    
    print("\n在服务端日志中检查:")
    print("  应该看到类似:")
    print("    ✅ 'Sending message to client: xxx'")
    print("    ✅ 'Message sent successfully'")
    print("\n  如果看到:")
    print("    ❌ 'Client not connected'")
    print("    ❌ 'Failed to send message'")
    print("    → 说明客户端未连接或推送失败")


def check_common_issues():
    """检查常见问题"""
    print_section("4. 常见问题排查")
    
    print("\n问题1: 客户端未连接到服务端")
    print("  症状: 服务端GUI中客户端显示离线（灰色）")
    print("  原因:")
    print("    - CLIENT_ID 或 CLIENT_TOKEN 配置错误")
    print("    - SERVER_URL 或 WS_URL 配置错误")
    print("    - 网络连接问题")
    print("    - 防火墙阻止")
    print("  解决:")
    print("    - 检查 .env 配置")
    print("    - 重启客户端")
    print("    - 检查网络和防火墙")
    
    print("\n问题2: AUTO_UPDATE_ENABLED 被禁用")
    print("  症状: 收到通知但不执行更新")
    print("  原因: .env 中 AUTO_UPDATE_ENABLED=False")
    print("  解决: 修改为 AUTO_UPDATE_ENABLED=True 或删除该行")
    
    print("\n问题3: 客户端版本号问题")
    print("  症状: 收到通知但认为已是最新版本")
    print("  原因: 客户端 VERSION 文件版本号 >= 推送的版本号")
    print("  解决: 检查 client/agent/VERSION 文件")
    
    print("\n问题4: WebSocket消息未处理")
    print("  症状: 连接正常但收不到消息")
    print("  原因: 消息类型不匹配或处理函数有bug")
    print("  解决: 查看客户端日志中的错误信息")
    
    print("\n问题5: 更新器未初始化")
    print("  症状: 收到通知但日志显示'自动更新功能未启用'")
    print("  原因: ClientUpdater 初始化失败")
    print("  解决: 检查客户端启动日志")


def provide_solutions():
    """提供解决方案"""
    print_section("5. 解决方案")
    
    print("\n【快速修复步骤】")
    print("\n1. 确保客户端配置正确:")
    print("   编辑 client/.env，确保有:")
    print("   ```")
    print("   AUTO_UPDATE_ENABLED=True")
    print("   CLIENT_ID=实际的客户端ID")
    print("   CLIENT_TOKEN=实际的令牌")
    print("   SERVER_URL=http://服务端地址:8000")
    print("   WS_URL=ws://服务端地址:8000")
    print("   ```")
    
    print("\n2. 重启客户端:")
    print("   关闭客户端程序，重新运行")
    
    print("\n3. 验证连接:")
    print("   - 在服务端GUI中查看客户端是否在线")
    print("   - 客户端日志应显示'WebSocket 连接成功！'")
    
    print("\n4. 测试推送:")
    print("   - 在服务端GUI中推送更新")
    print("   - 立即查看客户端日志")
    print("   - 应该看到'收到服务器推送的更新通知'")
    
    print("\n【调试方法】")
    print("\n方法1: 增加日志输出")
    print("   在客户端代码中添加更多 log_info() 输出")
    
    print("\n方法2: 手动测试WebSocket")
    print("   使用WebSocket测试工具连接到服务端")
    print("   发送测试消息验证连接")
    
    print("\n方法3: 检查版本号")
    print("   查看 client/agent/VERSION 文件")
    print("   确保版本号低于推送的版本")


def create_test_env():
    """创建测试配置文件"""
    print_section("6. 创建测试配置")
    
    print("\n是否创建一个测试用的 .env 文件？")
    choice = input("输入 y 创建，其他跳过: ").strip().lower()
    
    if choice == 'y':
        env_content = """# 客户端配置文件
# 请根据实际情况修改

# 服务端地址
SERVER_URL=http://localhost:8000
WS_URL=ws://localhost:8000

# 客户端身份（从服务端获取）
CLIENT_ID=your-client-id-here
CLIENT_TOKEN=your-client-token-here

# 下载配置
DOWNLOAD_DIR=./downloads
MAX_RETRIES=3
RETRY_DELAY=5
CONCURRENT_DOWNLOADS=3

# 连接配置
HEARTBEAT_INTERVAL=30
RECONNECT_DELAY=5

# P2P配置
P2P_ENABLED=True
P2P_PORT=9000
P2P_CHUNK_SIZE=1048576
P2P_PRIORITY=True

# 更新配置（重要！）
AUTO_UPDATE_ENABLED=True
UPDATE_CHECK_INTERVAL=3600
CONFIG_SYNC_INTERVAL=300
"""
        
        env_file = Path("client/.env.test")
        with open(env_file, 'w', encoding='utf-8') as f:
            f.write(env_content)
        
        print(f"\n✅ 已创建测试配置文件: {env_file}")
        print("   请修改其中的 CLIENT_ID 和 CLIENT_TOKEN")
        print("   然后复制为 client/.env")


def main():
    """主函数"""
    print("="*60)
    print("  客户端无响应问题诊断工具")
    print("="*60)
    
    # 1. 检查配置
    config_ok = check_client_env()
    
    # 2. 检查日志
    check_client_logs()
    
    # 3. 检查服务端
    check_server_side()
    
    # 4. 常见问题
    check_common_issues()
    
    # 5. 解决方案
    provide_solutions()
    
    # 6. 创建测试配置
    create_test_env()
    
    # 总结
    print("\n" + "="*60)
    print("  诊断总结")
    print("="*60)
    
    if not config_ok:
        print("\n⚠️  发现配置问题，请先修复配置文件")
    
    print("\n最可能的原因（按概率排序）:")
    print("  1. ⭐⭐⭐⭐⭐ 客户端未连接到服务端（WebSocket断开）")
    print("  2. ⭐⭐⭐⭐ AUTO_UPDATE_ENABLED 被禁用")
    print("  3. ⭐⭐⭐ 客户端版本号已经是最新")
    print("  4. ⭐⭐ 推送时未选择该客户端")
    print("  5. ⭐ 消息处理函数有bug")
    
    print("\n下一步:")
    print("  1. 修复 client/.env 配置")
    print("  2. 重启客户端")
    print("  3. 查看客户端日志")
    print("  4. 重新推送更新")
    print("  5. 如果还是没反应，提供客户端日志内容")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    main()
