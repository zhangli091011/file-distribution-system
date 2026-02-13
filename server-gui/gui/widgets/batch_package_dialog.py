# -*- coding: utf-8 -*-
"""
批量打包对话框
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QFileDialog, QProgressDialog, QTextEdit, QGroupBox, QCheckBox,
    QWidget, QSpinBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QMutex, QMutexLocker
from PyQt5.QtGui import QColor
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

from gui.api_client import APIClient
from gui.package_builder import ClientPackageBuilder


class BatchPackageBuildThread(QThread):
    """批量打包构建线程（支持多线程并行）"""
    
    progress = pyqtSignal(str)  # 当前进度消息
    client_started = pyqtSignal(int, str)  # (索引, 客户端名称)
    client_finished = pyqtSignal(int, bool, str)  # (索引, 是否成功, 消息)
    all_finished = pyqtSignal(int, int)  # (成功数, 失败数)
    
    def __init__(self, builder, clients, server_url, output_dir, max_workers=2):
        super().__init__()
        self.builder = builder
        self.clients = clients
        self.server_url = server_url
        self.output_dir = output_dir
        self.max_workers = max_workers
        self.should_stop = False
        self.success_count = 0
        self.failed_count = 0
        self.mutex = QMutex()
    
    def stop(self):
        """停止打包"""
        self.should_stop = True
    
    def run(self):
        """执行批量打包（多线程）"""
        total = len(self.clients)
        
        self.progress.emit(f"开始批量打包 {total} 个客户端（并行数: {self.max_workers}）\n")
        
        # 使用线程池并行打包
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任务
            future_to_index = {}
            
            for i, client in enumerate(self.clients):
                if self.should_stop:
                    break
                
                # 为每个客户端创建独立的构建器实例（避免冲突）
                builder = ClientPackageBuilder()
                
                # 提交任务
                future = executor.submit(
                    self._build_single_package,
                    i,
                    builder,
                    client
                )
                future_to_index[future] = i
            
            # 处理完成的任务
            for future in as_completed(future_to_index):
                if self.should_stop:
                    break
                
                index = future_to_index[future]
                try:
                    success, message = future.result()
                    
                    with QMutexLocker(self.mutex):
                        if success:
                            self.success_count += 1
                        else:
                            self.failed_count += 1
                    
                    self.client_finished.emit(index, success, message)
                    
                except Exception as e:
                    with QMutexLocker(self.mutex):
                        self.failed_count += 1
                    self.client_finished.emit(index, False, str(e))
        
        # 通知完成
        self.all_finished.emit(self.success_count, self.failed_count)
    
    def _build_single_package(self, index, builder, client):
        """构建单个安装包"""
        client_name = client['name']
        client_id = client['id']
        client_token = client['token']
        
        # 通知开始
        self.client_started.emit(index, client_name)
        self.progress.emit(f"[{index+1}/{len(self.clients)}] 开始打包: {client_name}")
        
        try:
            output_path = builder.build_package(
                client_name,
                client_id,
                client_token,
                self.server_url,
                self.output_dir,
                progress_callback=lambda msg: self.progress.emit(f"  [{client_name}] {msg}")
            )
            
            self.progress.emit(f"  ✅ [{client_name}] 成功: {os.path.basename(output_path)}\n")
            return True, output_path
            
        except Exception as e:
            error_msg = str(e)
            self.progress.emit(f"  ❌ [{client_name}] 失败: {error_msg}\n")
            return False, error_msg


class BatchPackageDialog(QDialog):
    """批量打包对话框"""
    
    def __init__(self, api_client: APIClient, selected_clients=None, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.selected_clients = selected_clients or []
        self.all_clients = []
        self.build_thread = None
        
        self.init_ui()
        self.load_clients()
    
    def init_ui(self):
        """初始化 UI"""
        self.setWindowTitle("批量生成客户端安装包")
        self.setModal(True)
        self.resize(900, 700)
        
        layout = QVBoxLayout()
        
        # 说明
        info_label = QLabel(
            "批量生成客户端安装包，适合大规模部署场景。\n"
            "选择要生成安装包的客户端，系统将自动为每个客户端生成预配置的安装包。"
        )
        info_label.setWordWrap(True)
        info_label.setStyleSheet("color: #666; padding: 10px; background: #f0f0f0; border-radius: 5px;")
        layout.addWidget(info_label)
        
        # 客户端选择
        client_group = QGroupBox("选择客户端")
        client_layout = QVBoxLayout()
        
        # 工具栏
        toolbar = QHBoxLayout()
        
        self.select_all_button = QPushButton("✓ 全选")
        self.select_all_button.clicked.connect(self.select_all)
        toolbar.addWidget(self.select_all_button)
        
        self.deselect_all_button = QPushButton("✗ 取消全选")
        self.deselect_all_button.clicked.connect(self.deselect_all)
        toolbar.addWidget(self.deselect_all_button)
        
        toolbar.addStretch()
        
        # 并行数设置
        parallel_label = QLabel("并行数:")
        toolbar.addWidget(parallel_label)
        
        self.parallel_spinbox = QSpinBox()
        self.parallel_spinbox.setMinimum(1)
        self.parallel_spinbox.setMaximum(4)
        self.parallel_spinbox.setValue(2)
        self.parallel_spinbox.setToolTip("同时打包的客户端数量（建议2-3个）")
        toolbar.addWidget(self.parallel_spinbox)
        
        self.selected_count_label = QLabel("已选择: 0 个")
        self.selected_count_label.setStyleSheet("font-weight: bold;")
        toolbar.addWidget(self.selected_count_label)
        
        client_layout.addLayout(toolbar)
        
        # 客户端列表
        self.client_table = QTableWidget()
        self.client_table.setColumnCount(4)
        self.client_table.setHorizontalHeaderLabels([
            "选择", "客户端名称", "分组", "状态"
        ])
        
        header = self.client_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        
        self.client_table.setSelectionMode(QTableWidget.NoSelection)
        self.client_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.client_table.setAlternatingRowColors(True)
        self.client_table.itemChanged.connect(self.update_selected_count)
        
        client_layout.addWidget(self.client_table)
        
        client_group.setLayout(client_layout)
        layout.addWidget(client_group)
        
        # 打包日志
        log_group = QGroupBox("打包日志")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(200)
        log_layout.addWidget(self.log_text)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.start_button = QPushButton("🚀 开始批量打包")
        self.start_button.clicked.connect(self.start_batch_build)
        self.start_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        button_layout.addWidget(self.start_button)
        
        self.stop_button = QPushButton("⏹️ 停止")
        self.stop_button.clicked.connect(self.stop_batch_build)
        self.stop_button.setEnabled(False)
        button_layout.addWidget(self.stop_button)
        
        button_layout.addStretch()
        
        self.close_button = QPushButton("关闭")
        self.close_button.clicked.connect(self.close)
        button_layout.addWidget(self.close_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def load_clients(self):
        """加载客户端列表"""
        try:
            self.all_clients = self.api_client.get_clients(limit=1000)
            self.update_client_table()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载客户端列表失败: {str(e)}")
    
    def update_client_table(self):
        """更新客户端表格"""
        self.client_table.setRowCount(0)
        
        # 如果有预选的客户端，创建ID集合
        selected_ids = {c['id'] for c in self.selected_clients} if self.selected_clients else set()
        
        for client in self.all_clients:
            row = self.client_table.rowCount()
            self.client_table.insertRow(row)
            
            # 复选框
            checkbox = QCheckBox()
            # 如果是预选的客户端，默认选中
            if selected_ids and client['id'] in selected_ids:
                checkbox.setChecked(True)
            checkbox.stateChanged.connect(self.update_selected_count)
            
            checkbox_widget = QWidget()
            checkbox_layout = QHBoxLayout(checkbox_widget)
            checkbox_layout.addWidget(checkbox)
            checkbox_layout.setAlignment(Qt.AlignCenter)
            checkbox_layout.setContentsMargins(0, 0, 0, 0)
            
            self.client_table.setCellWidget(row, 0, checkbox_widget)
            
            # 客户端名称
            self.client_table.setItem(row, 1, QTableWidgetItem(client.get("name", "")))
            
            # 分组
            group_name = client.get("group_name", "无")
            self.client_table.setItem(row, 2, QTableWidgetItem(group_name))
            
            # 状态（用于显示打包结果）
            status_item = QTableWidgetItem("等待中")
            status_item.setForeground(QColor(128, 128, 128))
            self.client_table.setItem(row, 3, status_item)
        
        self.update_selected_count()
    
    def select_all(self):
        """全选"""
        for row in range(self.client_table.rowCount()):
            checkbox_widget = self.client_table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox:
                    checkbox.setChecked(True)
    
    def deselect_all(self):
        """取消全选"""
        for row in range(self.client_table.rowCount()):
            checkbox_widget = self.client_table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox:
                    checkbox.setChecked(False)
    
    def update_selected_count(self):
        """更新选中数量"""
        count = 0
        for row in range(self.client_table.rowCount()):
            checkbox_widget = self.client_table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    count += 1
        
        self.selected_count_label.setText(f"已选择: {count} 个")
    
    def get_selected_clients(self):
        """获取选中的客户端"""
        selected = []
        
        for row in range(self.client_table.rowCount()):
            checkbox_widget = self.client_table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                
                if checkbox and checkbox.isChecked():
                    client = self.all_clients[row]
                    selected.append(client)
        
        return selected
    
    def start_batch_build(self):
        """开始批量打包"""
        selected_clients = self.get_selected_clients()
        
        if not selected_clients:
            QMessageBox.warning(self, "提示", "请至少选择一个客户端")
            return
        
        # 选择输出目录
        output_dir = QFileDialog.getExistingDirectory(
            self,
            "选择安装包保存位置",
            os.path.expanduser("~/Desktop")
        )
        
        if not output_dir:
            return
        
        # 获取并行数
        max_workers = self.parallel_spinbox.value()
        
        # 确认
        reply = QMessageBox.question(
            self,
            "确认批量打包",
            f"将为 {len(selected_clients)} 个客户端生成安装包\n\n"
            f"保存位置: {output_dir}\n"
            f"并行数: {max_workers} 个\n"
            f"预计耗时: {len(selected_clients) * 3 // max_workers} - {len(selected_clients) * 5 // max_workers} 分钟\n\n"
            "确认开始？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # 获取完整的客户端信息（包含token）
        clients_with_token = []
        for client in selected_clients:
            try:
                full_client = self.api_client.get_client(client['id'])
                clients_with_token.append(full_client)
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "错误",
                    f"获取客户端 '{client['name']}' 信息失败: {str(e)}"
                )
                return
        
        # 创建打包器
        builder = ClientPackageBuilder()
        
        # 检查依赖
        deps = builder.check_dependencies()
        if not deps['pyinstaller']:
            QMessageBox.critical(
                self,
                "错误",
                "未安装 PyInstaller\n\n请先运行: pip install pyinstaller"
            )
            return
        
        if not deps['client_gui_exists'] or not deps['client_exists']:
            QMessageBox.critical(
                self,
                "错误",
                "找不到客户端源代码！\n请确保 client-gui 和 client 目录存在。"
            )
            return
        
        # 清空日志
        self.log_text.clear()
        self.add_log("="*60)
        self.add_log(f"开始批量打包 {len(clients_with_token)} 个客户端")
        self.add_log(f"输出目录: {output_dir}")
        self.add_log(f"并行数: {max_workers} 个")
        self.add_log("="*60 + "\n")
        
        # 重置状态
        for row in range(self.client_table.rowCount()):
            checkbox_widget = self.client_table.cellWidget(row, 0)
            if checkbox_widget:
                checkbox = checkbox_widget.findChild(QCheckBox)
                if checkbox and checkbox.isChecked():
                    status_item = self.client_table.item(row, 3)
                    if status_item:
                        status_item.setText("等待中")
                        status_item.setForeground(QColor(128, 128, 128))
        
        # 禁用按钮
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.close_button.setEnabled(False)
        
        # 获取服务器地址
        server_url = self.api_client.base_url
        
        # 创建打包线程
        self.build_thread = BatchPackageBuildThread(
            builder,
            clients_with_token,
            server_url,
            output_dir,
            max_workers  # 传入并行数
        )
        
        # 连接信号
        self.build_thread.progress.connect(self.add_log)
        self.build_thread.client_started.connect(self.on_client_started)
        self.build_thread.client_finished.connect(self.on_client_finished)
        self.build_thread.all_finished.connect(self.on_all_finished)
        
        # 启动打包
        self.build_thread.start()
    
    def stop_batch_build(self):
        """停止批量打包"""
        if self.build_thread:
            reply = QMessageBox.question(
                self,
                "确认停止",
                "确定要停止批量打包吗？\n\n已完成的安装包将保留。",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.build_thread.stop()
                self.add_log("\n⚠️  用户取消了批量打包")
    
    def on_client_started(self, index, client_name):
        """客户端开始打包"""
        # 查找对应的行
        for row in range(self.client_table.rowCount()):
            if self.client_table.item(row, 1).text() == client_name:
                status_item = self.client_table.item(row, 3)
                if status_item:
                    status_item.setText("打包中...")
                    status_item.setForeground(QColor(0, 0, 255))
                break
    
    def on_client_finished(self, index, success, message):
        """客户端打包完成"""
        # 获取客户端名称
        selected_clients = self.get_selected_clients()
        if index < len(selected_clients):
            client_name = selected_clients[index]['name']
            
            # 查找对应的行
            for row in range(self.client_table.rowCount()):
                if self.client_table.item(row, 1).text() == client_name:
                    status_item = self.client_table.item(row, 3)
                    if status_item:
                        if success:
                            status_item.setText("✅ 成功")
                            status_item.setForeground(QColor(0, 128, 0))
                        else:
                            status_item.setText("❌ 失败")
                            status_item.setForeground(QColor(255, 0, 0))
                    break
    
    def on_all_finished(self, success_count, failed_count):
        """全部打包完成"""
        self.add_log("\n" + "="*60)
        self.add_log("批量打包完成")
        self.add_log("="*60)
        self.add_log(f"✅ 成功: {success_count} 个")
        self.add_log(f"❌ 失败: {failed_count} 个")
        self.add_log("="*60)
        
        # 恢复按钮
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.close_button.setEnabled(True)
        
        # 显示完成消息
        QMessageBox.information(
            self,
            "批量打包完成",
            f"批量打包已完成！\n\n"
            f"✅ 成功: {success_count} 个\n"
            f"❌ 失败: {failed_count} 个"
        )
    
    def add_log(self, message):
        """添加日志"""
        self.log_text.append(message)
        # 滚动到底部
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )
    
    def closeEvent(self, event):
        """关闭事件"""
        if self.build_thread and self.build_thread.isRunning():
            reply = QMessageBox.question(
                self,
                "确认关闭",
                "批量打包正在进行中，确定要关闭吗？\n\n已完成的安装包将保留。",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.build_thread.stop()
                self.build_thread.wait()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
