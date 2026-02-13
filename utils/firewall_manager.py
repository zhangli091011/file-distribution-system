# -*- coding: utf-8 -*-
"""
防火墙管理工具

检查并申请 Windows 防火墙权限
"""

import subprocess
import sys
import os
from typing import Tuple, Optional


class FirewallManager:
    """Windows 防火墙管理器"""
    
    @staticmethod
    def is_admin() -> bool:
        """检查是否具有管理员权限"""
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except:
            return False
    
    @staticmethod
    def check_firewall_rule(rule_name: str) -> bool:
        """
        检查防火墙规则是否存在
        
        Args:
            rule_name: 规则名称
            
        Returns:
            bool: 规则是否存在
        """
        try:
            result = subprocess.run(
                ['netsh', 'advfirewall', 'firewall', 'show', 'rule', f'name={rule_name}'],
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            return result.returncode == 0
        except Exception as e:
            print(f"检查防火墙规则失败: {e}")
            return False
    
    @staticmethod
    def add_firewall_rule(
        rule_name: str,
        program_path: str,
        port: Optional[int] = None,
        protocol: str = "TCP"
    ) -> Tuple[bool, str]:
        """
        添加防火墙规则
        
        Args:
            rule_name: 规则名称
            program_path: 程序路径
            port: 端口号（可选）
            protocol: 协议类型（TCP/UDP）
            
        Returns:
            Tuple[bool, str]: (是否成功, 消息)
        """
        try:
            # 如果规则已存在，先删除
            if FirewallManager.check_firewall_rule(rule_name):
                subprocess.run(
                    ['netsh', 'advfirewall', 'firewall', 'delete', 'rule', f'name={rule_name}'],
                    capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
                )
            
            # 添加程序规则
            cmd = [
                'netsh', 'advfirewall', 'firewall', 'add', 'rule',
                f'name={rule_name}',
                'dir=in',
                'action=allow',
                f'program={program_path}',
                'enable=yes'
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            
            if result.returncode == 0:
                # 如果指定了端口，也添加端口规则
                if port:
                    port_rule_name = f"{rule_name}_Port_{port}"
                    port_cmd = [
                        'netsh', 'advfirewall', 'firewall', 'add', 'rule',
                        f'name={port_rule_name}',
                        'dir=in',
                        'action=allow',
                        f'protocol={protocol}',
                        f'localport={port}',
                        'enable=yes'
                    ]
                    
                    subprocess.run(
                        port_cmd,
                        capture_output=True,
                        creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
                    )
                
                return True, f"防火墙规则 '{rule_name}' 添加成功"
            else:
                return False, f"添加防火墙规则失败: {result.stderr}"
                
        except Exception as e:
            return False, f"添加防火墙规则异常: {str(e)}"
    
    @staticmethod
    def request_admin_and_add_rule(
        rule_name: str,
        program_path: str,
        port: Optional[int] = None
    ) -> Tuple[bool, str]:
        """
        请求管理员权限并添加防火墙规则
        
        Args:
            rule_name: 规则名称
            program_path: 程序路径
            port: 端口号（可选）
            
        Returns:
            Tuple[bool, str]: (是否成功, 消息)
        """
        if not FirewallManager.is_admin():
            return False, "需要管理员权限才能添加防火墙规则"
        
        return FirewallManager.add_firewall_rule(rule_name, program_path, port)
    
    @staticmethod
    def check_and_request_firewall_permission(
        app_name: str,
        port: Optional[int] = None
    ) -> Tuple[bool, str]:
        """
        检查并请求防火墙权限（首次启动时调用）
        
        Args:
            app_name: 应用名称
            port: 端口号（可选）
            
        Returns:
            Tuple[bool, str]: (是否成功, 消息)
        """
        # 获取当前程序路径
        if getattr(sys, 'frozen', False):
            # 打包后的 exe
            program_path = sys.executable
        else:
            # 开发环境
            program_path = os.path.abspath(sys.argv[0])
        
        rule_name = f"FileDistribution_{app_name}"
        
        # 检查规则是否已存在
        if FirewallManager.check_firewall_rule(rule_name):
            return True, f"防火墙规则已存在: {rule_name}"
        
        # 检查是否有管理员权限
        if not FirewallManager.is_admin():
            return False, "需要管理员权限添加防火墙规则，请以管理员身份运行程序"
        
        # 添加防火墙规则
        return FirewallManager.add_firewall_rule(rule_name, program_path, port)


def run_as_admin():
    """以管理员身份重新运行当前程序"""
    try:
        import ctypes
        
        if sys.platform == 'win32':
            # 获取当前脚本路径
            script = os.path.abspath(sys.argv[0])
            params = ' '.join([script] + sys.argv[1:])
            
            # 请求管理员权限
            ctypes.windll.shell32.ShellExecuteW(
                None,
                "runas",
                sys.executable,
                params,
                None,
                1  # SW_SHOWNORMAL
            )
            return True
    except Exception as e:
        print(f"请求管理员权限失败: {e}")
        return False
    
    return False
