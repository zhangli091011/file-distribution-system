# -*- coding: utf-8 -*-
"""
文件管理标签页
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QFileDialog,
    QMessageBox, QHeaderView, QProgressDialog, QLabel, QLineEdit
)
from PyQt5.QtCore import Qt
import os

from gui.api_client import APIClient


class FileTab(QWidget):
    """文件管理标签页"""
    
    def __init__(self, api_client: APIClient):
        super().__init__()
        self.api_client = api_client
        self.files = []
        
        self.init_ui()
        self.refresh()
    
    def init_ui(self):
        """初始化 UI"""
        layout = QVBoxLayout()
        
        # 工具栏
        toolbar = QHBoxLayout()
        
        self.upload_button = QPushButton("📤 上传文件")
        self.upload_button.clicked.connect(self.upload_file)
        toolbar.addWidget(self.upload_button)
        
        self.delete_button = QPushButton("🗑️ 删除文件")
        self.delete_button.clicked.connect(self.delete_file)
        toolbar.addWidget(self.delete_button)
        
        self.refresh_button = QPushButton("🔄 刷新")
        self.refresh_button.clicked.connect(self.refresh)
        toolbar.addWidget(self.refresh_button)
        
        toolbar.addStretch()
        
        # 搜索框
        search_label = QLabel("搜索:")
        toolbar.addWidget(search_label)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入文件名...")
        self.search_input.textChanged.connect(self.filter_files)
        self.search_input.setMaximumWidth(200)
        toolbar.addWidget(self.search_input)
        
        layout.addLayout(toolbar)
        
        # 文件列表表格
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "文件名", "大小", "SHA256", "上传者", "上传时间", "ID"
        ])
        
        # 设置列宽
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        
        layout.addWidget(self.table)
        
        # 统计信息
        self.info_label = QLabel("共 0 个文件")
        layout.addWidget(self.info_label)
        
        self.setLayout(layout)
    
    def refresh(self):
        """刷新文件列表"""
        try:
            self.files = self.api_client.get_files(limit=1000)
            self.update_table()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"刷新失败: {str(e)}")
    
    def update_table(self):
        """更新表格"""
        self.table.setRowCount(0)
        
        for file in self.files:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            # 文件名
            self.table.setItem(row, 0, QTableWidgetItem(file.get("filename", "")))
            
            # 大小
            size_mb = file.get("file_size", 0) / 1024 / 1024
            self.table.setItem(row, 1, QTableWidgetItem(f"{size_mb:.2f} MB"))
            
            # SHA256（截取前16位）
            sha256 = file.get("sha256", "")[:16] + "..."
            self.table.setItem(row, 2, QTableWidgetItem(sha256))
            
            # 上传者
            uploader = file.get("uploader_name", "未知")
            self.table.setItem(row, 3, QTableWidgetItem(uploader))
            
            # 上传时间
            created_at = file.get("created_at", "")[:19].replace("T", " ")
            self.table.setItem(row, 4, QTableWidgetItem(created_at))
            
            # ID（隐藏列）
            self.table.setItem(row, 5, QTableWidgetItem(file.get("id", "")))
        
        self.info_label.setText(f"共 {len(self.files)} 个文件")
    
    def filter_files(self):
        """过滤文件"""
        search_text = self.search_input.text().lower()
        
        for row in range(self.table.rowCount()):
            filename = self.table.item(row, 0).text().lower()
            if search_text in filename:
                self.table.setRowHidden(row, False)
            else:
                self.table.setRowHidden(row, True)
    
    def upload_file(self):
        """上传文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择要上传的文件",
            "",
            "所有文件 (*.*)"
        )
        
        if not file_path:
            return
        
        # 获取文件大小
        import os
        file_size = os.path.getsize(file_path)
        file_size_mb = file_size / 1024 / 1024
        
        # 显示进度对话框
        progress = QProgressDialog(
            f"正在上传文件...\n文件大小: {file_size_mb:.2f} MB",
            "取消",
            0,
            100,
            self
        )
        progress.setWindowModality(Qt.WindowModal)
        progress.setWindowTitle("上传文件")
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
                f"正在上传文件...\n"
                f"文件大小: {file_size_mb:.2f} MB\n"
                f"已上传: {uploaded / 1024 / 1024:.2f} MB ({percent}%)\n"
                f"上传速度: {speed_str}\n"
                f"剩余时间: {remaining_str}"
            )
            
            # 处理事件，保持界面响应
            from PyQt5.QtWidgets import QApplication
            QApplication.processEvents()
        
        try:
            # 上传文件
            result = self.api_client.upload_file(file_path, progress_callback=update_progress)
            
            progress.close()
            
            QMessageBox.information(
                self,
                "成功",
                f"文件上传成功！\n\n文件名: {result.get('filename')}\n大小: {result.get('file_size')} bytes"
            )
            
            # 刷新列表
            self.refresh()
            
        except Exception as e:
            progress.close()
            
            error_msg = str(e)
            if "用户取消" in error_msg:
                QMessageBox.information(self, "已取消", "上传已取消")
            else:
                QMessageBox.critical(self, "错误", f"上传失败: {error_msg}")
    
    def delete_file(self):
        """删除文件"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择要删除的文件")
            return
        
        # 确认删除
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除选中的 {len(selected_rows)} 个文件吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # 删除文件
        for index in selected_rows:
            row = index.row()
            file_id = self.table.item(row, 5).text()
            
            try:
                self.api_client.delete_file(file_id)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除失败: {str(e)}")
                return
        
        QMessageBox.information(self, "成功", "文件删除成功")
        self.refresh()

