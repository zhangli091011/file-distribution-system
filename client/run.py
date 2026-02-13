# -*- coding: utf-8 -*-
"""
客户端启动脚本
"""

import os
import sys

# 添加当前目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# 添加父目录到路径以访问 utils
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

from agent.main import run


def check_firewall():
    """检查并配置防火墙"""
    try:
        from utils.firewall_manager import FirewallManager
        from agent.config import settings
        
        print("\n[防火墙检查]")
        
        # 检查客户端程序
        success, message = FirewallManager.check_and_request_firewall_permission("Client")
        if success:
            print(f"  ✅ {message}")
        else:
            print(f"  ⚠️  {message}")
        
        # 如果启用了 P2P，检查 P2P 端口
        if hasattr(settings, 'P2P_ENABLED') and settings.P2P_ENABLED:
            p2p_port = getattr(settings, 'P2P_PORT', 9000)
            success, message = FirewallManager.check_and_request_firewall_permission(
                "Client_P2P",
                p2p_port
            )
            if success:
                print(f"  ✅ P2P端口 {p2p_port}: {message}")
            else:
                print(f"  ⚠️  P2P端口 {p2p_port}: {message}")
        
        print(f"  提示: 如需添加防火墙规则，请以管理员身份运行程序\n")
        return True
    except Exception as e:
        print(f"  ⚠️  防火墙检查失败: {e}\n")
        return True  # 不阻止程序启动


if __name__ == "__main__":
    # 首次启动检查防火墙
    check_firewall()
    run()

