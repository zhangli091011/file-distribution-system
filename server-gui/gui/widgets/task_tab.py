# -*- coding: utf-8 -*-
"""
任务管理标签页
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox,
    QHeaderView, QDialog, QFormLayout, QComboBox, QLabel, QLineEdit
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor

from gui.api_client import APIClient


class CreateTaskDialog(QDialog):
    """创建任务对话框"""
    
    def __init__(self, api_client: APIClient, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.result = None
        
        self.init_ui()
        self.load_data()
    
    def init_ui(self):
        """初始化 UI"""
        self.setWindowTitle("创建分发任务")
        self.setModal(True)
        self.resize(400, 250)
        
        layout = QFormLayout()
        
        # 选择文件
        self.file_combo = QComboBox()
        layout.addRow("选择文件:", self.file_combo)
        
        # 分发方式
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["按客户端", "按分组"])
        self.mode_combo.currentTextChanged.connect(self.on_mode_changed)
        layout.addRow("分发方式:", self.mode_combo)
        
        # 选择客户端
        self.client_combo = QComboBox()
        self.client_combo.setEditable(False)
        layout.addRow("选择客户端:", self.client_combo)
        
        # 选择分组
        self.group_combo = QComboBox()
        self.group_combo.setEditable(False)
        self.group_combo.setVisible(False)
        layout.addRow("选择分组:", self.group_combo)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        create_button = QPushButton("创建")
        create_button.clicked.connect(self.create_task)
        button_layout.addWidget(create_button)
        
        cancel_button = QPushButton("取消")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        
        layout.addRow("", button_layout)
        
        self.setLayout(layout)
    
    def load_data(self):
        """加载数据"""
        try:
            # 加载文件列表
            files = self.api_client.get_files(limit=1000)
            for file in files:
                self.file_combo.addItem(file["filename"], file["id"])
            
            # 加载客户端列表
            clients = self.api_client.get_clients(limit=1000)
            for client in clients:
                self.client_combo.addItem(client["name"], client["id"])
            
            # 加载分组列表
            groups = self.api_client.get_groups(limit=1000)
            for group in groups:
                self.group_combo.addItem(group["name"], group["id"])
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载数据失败: {str(e)}")
    
    def on_mode_changed(self, mode: str):
        """分发方式改变"""
        if mode == "按客户端":
            self.client_combo.setVisible(True)
            self.group_combo.setVisible(False)
        else:
            self.client_combo.setVisible(False)
            self.group_combo.setVisible(True)
    
    def create_task(self):
        """创建任务"""
        file_id = self.file_combo.currentData()
        mode = self.mode_combo.currentText()
        
        if not file_id:
            QMessageBox.warning(self, "提示", "请选择文件")
            return
        
        try:
            if mode == "按客户端":
                client_id = self.client_combo.currentData()
                if not client_id:
                    QMessageBox.warning(self, "提示", "请选择客户端")
                    return
                self.result = self.api_client.create_task(file_id, [client_id])
            else:
                group_id = self.group_combo.currentData()
                if not group_id:
                    QMessageBox.warning(self, "提示", "请选择分组")
                    return
                self.result = self.api_client.create_task_by_group(file_id, group_id)
            
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"创建任务失败: {str(e)}")


class TaskTab(QWidget):
    """任务管理标签页"""
    
    def __init__(self, api_client: APIClient):
        super().__init__()
        self.api_client = api_client
        self.tasks = []
        
        self.init_ui()
        self.refresh()
    
    def init_ui(self):
        """初始化 UI"""
        layout = QVBoxLayout()
        
        # 工具栏
        toolbar = QHBoxLayout()
        
        self.create_button = QPushButton("➕ 创建任务")
        self.create_button.clicked.connect(self.create_task)
        toolbar.addWidget(self.create_button)
        
        self.retry_button = QPushButton("🔄 重试任务")
        self.retry_button.clicked.connect(self.retry_task)
        toolbar.addWidget(self.retry_button)
        
        self.cancel_button = QPushButton("❌ 取消任务")
        self.cancel_button.clicked.connect(self.cancel_task)
        toolbar.addWidget(self.cancel_button)
        
        self.refresh_button = QPushButton("🔄 刷新")
        self.refresh_button.clicked.connect(self.refresh)
        toolbar.addWidget(self.refresh_button)
        
        toolbar.addStretch()
        
        # 状态过滤
        status_label = QLabel("状态:")
        toolbar.addWidget(status_label)
        
        self.status_combo = QComboBox()
        self.status_combo.addItems(["全部", "待处理", "下载中", "已完成", "失败"])
        self.status_combo.currentTextChanged.connect(self.filter_by_status)
        toolbar.addWidget(self.status_combo)
        
        layout.addLayout(toolbar)
        
        # 任务列表表格
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "文件名", "客户端", "状态", "进度", "重试次数", "创建时间", "完成时间", "ID"
        ])
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        
        layout.addWidget(self.table)
        
        # 统计信息
        self.info_label = QLabel("共 0 个任务")
        layout.addWidget(self.info_label)
        
        self.setLayout(layout)
    
    def refresh(self):
        """刷新任务列表"""
        try:
            self.tasks = self.api_client.get_tasks(limit=1000)
            self.update_table()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"刷新失败: {str(e)}")
    
    def update_table(self):
        """更新表格"""
        self.table.setRowCount(0)
        
        status_map = {
            "pending": "待处理",
            "downloading": "下载中",
            "completed": "已完成",
            "failed": "失败",
            "cancelled": "已取消"
        }
        
        for task in self.tasks:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            # 文件名
            filename = task.get("filename", "未知")
            self.table.setItem(row, 0, QTableWidgetItem(filename))
            
            # 客户端
            client_name = task.get("client_name", "未知")
            self.table.setItem(row, 1, QTableWidgetItem(client_name))
            
            # 状态
            status = task.get("status", "")
            status_text = status_map.get(status, status)
            status_item = QTableWidgetItem(status_text)
            
            # 根据状态设置颜色
            if status == "completed":
                status_item.setForeground(QColor(0, 128, 0))
            elif status == "failed":
                status_item.setForeground(QColor(255, 0, 0))
            elif status == "downloading":
                status_item.setForeground(QColor(0, 0, 255))
            
            self.table.setItem(row, 2, status_item)
            
            # 进度
            progress = task.get("progress", 0)
            self.table.setItem(row, 3, QTableWidgetItem(f"{progress}%"))
            
            # 重试次数
            retry_count = task.get("retry_count", 0)
            self.table.setItem(row, 4, QTableWidgetItem(str(retry_count)))
            
            # 创建时间
            created_at = task.get("created_at", "")[:19].replace("T", " ")
            self.table.setItem(row, 5, QTableWidgetItem(created_at))
            
            # 完成时间
            completed_at = task.get("completed_at", "")
            if completed_at:
                completed_at = completed_at[:19].replace("T", " ")
            else:
                completed_at = "-"
            self.table.setItem(row, 6, QTableWidgetItem(completed_at))
            
            # ID
            self.table.setItem(row, 7, QTableWidgetItem(task.get("id", "")))
        
        self.info_label.setText(f"共 {len(self.tasks)} 个任务")
    
    def filter_by_status(self):
        """按状态过滤"""
        status_text = self.status_combo.currentText()
        
        status_map = {
            "全部": None,
            "待处理": "待处理",
            "下载中": "下载中",
            "已完成": "已完成",
            "失败": "失败"
        }
        
        filter_status = status_map.get(status_text)
        
        for row in range(self.table.rowCount()):
            if filter_status is None:
                self.table.setRowHidden(row, False)
            else:
                status = self.table.item(row, 2).text()
                self.table.setRowHidden(row, status != filter_status)
    
    def create_task(self):
        """创建任务"""
        dialog = CreateTaskDialog(self.api_client, self)
        if dialog.exec_() == QDialog.Accepted:
            result = dialog.result
            if result:
                QMessageBox.information(
                    self,
                    "成功",
                    f"任务创建成功！\n\n总数: {result['total']}\n成功: {result['success']}"
                )
                self.refresh()
    
    def retry_task(self):
        """重试任务"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择要重试的任务")
            return
        
        for index in selected_rows:
            row = index.row()
            task_id = self.table.item(row, 7).text()
            
            try:
                self.api_client.retry_task(task_id)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"重试失败: {str(e)}")
                return
        
        QMessageBox.information(self, "成功", "任务已重新推送")
        self.refresh()
    
    def cancel_task(self):
        """取消任务"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择要取消的任务")
            return
        
        reply = QMessageBox.question(
            self,
            "确认取消",
            f"确定要取消选中的 {len(selected_rows)} 个任务吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        for index in selected_rows:
            row = index.row()
            task_id = self.table.item(row, 7).text()
            
            try:
                self.api_client.cancel_task(task_id)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"取消失败: {str(e)}")
                return
        
        QMessageBox.information(self, "成功", "任务已取消")
        self.refresh()

