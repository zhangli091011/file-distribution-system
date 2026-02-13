# -*- coding: utf-8 -*-
"""
登录对话框
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QCheckBox, QMessageBox, QGroupBox, QFormLayout
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

from gui.api_client import APIClient
from gui.config_manager import ConfigManager


class LoginDialog(QDialog):
    """
    登录对话框
    """
    
    # 登录成功信号
    login_success = pyqtSignal(dict)  # 传递用户信息
    
    def __init__(self, config_manager: ConfigManager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.api_client = APIClient(config_manager.get_server_url())
        self.user_info = None
        
        self.init_ui()
        self.load_saved_settings()
    
    def init_ui(self):
        """初始化 UI"""
        self.setWindowTitle("登录 - 文件分发系统")
        self.setFixedSize(400, 350)
        self.setModal(True)
        
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # 标题
        title_label = QLabel("文件分发系统管理平台")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 服务器配置组
        server_group = QGroupBox("服务器配置")
        server_layout = QFormLayout()
        
        self.server_url_input = QLineEdit()
        self.server_url_input.setPlaceholderText("http://localhost:8000")
        server_layout.addRow("服务器地址:", self.server_url_input)
        
        server_group.setLayout(server_layout)
        layout.addWidget(server_group)
        
        # 登录信息组
        login_group = QGroupBox("登录信息")
        login_layout = QFormLayout()
        
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("请输入用户名")
        login_layout.addRow("用户名:", self.username_input)
        
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("请输入密码")
        self.password_input.returnPressed.connect(self.do_login)
        login_layout.addRow("密码:", self.password_input)
        
        login_group.setLayout(login_layout)
        layout.addWidget(login_group)
        
        # 记住登录
        self.remember_checkbox = QCheckBox("记住用户名")
        layout.addWidget(self.remember_checkbox)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.login_button = QPushButton("登录")
        self.login_button.clicked.connect(self.do_login)
        self.login_button.setDefault(True)
        button_layout.addWidget(self.login_button)
        
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)
        
        layout.addLayout(button_layout)
        
        # 提示信息
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: red;")
        layout.addWidget(self.status_label)
        
        layout.addStretch()
        
        self.setLayout(layout)
    
    def load_saved_settings(self):
        """加载保存的设置"""
        # 服务器地址
        server_url = self.config_manager.get_server_url()
        self.server_url_input.setText(server_url)
        
        # 记住的用户名
        if self.config_manager.get_remember_login():
            self.remember_checkbox.setChecked(True)
            username = self.config_manager.get_last_username()
            self.username_input.setText(username)
    
    def do_login(self):
        """执行登录"""
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()
        server_url = self.server_url_input.text().strip()
        
        # 验证输入
        if not username:
            self.show_error("请输入用户名")
            return
        
        if not password:
            self.show_error("请输入密码")
            return
        
        if not server_url:
            self.show_error("请输入服务器地址")
            return
        
        # 更新服务器地址
        if server_url != self.config_manager.get_server_url():
            self.config_manager.set_server_url(server_url)
            self.api_client = APIClient(server_url)
        
        # 禁用按钮
        self.login_button.setEnabled(False)
        self.status_label.setText("正在登录...")
        self.status_label.setStyleSheet("color: blue;")
        
        try:
            # 调用登录 API
            response = self.api_client.login(username, password)
            
            # 保存用户信息
            self.user_info = response.get("user")
            
            # 保存设置
            if self.remember_checkbox.isChecked():
                self.config_manager.set_remember_login(True)
                self.config_manager.set_last_username(username)
            else:
                self.config_manager.set_remember_login(False)
                self.config_manager.set_last_username("")
            
            # 发送登录成功信号
            self.login_success.emit(self.user_info)
            
            # 关闭对话框
            self.accept()
            
        except Exception as e:
            self.show_error(f"登录失败: {str(e)}")
            self.login_button.setEnabled(True)
    
    def show_error(self, message: str):
        """显示错误信息"""
        self.status_label.setText(message)
        self.status_label.setStyleSheet("color: red;")
    
    def get_api_client(self) -> APIClient:
        """获取 API 客户端"""
        return self.api_client
    
    def get_user_info(self) -> dict:
        """获取用户信息"""
        return self.user_info

