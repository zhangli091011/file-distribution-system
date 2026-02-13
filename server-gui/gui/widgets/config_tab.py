# -*- coding: utf-8 -*-
"""
配置管理标签页
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QGroupBox, QFormLayout, QLineEdit, QMessageBox, QLabel
)

from gui.config_manager import ConfigManager


class ConfigTab(QWidget):
    """配置管理标签页"""
    
    def __init__(self, config_manager: ConfigManager):
        super().__init__()
        self.config_manager = config_manager
        
        self.init_ui()
        self.load_config()
    
    def init_ui(self):
        """初始化 UI"""
        layout = QVBoxLayout()
        
        # 服务器配置组
        server_group = QGroupBox("服务器配置")
        server_layout = QFormLayout()
        
        self.server_url_input = QLineEdit()
        self.server_url_input.setPlaceholderText("http://localhost:8000")
        server_layout.addRow("服务器地址:", self.server_url_input)
        
        server_group.setLayout(server_layout)
        layout.addWidget(server_group)
        
        # 界面配置组
        ui_group = QGroupBox("界面配置")
        ui_layout = QFormLayout()
        
        # 窗口大小（只读显示）
        self.window_size_label = QLabel()
        ui_layout.addRow("窗口大小:", self.window_size_label)
        
        ui_group.setLayout(ui_layout)
        layout.addWidget(ui_group)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.save_button = QPushButton("💾 保存配置")
        self.save_button.clicked.connect(self.save_config)
        button_layout.addWidget(self.save_button)
        
        self.reset_button = QPushButton("🔄 重置配置")
        self.reset_button.clicked.connect(self.reset_config)
        button_layout.addWidget(self.reset_button)
        
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # 说明
        info_label = QLabel("""
<b>配置说明：</b><br>
• 服务器地址：主控端服务器的 HTTP 地址<br>
• 修改配置后需要重启应用才能生效<br>
• 重置配置将恢复所有默认设置
        """)
        info_label.setStyleSheet("color: gray; padding: 10px;")
        layout.addWidget(info_label)
        
        layout.addStretch()
        
        self.setLayout(layout)
    
    def load_config(self):
        """加载配置"""
        # 服务器地址
        server_url = self.config_manager.get_server_url()
        self.server_url_input.setText(server_url)
        
        # 窗口大小
        window_size = self.config_manager.get_window_size()
        self.window_size_label.setText(f"{window_size[0]} x {window_size[1]}")
    
    def save_config(self):
        """保存配置"""
        server_url = self.server_url_input.text().strip()
        
        if not server_url:
            QMessageBox.warning(self, "提示", "请输入服务器地址")
            return
        
        # 保存配置
        self.config_manager.set_server_url(server_url)
        
        QMessageBox.information(
            self,
            "成功",
            "配置已保存！\n\n请重启应用使配置生效。"
        )
    
    def reset_config(self):
        """重置配置"""
        reply = QMessageBox.question(
            self,
            "确认重置",
            "确定要重置所有配置吗？\n这将恢复默认设置。",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # 重置为默认配置
            self.config_manager.config = {
                "server_url": "http://localhost:8000",
                "remember_login": False,
                "last_username": "",
                "window_size": [1200, 800],
                "theme": "light"
            }
            self.config_manager.save_config()
            
            # 重新加载
            self.load_config()
            
            QMessageBox.information(self, "成功", "配置已重置为默认值")
    
    def refresh(self):
        """刷新（实现接口）"""
        self.load_config()

