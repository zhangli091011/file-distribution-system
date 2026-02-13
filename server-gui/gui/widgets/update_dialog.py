# -*- coding: utf-8 -*-
"""
远程更新对话框
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QMessageBox, QFileDialog,
    QTextEdit, QLineEdit, QCheckBox, QGroupBox, QFormLayout,
    QHeaderView, QProgressDialog
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor

from gui.api_client import APIClient
from gui.update_manager import UpdateManager


class AddUpdateDialog(QDialog):
    """添加更新包对话框"""
    
    def __init__(self, update_manager: UpdateManager, parent=None):
        super().__init__(parent)
        self.update_manager = update_manager
        self.update_file = None
        self.result = None
        
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("添加更新包")
        self.setModal(True)
        self.resize(600, 400)
        
        layout = QVBoxLayout()
        
        # 版本号
        version_layout = QHBoxLayout()
        version_layout.addWidget(QLabel("版本号:"))
        self.version_input = QLineEdit()
        self.version_input.setPlaceholderText("例如: 1.1.0")
        version_layout.addWidget(self.version_input)
        layout.addLayout(version_layout)
        
        # 选择更新包文件
        file_layout = QHBoxLayout()
        file_layout.addWidget(QLabel("更新包:"))
        self.file_label = QLabel("未选择文件")
        self.file_label.setStyleSheet("color: gray;")
        file_layout.addWidget(self.file_label)
        
        select_button = QPushButton("选择文件")
        select_button.clicked.connect(self.select_file)
        file_layout.addWidget(select_button)
        layout.addLayout(file_layout)
        
        # 更新日志
        layout.addWidget(QLabel("更新日志:"))
        self.changelog_input = QTextEdit()
        self.changelog_input.setPlaceholderText(
            "请输入更新内容，例如：\n"
            "- 修复了某某bug\n"
            "- 新增了某某功能\n"
            "- 优化了某某性能"
        )
        self.changelog_input.setMaximumHeight(150)
        layout.addWidget(self.changelog_input)
        
        # 强制更新选项
        self.force_update_checkbox = QCheckBox("强制更新（客户端必须更新）")
        layout.addWidget(self.force_update_checkbox)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        add_button = QPushButton("添加")
        add_button.clicked.connect(self.add_update)
        button_layout.addWidget(add_button)
        
        cancel_button = QPushButton("取消")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def select_file(self):
        """选择更新包文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择更新包文件",
            "",
            "ZIP文件 (*.zip);;所有文件 (*.*)"
        )
        
        if file_path:
            self.update_file = file_path
            import os
            filename = os.path.basename(file_path)
            size = os.path.getsize(file_path)
            size_mb = size / (1024 * 1024)
            
            self.file_label.setText(f"{filename} ({size_mb:.2f} MB)")
            self.file_label.setStyleSheet("color: black;")
    
    def add_update(self):
        """添加更新包"""
        version = self.version_input.text().strip()
        changelog = self.changelog_input.toPlainText().strip()
        force_update = self.force_update_checkbox.isChecked()
        
        if not version:
            QMessageBox.warning(self, "提示", "请输入版本号")
            return
        
        if not self.update_file:
            QMessageBox.warning(self, "提示", "请选择更新包文件")
            return
        
        # 获取文件大小
        import os
        file_size = os.path.getsize(self.update_file)
        file_size_mb = file_size / 1024 / 1024
        
        # 创建进度对话框
        progress = QProgressDialog(
            f"正在上传更新包到服务端...\n文件大小: {file_size_mb:.2f} MB",
            "取消",
            0,
            100,
            self
        )
        progress.setWindowTitle("上传更新包")
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)
        progress.show()
        
        # 进度回调函数
        def update_progress(uploaded, total, speed):
            if progress.wasCanceled():
                raise Exception("用户取消上传")
            
            percent = int((uploaded / total) * 100)
            progress.setValue(percent)
            
            # 格式化速度
            if speed > 1024 * 1024:  # > 1 MB/s
                speed_str = f"{speed / 1024 / 1024:.2f} MB/s"
            elif speed > 1024:  # > 1 KB/s
                speed_str = f"{speed / 1024:.2f} KB/s"
            else:
                speed_str = f"{speed:.0f} B/s"
            
            # 计算剩余时间
            if speed > 0:
                remaining_bytes = total - uploaded
                remaining_seconds = remaining_bytes / speed
                if remaining_seconds > 60:
                    remaining_str = f"{remaining_seconds / 60:.1f} 分钟"
                else:
                    remaining_str = f"{remaining_seconds:.0f} 秒"
            else:
                remaining_str = "计算中..."
            
            progress.setLabelText(
                f"正在上传更新包到服务端...\n"
                f"文件大小: {file_size_mb:.2f} MB\n"
                f"已上传: {uploaded / 1024 / 1024:.2f} MB ({percent}%)\n"
                f"上传速度: {speed_str}\n"
                f"剩余时间: {remaining_str}"
            )
            
            # 处理事件，保持界面响应
            from PyQt5.QtWidgets import QApplication
            QApplication.processEvents()
        
        try:
            self.result = self.update_manager.add_update_package(
                version,
                self.update_file,
                changelog,
                force_update,
                progress_callback=update_progress
            )
            
            progress.close()
            
            QMessageBox.information(
                self,
                "成功",
                f"更新包已成功上传到服务端！\n\n"
                f"版本: {version}\n"
                f"文件: {self.result['filename']}\n"
                f"大小: {self.result['size'] / 1024 / 1024:.2f} MB\n\n"
                f"现在可以推送更新到客户端了。"
            )
            
            self.accept()
            
        except Exception as e:
            progress.close()
            
            error_msg = str(e)
            if "用户取消" in error_msg:
                QMessageBox.information(self, "已取消", "上传已取消")
            else:
                QMessageBox.critical(
                    self, 
                    "上传失败", 
                    f"更新包上传到服务端失败！\n\n"
                    f"错误信息: {error_msg}\n\n"
                    f"请检查：\n"
                    f"1. 服务端是否正常运行\n"
                    f"2. 网络连接是否正常\n"
                    f"3. 是否有管理员权限\n"
                    f"4. Nginx是否配置了足够的上传大小限制"
                )


class PushUpdateDialog(QDialog):
    """推送更新对话框"""
    
    def __init__(
        self,
        update_manager: UpdateManager,
        update_info: dict,
        selected_clients: list = None,
        parent=None
    ):
        super().__init__(parent)
        self.update_manager = update_manager
        self.update_info = update_info
        self.selected_clients = selected_clients or []
        
        self.init_ui()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("推送更新")
        self.setModal(True)
        self.resize(500, 400)
        
        layout = QVBoxLayout()
        
        # 更新信息
        info_group = QGroupBox("更新信息")
        info_layout = QFormLayout()
        
        info_layout.addRow("版本:", QLabel(self.update_info["version"]))
        info_layout.addRow("文件:", QLabel(self.update_info["filename"]))
        
        size_mb = self.update_info["size"] / (1024 * 1024)
        info_layout.addRow("大小:", QLabel(f"{size_mb:.2f} MB"))
        
        force_text = "是" if self.update_info.get("force_update") else "否"
        info_layout.addRow("强制更新:", QLabel(force_text))
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        # 更新日志
        layout.addWidget(QLabel("更新日志:"))
        changelog_text = QTextEdit()
        changelog_text.setPlainText(self.update_info.get("changelog", "无"))
        changelog_text.setReadOnly(True)
        changelog_text.setMaximumHeight(100)
        layout.addWidget(changelog_text)
        
        # 推送目标
        target_group = QGroupBox("推送目标")
        target_layout = QVBoxLayout()
        
        if self.selected_clients:
            target_label = QLabel(f"已选择 {len(self.selected_clients)} 个客户端")
            target_label.setStyleSheet("color: blue;")
            target_layout.addWidget(target_label)
            
            # 显示客户端列表
            client_list = QTextEdit()
            client_names = [c.get("name", c.get("id")) for c in self.selected_clients]
            client_list.setPlainText("\n".join(client_names))
            client_list.setReadOnly(True)
            client_list.setMaximumHeight(100)
            target_layout.addWidget(client_list)
        else:
            target_label = QLabel("所有在线客户端")
            target_label.setStyleSheet("color: green; font-weight: bold;")
            target_layout.addWidget(target_label)
        
        target_group.setLayout(target_layout)
        layout.addWidget(target_group)
        
        # 警告信息
        warning_label = QLabel(
            "⚠️ 推送后，客户端将自动下载并应用更新。\n"
            "请确保更新包已经过充分测试！"
        )
        warning_label.setStyleSheet("color: orange;")
        warning_label.setWordWrap(True)
        layout.addWidget(warning_label)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        push_button = QPushButton("立即推送")
        push_button.clicked.connect(self.push_update)
        push_button.setStyleSheet("background-color: #4CAF50; color: white;")
        button_layout.addWidget(push_button)
        
        cancel_button = QPushButton("取消")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def push_update(self):
        """推送更新"""
        # 首先验证更新包是否在服务端
        reply = QMessageBox.question(
            self,
            "确认推送",
            f"确定要推送更新吗？\n\n"
            f"版本: {self.update_info['version']}\n"
            f"文件: {self.update_info['filename']}\n\n"
            f"⚠️ 推送后，客户端将立即开始下载并应用更新！\n"
            f"请确保更新包已成功上传到服务端。",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # 创建进度对话框
        progress = QProgressDialog("正在推送更新通知到客户端...", "取消", 0, 0, self)
        progress.setWindowTitle("推送更新")
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)
        progress.show()
        
        try:
            # 推送更新
            client_ids = [c["id"] for c in self.selected_clients] if self.selected_clients else None
            
            result = self.update_manager.push_update_notification(
                client_ids=client_ids,
                update_info=self.update_info
            )
            
            progress.close()
            
            # 显示结果
            success_count = result.get("success", 0)
            failed_count = result.get("failed", 0)
            total_count = result.get("total", 0)
            
            if failed_count == 0:
                QMessageBox.information(
                    self,
                    "成功",
                    f"更新推送成功！\n\n"
                    f"成功: {success_count}/{total_count} 个客户端"
                )
                self.accept()
            else:
                QMessageBox.warning(
                    self,
                    "部分成功",
                    f"更新推送完成，但有部分失败。\n\n"
                    f"成功: {success_count}/{total_count}\n"
                    f"失败: {failed_count}/{total_count}"
                )
                self.accept()
                
        except Exception as e:
            progress.close()
            QMessageBox.critical(self, "错误", f"推送失败: {str(e)}")


class UpdateManagementDialog(QDialog):
    """更新管理对话框"""
    
    def __init__(self, api_client: APIClient, selected_clients: list = None, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.selected_clients = selected_clients or []
        self.update_manager = UpdateManager(api_client)
        
        self.init_ui()
        self.refresh_updates()
    
    def init_ui(self):
        """初始化UI"""
        self.setWindowTitle("远程更新管理")
        self.setModal(True)
        self.resize(800, 500)
        
        layout = QVBoxLayout()
        
        # 工具栏
        toolbar = QHBoxLayout()
        
        add_button = QPushButton("➕ 添加更新包")
        add_button.clicked.connect(self.add_update)
        toolbar.addWidget(add_button)
        
        push_button = QPushButton("📤 推送更新")
        push_button.clicked.connect(self.push_update)
        toolbar.addWidget(push_button)
        
        delete_button = QPushButton("🗑️ 删除")
        delete_button.clicked.connect(self.delete_update)
        toolbar.addWidget(delete_button)
        
        refresh_button = QPushButton("🔄 刷新")
        refresh_button.clicked.connect(self.refresh_updates)
        toolbar.addWidget(refresh_button)
        
        toolbar.addStretch()
        
        close_button = QPushButton("关闭")
        close_button.clicked.connect(self.accept)
        toolbar.addWidget(close_button)
        
        layout.addLayout(toolbar)
        
        # 更新包列表
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "版本", "文件名", "大小", "强制更新", "创建时间", "更新日志"
        ])
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.Stretch)
        
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        
        layout.addWidget(self.table)
        
        # 统计信息
        self.info_label = QLabel()
        layout.addWidget(self.info_label)
        
        # 推送目标信息
        if self.selected_clients:
            target_label = QLabel(
                f"📌 当前选择了 {len(self.selected_clients)} 个客户端，"
                f"推送更新将仅发送给这些客户端"
            )
            target_label.setStyleSheet("color: blue; padding: 5px;")
            layout.addWidget(target_label)
        
        self.setLayout(layout)
    
    def refresh_updates(self):
        """刷新更新列表"""
        self.table.setRowCount(0)
        
        updates = self.update_manager.get_updates()
        
        for update in updates:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            # 版本
            version_item = QTableWidgetItem(update["version"])
            version_item.setData(Qt.UserRole, update)  # 存储完整数据
            self.table.setItem(row, 0, version_item)
            
            # 文件名
            self.table.setItem(row, 1, QTableWidgetItem(update["filename"]))
            
            # 大小
            size_mb = update["size"] / (1024 * 1024)
            self.table.setItem(row, 2, QTableWidgetItem(f"{size_mb:.2f} MB"))
            
            # 强制更新
            force_text = "是" if update.get("force_update") else "否"
            force_item = QTableWidgetItem(force_text)
            if update.get("force_update"):
                force_item.setForeground(QColor(255, 0, 0))
            self.table.setItem(row, 3, force_item)
            
            # 创建时间
            created_at = update.get("created_at", "")[:19].replace("T", " ")
            self.table.setItem(row, 4, QTableWidgetItem(created_at))
            
            # 更新日志（截取前50字符）
            changelog = update.get("changelog", "")
            if len(changelog) > 50:
                changelog = changelog[:50] + "..."
            self.table.setItem(row, 5, QTableWidgetItem(changelog))
        
        # 更新统计信息
        stats = self.update_manager.get_update_stats()
        total_size_mb = stats["total_size"] / (1024 * 1024)
        
        self.info_label.setText(
            f"共 {stats['total_updates']} 个更新包，"
            f"总大小 {total_size_mb:.2f} MB，"
            f"当前版本: {stats['current_version']}"
        )
    
    def add_update(self):
        """添加更新包"""
        dialog = AddUpdateDialog(self.update_manager, self)
        if dialog.exec_() == QDialog.Accepted:
            self.refresh_updates()
    
    def push_update(self):
        """推送更新"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择要推送的更新包")
            return
        
        row = selected_rows[0].row()
        update_info = self.table.item(row, 0).data(Qt.UserRole)
        
        dialog = PushUpdateDialog(
            self.update_manager,
            update_info,
            self.selected_clients,
            self
        )
        dialog.exec_()
    
    def delete_update(self):
        """删除更新包"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择要删除的更新包")
            return
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            "确定要删除选中的更新包吗？\n删除后无法恢复！",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        row = selected_rows[0].row()
        update_info = self.table.item(row, 0).data(Qt.UserRole)
        version = update_info["version"]
        
        try:
            self.update_manager.delete_update(version)
            QMessageBox.information(self, "成功", "更新包删除成功")
            self.refresh_updates()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"删除失败: {str(e)}")
