# -*- coding: utf-8 -*-
"""
服务端 GUI 管理平台 - 主程序入口
"""

import sys
import os
from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt

# 添加父目录到路径以访问 utils
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui.config_manager import ConfigManager
from gui.login_dialog import LoginDialog
from gui.main_window import MainWindow


def check_firewall():
    """检查并配置防火墙"""
    try:
        from utils.firewall_manager import FirewallManager
        
        # 获取服务器端口
        config_manager = ConfigManager()
        server_config = config_manager.get_server_config()
        server_port = server_config.get('port', 8000)
        
        success, message = FirewallManager.check_and_request_firewall_permission(
            "ServerGUI",
            server_port
        )
        
        if not success and "管理员权限" in message:
            # 提示用户需要管理员权限
            QMessageBox.warning(
                None,
                "防火墙权限",
                f"首次运行需要配置防火墙规则\n\n{message}\n\n"
                "程序将继续运行，但可能无法正常接收网络连接。\n"
                "建议以管理员身份重新运行程序。"
            )
        
        return True
    except Exception as e:
        print(f"防火墙检查失败: {e}")
        return True  # 不阻止程序启动


def main():
    """主函数"""
    # 创建应用
    app = QApplication(sys.argv)
    app.setApplicationName("文件分发系统管理平台")
    
    # 高 DPI 支持
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    
    # 首次启动检查防火墙
    check_firewall()
    
    # 配置管理器
    config_manager = ConfigManager()
    
    # 显示登录对话框
    login_dialog = LoginDialog(config_manager)
    
    if login_dialog.exec_() != LoginDialog.Accepted:
        # 用户取消登录
        sys.exit(0)
    
    # 获取 API 客户端和用户信息
    api_client = login_dialog.get_api_client()
    user_info = login_dialog.get_user_info()
    
    # 创建主窗口
    main_window = MainWindow(api_client, user_info, config_manager)
    main_window.show()
    
    # 运行应用
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()

