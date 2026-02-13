# -*- coding: utf-8 -*-
"""
服务端启动脚本

使用 uvicorn 启动 FastAPI 应用
"""

import uvicorn
import os
import sys

# 添加当前目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# 添加父目录到路径以访问 utils
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

from app.config import settings


def check_firewall():
    """检查并配置防火墙"""
    try:
        from utils.firewall_manager import FirewallManager
        
        print("\n[防火墙检查]")
        success, message = FirewallManager.check_and_request_firewall_permission(
            "Server",
            settings.SERVER_PORT
        )
        
        if success:
            print(f"  ✅ {message}")
        else:
            print(f"  ⚠️  {message}")
            print(f"  提示: 如需添加防火墙规则，请以管理员身份运行程序")
        
        return True
    except Exception as e:
        print(f"  ⚠️  防火墙检查失败: {e}")
        return True  # 不阻止程序启动


def main():
    """
    主函数
    
    启动 uvicorn 服务器
    """
    print("="*60)
    print("  分布式文件下发系统 - 主控端")
    print("="*60)
    print(f"  服务地址: http://{settings.SERVER_HOST}:{settings.SERVER_PORT}")
    print(f"  API 文档: http://localhost:{settings.SERVER_PORT}/docs")
    print(f"  调试模式: {settings.DEBUG}")
    print("="*60)
    
    # 首次启动检查防火墙
    check_firewall()
    
    uvicorn.run(
        "app.main:app",
        host=settings.SERVER_HOST,
        port=settings.SERVER_PORT,
        reload=settings.DEBUG,  # 开发模式下自动重载
        log_level="info" if settings.DEBUG else "warning"
    )


if __name__ == "__main__":
    main()

