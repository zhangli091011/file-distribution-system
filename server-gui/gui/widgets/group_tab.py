# -*- coding: utf-8 -*-
"""
分组管理标签页
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox,
    QHeaderView, QDialog, QFormLayout, QLineEdit, QTextEdit
)

from gui.api_client import APIClient


class GroupDialog(QDialog):
    """分组对话框"""
    
    def __init__(self, api_client: APIClient, group_data=None, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.group_data = group_data
        self.result = None
        
        self.init_ui()
        if group_data:
            self.load_group_data()
    
    def init_ui(self):
        """初始化 UI"""
        title = "编辑分组" if self.group_data else "创建分组"
        self.setWindowTitle(title)
        self.setModal(True)
        self.resize(400, 250)
        
        layout = QFormLayout()
        
        # 分组名称
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("请输入分组名称")
        layout.addRow("分组名称:", self.name_input)
        
        # 描述
        self.desc_input = QTextEdit()
        self.desc_input.setPlaceholderText("请输入分组描述（可选）")
        self.desc_input.setMaximumHeight(100)
        layout.addRow("描述:", self.desc_input)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        save_button = QPushButton("保存")
        save_button.clicked.connect(self.save_group)
        button_layout.addWidget(save_button)
        
        cancel_button = QPushButton("取消")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        
        layout.addRow("", button_layout)
        
        self.setLayout(layout)
    
    def load_group_data(self):
        """加载分组数据"""
        self.name_input.setText(self.group_data.get("name", ""))
        self.desc_input.setPlainText(self.group_data.get("description", ""))
    
    def save_group(self):
        """保存分组"""
        name = self.name_input.text().strip()
        description = self.desc_input.toPlainText().strip()
        
        if not name:
            QMessageBox.warning(self, "提示", "请输入分组名称")
            return
        
        try:
            if self.group_data:
                # 更新分组
                self.result = self.api_client.update_group(
                    self.group_data["id"],
                    name=name,
                    description=description if description else None
                )
            else:
                # 创建分组
                self.result = self.api_client.create_group(
                    name,
                    description if description else None
                )
            
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败: {str(e)}")


class GroupTab(QWidget):
    """分组管理标签页"""
    
    def __init__(self, api_client: APIClient):
        super().__init__()
        self.api_client = api_client
        self.groups = []
        
        self.init_ui()
        self.refresh()
    
    def init_ui(self):
        """初始化 UI"""
        layout = QVBoxLayout()
        
        # 工具栏
        toolbar = QHBoxLayout()
        
        self.create_button = QPushButton("➕ 创建分组")
        self.create_button.clicked.connect(self.create_group)
        toolbar.addWidget(self.create_button)
        
        self.edit_button = QPushButton("✏️ 编辑分组")
        self.edit_button.clicked.connect(self.edit_group)
        toolbar.addWidget(self.edit_button)
        
        self.delete_button = QPushButton("🗑️ 删除分组")
        self.delete_button.clicked.connect(self.delete_group)
        toolbar.addWidget(self.delete_button)
        
        self.refresh_button = QPushButton("🔄 刷新")
        self.refresh_button.clicked.connect(self.refresh)
        toolbar.addWidget(self.refresh_button)
        
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
        
        # 分组列表表格
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            "分组名称", "描述", "客户端数量", "ID"
        ])
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        
        layout.addWidget(self.table)
        
        self.setLayout(layout)
    
    def refresh(self):
        """刷新分组列表"""
        try:
            self.groups = self.api_client.get_groups(limit=1000)
            self.update_table()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"刷新失败: {str(e)}")
    
    def update_table(self):
        """更新表格"""
        self.table.setRowCount(0)
        
        for group in self.groups:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            # 分组名称
            self.table.setItem(row, 0, QTableWidgetItem(group.get("name", "")))
            
            # 描述
            desc = group.get("description", "")
            self.table.setItem(row, 1, QTableWidgetItem(desc))
            
            # 客户端数量
            client_count = group.get("client_count", 0)
            self.table.setItem(row, 2, QTableWidgetItem(str(client_count)))
            
            # ID
            self.table.setItem(row, 3, QTableWidgetItem(group.get("id", "")))
    
    def create_group(self):
        """创建分组"""
        dialog = GroupDialog(self.api_client, parent=self)
        if dialog.exec_() == QDialog.Accepted:
            QMessageBox.information(self, "成功", "分组创建成功")
            self.refresh()
    
    def edit_group(self):
        """编辑分组"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择要编辑的分组")
            return
        
        row = selected_rows[0].row()
        group_id = self.table.item(row, 3).text()
        
        try:
            group_data = next(g for g in self.groups if g["id"] == group_id)
            
            dialog = GroupDialog(self.api_client, group_data, self)
            if dialog.exec_() == QDialog.Accepted:
                QMessageBox.information(self, "成功", "分组更新成功")
                self.refresh()
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"编辑失败: {str(e)}")
    
    def delete_group(self):
        """删除分组"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择要删除的分组")
            return
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除选中的 {len(selected_rows)} 个分组吗？\n分组下的客户端不会被删除。",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        for index in selected_rows:
            row = index.row()
            group_id = self.table.item(row, 3).text()
            
            try:
                self.api_client.delete_group(group_id)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除失败: {str(e)}")
                return
        
        QMessageBox.information(self, "成功", "分组删除成功")
        self.refresh()

