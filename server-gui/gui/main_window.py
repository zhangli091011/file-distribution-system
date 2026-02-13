# -*- coding: utf-8 -*-
"""
主窗口模块
"""

from PyQt5.QtWidgets import (
    QMainWindow, QTabWidget, QStatusBar, QAction,
    QMessageBox, QLabel, QToolBar, QApplication
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QIcon

from gui.api_client import APIClient
from gui.config_manager import ConfigManager
from gui.widgets.file_tab import FileTab
from gui.widgets.task_tab import TaskTab
from gui.widgets.client_tab import ClientTab
from gui.widgets.group_tab import GroupTab
from gui.widgets.config_tab import ConfigTab


class MainWindow(QMainWindow):
    """
    主窗口
    
    包含所有功能标签页
    """
    
    def __init__(self, api_client: APIClient, user_info: dict, config_manager: ConfigManager):
        super().__init__()
        
        self.api_client = api_client
        self.user_info = user_info
        self.config_manager = config_manager
        
        self.init_ui()
        self.init_menu()
        self.init_toolbar()
        self.init_statusbar()
        
        # 定时刷新
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self.auto_refresh)
        self.refresh_timer.start(30000)  # 30秒刷新一次
    
    def init_ui(self):
        """初始化 UI"""
        self.setWindowTitle("文件分发系统管理平台")
        
        # 从配置加载窗口大小
        window_size = self.config_manager.get_window_size()
        self.resize(window_size[0], window_size[1])
        
        # 创建标签页
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.North)
        
        # 文件管理标签页
        self.file_tab = FileTab(self.api_client)
        self.tabs.addTab(self.file_tab, "📁 文件管理")
        
        # 任务管理标签页
        self.task_tab = TaskTab(self.api_client)
        self.tabs.addTab(self.task_tab, "📋 任务管理")
        
        # 客户端管理标签页
        self.client_tab = ClientTab(self.api_client)
        self.tabs.addTab(self.client_tab, "💻 客户端管理")
        
        # 分组管理标签页
        self.group_tab = GroupTab(self.api_client)
        self.tabs.addTab(self.group_tab, "📂 分组管理")
        
        # 配置管理标签页
        self.config_tab = ConfigTab(self.config_manager)
        self.tabs.addTab(self.config_tab, "⚙️ 配置管理")
        
        self.setCentralWidget(self.tabs)
        
        # 标签页切换事件
        self.tabs.currentChanged.connect(self.on_tab_changed)
        
        # 记录已加载的标签页（避免重复加载）
        self.loaded_tabs = set()
        
        # 首次加载当前标签页
        self.load_current_tab()
    
    def init_menu(self):
        """初始化菜单栏"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件")
        
        refresh_action = QAction("刷新", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_current_tab)
        file_menu.addAction(refresh_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助")
        
        about_action = QAction("关于", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def init_toolbar(self):
        """初始化工具栏"""
        toolbar = QToolBar()
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        
        # 刷新按钮
        refresh_action = QAction("🔄 刷新", self)
        refresh_action.triggered.connect(self.refresh_current_tab)
        toolbar.addAction(refresh_action)
        
        toolbar.addSeparator()
        
        # 用户信息
        user_label = QLabel(f"  当前用户: {self.user_info.get('username')} ({self.user_info.get('role')})")
        toolbar.addWidget(user_label)
    
    def init_statusbar(self):
        """初始化状态栏"""
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        
        # 服务器地址
        server_label = QLabel(f"服务器: {self.config_manager.get_server_url()}")
        self.statusbar.addPermanentWidget(server_label)
        
        self.statusbar.showMessage("就绪")
    
    def on_tab_changed(self, index: int):
        """标签页切换事件"""
        # 首次切换到某个标签页时才加载数据
        # 避免每次切换都刷新导致卡顿
        self.load_current_tab()
    
    def load_current_tab(self):
        """加载当前标签页（仅首次）"""
        current_index = self.tabs.currentIndex()
        
        # 如果已加载过，跳过
        if current_index in self.loaded_tabs:
            return
        
        # 标记为已加载
        self.loaded_tabs.add(current_index)
        
        # 加载数据
        current_widget = self.tabs.currentWidget()
        if hasattr(current_widget, 'refresh'):
            try:
                current_widget.refresh()
            except Exception as e:
                self.statusbar.showMessage(f"加载失败: {str(e)}", 5000)
    
    def refresh_current_tab(self):
        """手动刷新当前标签页"""
        current_widget = self.tabs.currentWidget()
        
        if hasattr(current_widget, 'refresh'):
            try:
                self.statusbar.showMessage("正在刷新...", 0)
                QApplication.processEvents()  # 立即更新UI
                current_widget.refresh()
                self.statusbar.showMessage("刷新成功", 3000)
            except Exception as e:
                self.statusbar.showMessage(f"刷新失败: {str(e)}", 5000)
    
    def auto_refresh(self):
        """自动刷新"""
        # 只刷新任务和客户端标签页
        if self.tabs.currentWidget() in [self.task_tab, self.client_tab]:
            self.refresh_current_tab()
    
    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(
            self,
            "关于",
            """<h2>文件分发系统管理平台</h2>
            <p>版本: 1.0.0</p>
            <p>一个分布式文件下发系统，支持跨公网实时通信、断点续传、分组管理等功能。</p>
            <p><b>主要功能：</b></p>
            <ul>
            <li>文件上传与管理</li>
            <li>任务创建与监控</li>
            <li>客户端管理</li>
            <li>分组管理</li>
            <li>配置管理</li>
            </ul>
            """
        )
    
    def closeEvent(self, event):
        """关闭事件"""
        # 保存窗口大小
        self.config_manager.set_window_size(self.width(), self.height())
        event.accept()

