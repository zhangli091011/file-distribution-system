# -*- coding: utf-8 -*-
"""
客户端 GUI - 主程序

提供可视化界面管理客户端，查看下载任务
支持系统托盘、后台运行、开机自启动
"""

import sys
import os
import asyncio
import winreg
import argparse
from datetime import datetime
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QTextEdit, QGroupBox, QFormLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QFileDialog,
    QSystemTrayIcon, QMenu, QAction, QCheckBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QColor, QIcon
import qasync

# 添加父目录到路径以导入客户端模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'client'))
# 添加父目录到路径以访问 utils
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.config import settings, validate_config, ensure_directories
from agent.ws_client import WebSocketClient

# 版本号
CLIENT_VERSION = "1.4.0"


def check_firewall_on_startup():
    """启动时检查防火墙"""
    try:
        from utils.firewall_manager import FirewallManager
        
        # 检查客户端程序
        success, message = FirewallManager.check_and_request_firewall_permission("ClientGUI")
        
        if not success and "管理员权限" in message:
            # 提示用户需要管理员权限
            msg_box = QMessageBox()
            msg_box.setIcon(QMessageBox.Warning)
            msg_box.setWindowTitle("防火墙权限")
            msg_box.setText("首次运行需要配置防火墙规则")
            msg_box.setInformativeText(
                f"{message}\n\n"
                "程序将继续运行，但可能无法正常接收网络连接。\n"
                "建议以管理员身份重新运行程序。"
            )
            msg_box.exec_()
        
        # 如果启用了 P2P，检查 P2P 端口
        if hasattr(settings, 'P2P_ENABLED') and settings.P2P_ENABLED:
            p2p_port = getattr(settings, 'P2P_PORT', 9000)
            FirewallManager.check_and_request_firewall_permission(
                "ClientGUI_P2P",
                p2p_port
            )
        
        return True
    except Exception as e:
        print(f"防火墙检查失败: {e}")
        return True  # 不阻止程序启动


class ClientGUI(QMainWindow):
    """客户端 GUI 主窗口"""
    
    def __init__(self, start_minimized=False):
        super().__init__()
        
        self.ws_client = None
        self.is_running = False
        self.start_minimized = start_minimized
        self.last_task_count = 0  # 用于检测任务完成
        
        self.init_ui()
        self.init_tray()  # 初始化系统托盘
        self.load_config()
        
        # 定时更新
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(1000)
        
        # 如果是后台启动，不显示窗口
        if start_minimized:
            self.hide()
            if self.tray_icon:
                self.tray_icon.showMessage(
                    "文件分发客户端",
                    "客户端已在后台运行",
                    QSystemTrayIcon.Information,
                    2000
                )
    
    def init_ui(self):
        """初始化 UI"""
        self.setWindowTitle(f"文件分发系统 - 客户端 v{CLIENT_VERSION}")
        self.resize(900, 700)
        
        # 中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout()
        
        # 标题
        title_label = QLabel(f"文件分发系统 - 客户端 v{CLIENT_VERSION}")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 配置组
        config_group = QGroupBox("客户端配置")
        config_layout = QFormLayout()
        
        self.server_url_input = QLineEdit()
        self.server_url_input.setPlaceholderText("http://localhost:8000")
        config_layout.addRow("服务器地址:", self.server_url_input)
        
        self.client_id_input = QLineEdit()
        self.client_id_input.setPlaceholderText("客户端ID")
        config_layout.addRow("客户端ID:", self.client_id_input)
        
        self.client_token_input = QLineEdit()
        self.client_token_input.setEchoMode(QLineEdit.Password)
        self.client_token_input.setPlaceholderText("客户端Token")
        config_layout.addRow("客户端Token:", self.client_token_input)
        
        self.download_dir_input = QLineEdit()
        self.download_dir_input.setPlaceholderText("./downloads")
        download_layout = QHBoxLayout()
        download_layout.addWidget(self.download_dir_input)
        browse_button = QPushButton("浏览...")
        browse_button.clicked.connect(self.browse_download_dir)
        download_layout.addWidget(browse_button)
        config_layout.addRow("下载目录:", download_layout)
        
        config_group.setLayout(config_layout)
        layout.addWidget(config_group)
        
        # 控制按钮
        control_layout = QHBoxLayout()
        
        self.start_button = QPushButton("▶️ 启动客户端")
        self.start_button.clicked.connect(self.start_client)
        control_layout.addWidget(self.start_button)
        
        self.stop_button = QPushButton("⏹️ 停止客户端")
        self.stop_button.clicked.connect(self.stop_client)
        self.stop_button.setEnabled(False)
        control_layout.addWidget(self.stop_button)
        
        self.save_config_button = QPushButton("💾 保存配置")
        self.save_config_button.clicked.connect(self.save_config)
        control_layout.addWidget(self.save_config_button)
        
        control_layout.addStretch()
        
        layout.addLayout(control_layout)
        
        # 状态组
        status_group = QGroupBox("运行状态")
        status_layout = QFormLayout()
        
        self.status_label = QLabel("⚫ 未连接")
        self.status_label.setStyleSheet("color: gray; font-weight: bold;")
        status_layout.addRow("连接状态:", self.status_label)
        
        self.task_count_label = QLabel("0")
        status_layout.addRow("当前任务:", self.task_count_label)
        
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        # 任务列表
        task_group = QGroupBox("下载任务")
        task_layout = QVBoxLayout()
        
        self.task_table = QTableWidget()
        self.task_table.setColumnCount(4)
        self.task_table.setHorizontalHeaderLabels([
            "文件名", "状态", "进度", "大小"
        ])
        
        header = self.task_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        
        self.task_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.task_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.task_table.setAlternatingRowColors(True)
        
        task_layout.addWidget(self.task_table)
        task_group.setLayout(task_layout)
        layout.addWidget(task_group)
        
        # 日志
        log_group = QGroupBox("运行日志")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        log_layout.addWidget(self.log_text)
        
        clear_log_button = QPushButton("清空日志")
        clear_log_button.clicked.connect(self.log_text.clear)
        log_layout.addWidget(clear_log_button)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        central_widget.setLayout(layout)
    
    def init_tray(self):
        """初始化系统托盘"""
        # 创建系统托盘图标
        self.tray_icon = QSystemTrayIcon(self)
        
        # 设置图标（使用默认应用图标或自定义）
        # 这里使用 Qt 内置图标，生产环境应使用自定义图标
        icon = self.style().standardIcon(self.style().SP_ComputerIcon)
        self.tray_icon.setIcon(icon)
        
        # 创建托盘菜单
        tray_menu = QMenu()
        
        # 显示/隐藏窗口
        self.show_action = QAction("显示主窗口", self)
        self.show_action.triggered.connect(self.show_window)
        tray_menu.addAction(self.show_action)
        
        self.hide_action = QAction("隐藏到托盘", self)
        self.hide_action.triggered.connect(self.hide_to_tray)
        tray_menu.addAction(self.hide_action)
        
        tray_menu.addSeparator()
        
        # 启动/停止客户端
        self.tray_start_action = QAction("启动客户端", self)
        self.tray_start_action.triggered.connect(self.start_client)
        tray_menu.addAction(self.tray_start_action)
        
        self.tray_stop_action = QAction("停止客户端", self)
        self.tray_stop_action.triggered.connect(self.stop_client)
        self.tray_stop_action.setEnabled(False)
        tray_menu.addAction(self.tray_stop_action)
        
        tray_menu.addSeparator()
        
        # 开机自启动
        self.autostart_action = QAction("开机自启动", self)
        self.autostart_action.setCheckable(True)
        self.autostart_action.setChecked(self.is_autostart_enabled())
        self.autostart_action.triggered.connect(self.toggle_autostart)
        tray_menu.addAction(self.autostart_action)
        
        tray_menu.addSeparator()
        
        # 退出
        quit_action = QAction("退出程序", self)
        quit_action.triggered.connect(self.quit_application)
        tray_menu.addAction(quit_action)
        
        # 设置菜单
        self.tray_icon.setContextMenu(tray_menu)
        
        # 双击托盘图标显示窗口
        self.tray_icon.activated.connect(self.on_tray_activated)
        
        # 显示托盘图标
        self.tray_icon.show()
        
        # 设置提示文字
        self.tray_icon.setToolTip(f"文件分发客户端 v{CLIENT_VERSION} - 未连接")
    
    def on_tray_activated(self, reason):
        """托盘图标被激活"""
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_window()
    
    def show_window(self):
        """显示主窗口"""
        self.show()
        self.activateWindow()
        self.raise_()
    
    def hide_to_tray(self):
        """隐藏到托盘"""
        self.hide()
        self.tray_icon.showMessage(
            "文件分发客户端",
            "程序已最小化到系统托盘",
            QSystemTrayIcon.Information,
            2000
        )
    
    def is_autostart_enabled(self):
        """检查是否已设置开机自启动"""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_READ
            )
            try:
                winreg.QueryValueEx(key, "FileDistributionClient")
                winreg.CloseKey(key)
                return True
            except WindowsError:
                winreg.CloseKey(key)
                return False
        except:
            return False
    
    def toggle_autostart(self):
        """切换开机自启动"""
        if self.autostart_action.isChecked():
            self.enable_autostart()
        else:
            self.disable_autostart()
    
    def enable_autostart(self):
        """启用开机自启动"""
        try:
            # 获取程序路径
            if getattr(sys, 'frozen', False):
                # 打包后的 exe
                app_path = sys.executable
            else:
                # 开发环境
                app_path = os.path.abspath(__file__)
            
            # 添加 --minimized 参数
            startup_command = f'"{app_path}" --minimized'
            
            # 写入注册表
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_WRITE
            )
            winreg.SetValueEx(
                key,
                "FileDistributionClient",
                0,
                winreg.REG_SZ,
                startup_command
            )
            winreg.CloseKey(key)
            
            QMessageBox.information(
                self,
                "成功",
                "已启用开机自启动\n程序将在系统启动时自动在后台运行"
            )
            self.add_log("已启用开机自启动")
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "错误",
                f"设置开机自启动失败：{str(e)}"
            )
            self.autostart_action.setChecked(False)
    
    def disable_autostart(self):
        """禁用开机自启动"""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_WRITE
            )
            try:
                winreg.DeleteValue(key, "FileDistributionClient")
                winreg.CloseKey(key)
                
                QMessageBox.information(
                    self,
                    "成功",
                    "已禁用开机自启动"
                )
                self.add_log("已禁用开机自启动")
                
            except WindowsError:
                winreg.CloseKey(key)
                
        except Exception as e:
            QMessageBox.critical(
                self,
                "错误",
                f"取消开机自启动失败：{str(e)}"
            )
            self.autostart_action.setChecked(True)
    
    def quit_application(self):
        """退出应用程序"""
        if self.is_running:
            reply = QMessageBox.question(
                self,
                "确认退出",
                "客户端正在运行，确定要退出吗？",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.stop_client()
                QApplication.quit()
        else:
            QApplication.quit()
    
    def load_config(self):
        """加载配置"""
        self.server_url_input.setText(settings.SERVER_URL)
        self.client_id_input.setText(settings.CLIENT_ID)
        self.client_token_input.setText(settings.CLIENT_TOKEN)
        self.download_dir_input.setText(settings.DOWNLOAD_DIR)
    
    def save_config(self):
        """保存配置到 .env 文件"""
        server_url = self.server_url_input.text().strip()
        client_id = self.client_id_input.text().strip()
        client_token = self.client_token_input.text().strip()
        download_dir = self.download_dir_input.text().strip()
        
        if not all([server_url, client_id, client_token, download_dir]):
            QMessageBox.warning(self, "提示", "请填写完整配置")
            return
        
        # 写入 .env 文件
        env_path = os.path.join(os.path.dirname(__file__), '..', 'client', '.env')
        
        try:
            with open(env_path, 'w', encoding='utf-8') as f:
                f.write(f"SERVER_URL={server_url}\n")
                f.write(f"WS_URL={server_url.replace('http', 'ws')}\n")
                f.write(f"CLIENT_ID={client_id}\n")
                f.write(f"CLIENT_TOKEN={client_token}\n")
                f.write(f"DOWNLOAD_DIR={download_dir}\n")
            
            QMessageBox.information(self, "成功", "配置已保存")
            self.add_log("配置已保存到 .env 文件")
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存配置失败: {str(e)}")
    
    def browse_download_dir(self):
        """浏览下载目录"""
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "选择下载目录",
            self.download_dir_input.text()
        )
        
        if dir_path:
            self.download_dir_input.setText(dir_path)
    
    def start_client(self):
        """启动客户端"""
        # 验证配置
        if not validate_config():
            QMessageBox.warning(
                self,
                "配置错误",
                "配置不完整，请检查：\n1. 客户端ID\n2. 客户端Token\n3. 服务器地址"
            )
            return
        
        # 确保目录存在
        ensure_directories()
        
        # 创建 WebSocket 客户端
        self.ws_client = WebSocketClient()
        
        # 启动客户端（异步）
        asyncio.ensure_future(self._run_client())
        
        self.is_running = True
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        
        # 更新托盘菜单
        self.tray_start_action.setEnabled(False)
        self.tray_stop_action.setEnabled(True)
        
        self.add_log("客户端启动中...")
    
    async def _run_client(self):
        """运行客户端（异步）"""
        try:
            await self.ws_client.run()
        except Exception as e:
            self.add_log(f"客户端错误: {str(e)}")
    
    def stop_client(self):
        """停止客户端"""
        if self.ws_client:
            self.ws_client.stop()
            self.ws_client = None
        
        self.is_running = False
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        
        # 更新托盘菜单
        self.tray_start_action.setEnabled(True)
        self.tray_stop_action.setEnabled(False)
        
        # 更新托盘提示
        self.tray_icon.setToolTip(f"文件分发客户端 v{CLIENT_VERSION} - 未连接")
        
        self.add_log("客户端已停止")
    
    def update_status(self):
        """更新状态"""
        if self.ws_client and self.ws_client.connected:
            self.status_label.setText("🟢 已连接")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
            
            # 更新托盘提示
            task_count = len(self.ws_client.current_tasks)
            self.tray_icon.setToolTip(f"文件分发客户端 v{CLIENT_VERSION} - 已连接\n当前任务: {task_count} 个")
            
            # 检测任务完成
            if self.last_task_count > 0 and task_count == 0:
                # 所有任务已完成，发送通知
                self.show_task_complete_notification()
            
            self.last_task_count = task_count
            self.task_count_label.setText(str(task_count))
            
            # 更新任务表格
            self.update_task_table()
        elif self.is_running:
            self.status_label.setText("🟡 连接中...")
            self.status_label.setStyleSheet("color: orange; font-weight: bold;")
            self.tray_icon.setToolTip(f"文件分发客户端 v{CLIENT_VERSION} - 连接中...")
        else:
            self.status_label.setText("⚫ 未连接")
            self.status_label.setStyleSheet("color: gray; font-weight: bold;")
            self.tray_icon.setToolTip(f"文件分发客户端 v{CLIENT_VERSION} - 未连接")
    
    def show_task_complete_notification(self):
        """显示任务完成通知"""
        if self.ws_client:
            # 统计已完成的任务
            completed_tasks = [
                task for task in self.ws_client.current_tasks.values()
                if task.status == "completed"
            ]
            
            if completed_tasks:
                message = f"已完成 {len(completed_tasks)} 个下载任务"
                
                # 显示托盘通知
                self.tray_icon.showMessage(
                    "任务完成",
                    message,
                    QSystemTrayIcon.Information,
                    5000  # 显示 5 秒
                )
                
                self.add_log(f"✓ {message}")
    
    def update_task_table(self):
        """更新任务表格"""
        if not self.ws_client:
            return
        
        self.task_table.setRowCount(0)
        
        for task_id, task in self.ws_client.current_tasks.items():
            row = self.task_table.rowCount()
            self.task_table.insertRow(row)
            
            # 文件名
            self.task_table.setItem(row, 0, QTableWidgetItem(task.filename))
            
            # 状态
            status_map = {
                "pending": "等待中",
                "downloading": "下载中",
                "completed": "已完成",
                "failed": "失败"
            }
            status_text = status_map.get(task.status, task.status)
            status_item = QTableWidgetItem(status_text)
            
            if task.status == "completed":
                status_item.setForeground(QColor(0, 128, 0))
            elif task.status == "failed":
                status_item.setForeground(QColor(255, 0, 0))
            elif task.status == "downloading":
                status_item.setForeground(QColor(0, 0, 255))
            
            self.task_table.setItem(row, 1, status_item)
            
            # 进度
            if task.total_chunks > 0:
                progress = int((task.downloaded_chunks / task.total_chunks) * 100)
                self.task_table.setItem(row, 2, QTableWidgetItem(f"{progress}%"))
            else:
                self.task_table.setItem(row, 2, QTableWidgetItem("0%"))
            
            # 大小
            size_mb = task.file_size / 1024 / 1024
            self.task_table.setItem(row, 3, QTableWidgetItem(f"{size_mb:.2f} MB"))
    
    def add_log(self, message: str):
        """添加日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")
    
    def closeEvent(self, event):
        """关闭事件 - 最小化到托盘而不是退出"""
        # 如果系统托盘可用，最小化到托盘而不是退出
        if self.tray_icon and self.tray_icon.isVisible():
            event.ignore()
            self.hide()
            
            # 只在第一次最小化时显示提示
            if not hasattr(self, '_tray_tip_shown'):
                self.tray_icon.showMessage(
                    "文件分发客户端",
                    "程序已最小化到系统托盘\n双击托盘图标可重新打开窗口",
                    QSystemTrayIcon.Information,
                    3000
                )
                self._tray_tip_shown = True
        else:
            # 如果托盘不可用，才询问是否退出
            if self.is_running:
                reply = QMessageBox.question(
                    self,
                    "确认退出",
                    "客户端正在运行，确定要退出吗？",
                    QMessageBox.Yes | QMessageBox.No
                )
                
                if reply == QMessageBox.Yes:
                    self.stop_client()
                    event.accept()
                else:
                    event.ignore()
            else:
                event.accept()


def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="文件分发系统客户端")
    parser.add_argument(
        '--minimized',
        action='store_true',
        help='后台启动，不显示主窗口'
    )
    args = parser.parse_args()
    
    # 高 DPI 支持（必须在创建 QApplication 之前设置）
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)

    app = QApplication(sys.argv)
    app.setApplicationName("文件分发系统客户端")
    
    # 设置应用不在所有窗口关闭时退出（因为有托盘图标）
    app.setQuitOnLastWindowClosed(False)
    
    # 首次启动检查防火墙
    check_firewall_on_startup()

    # 使用 qasync 将 Qt 事件循环与 asyncio 事件循环集成
    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    window = ClientGUI(start_minimized=args.minimized)
    
    # 如果不是后台启动，显示窗口
    if not args.minimized:
        window.show()

    with loop:
        loop.run_forever()


if __name__ == "__main__":
    main()

