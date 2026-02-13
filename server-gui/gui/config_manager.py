# -*- coding: utf-8 -*-
"""
配置管理模块

管理 GUI 和服务端配置
"""

import os
import json
from typing import Dict, Any


class ConfigManager:
    """
    配置管理器
    
    管理 GUI 配置和服务端配置
    """
    
    def __init__(self, config_file: str = "config.json"):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径
        """
        self.config_file = config_file
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"加载配置失败: {e}")
        
        # 默认配置
        return {
            "server_url": "http://localhost:8000",
            "remember_login": False,
            "last_username": "",
            "window_size": [1200, 800],
            "theme": "light"
        }
    
    def save_config(self):
        """保存配置到文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置失败: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置项
        
        Args:
            key: 配置键
            default: 默认值
            
        Returns:
            配置值
        """
        return self.config.get(key, default)
    
    def set(self, key: str, value: Any):
        """
        设置配置项
        
        Args:
            key: 配置键
            value: 配置值
        """
        self.config[key] = value
        self.save_config()
    
    def get_server_url(self) -> str:
        """获取服务端 URL"""
        return self.get("server_url", "http://localhost:8000")
    
    def set_server_url(self, url: str):
        """设置服务端 URL"""
        self.set("server_url", url)
    
    def get_remember_login(self) -> bool:
        """获取是否记住登录"""
        return self.get("remember_login", False)
    
    def set_remember_login(self, remember: bool):
        """设置是否记住登录"""
        self.set("remember_login", remember)
    
    def get_last_username(self) -> str:
        """获取上次登录的用户名"""
        return self.get("last_username", "")
    
    def set_last_username(self, username: str):
        """设置上次登录的用户名"""
        self.set("last_username", username)
    
    def get_window_size(self) -> list:
        """获取窗口大小"""
        return self.get("window_size", [1200, 800])
    
    def set_window_size(self, width: int, height: int):
        """设置窗口大小"""
        self.set("window_size", [width, height])

