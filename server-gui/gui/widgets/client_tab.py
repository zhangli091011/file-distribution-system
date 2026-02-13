# -*- coding: utf-8 -*-
"""
客户端管理标签页
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox,
    QHeaderView, QDialog, QFormLayout, QLineEdit, QComboBox, QTextEdit, QLabel,
    QProgressDialog, QFileDialog, QApplication
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor
import os

from gui.api_client import APIClient
from gui.package_builder import ClientPackageBuilder
from gui.async_loader import AsyncLoader
from gui.widgets.update_dialog import UpdateManagementDialog
from gui.widgets.batch_package_dialog import BatchPackageDialog


class PackageBuildThread(QThread):
    """打包构建线程"""
    
    progress = pyqtSignal(str)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)
    
    def __init__(self, builder, client_name, client_id, client_token, server_url, output_dir):
        super().__init__()
        self.builder = builder
        self.client_name = client_name
        self.client_id = client_id
        self.client_token = client_token
        self.server_url = server_url
        self.output_dir = output_dir
    
    def run(self):
        """执行打包"""
        try:
            output_path = self.builder.build_package(
                self.client_name,
                self.client_id,
                self.client_token,
                self.server_url,
                self.output_dir,
                progress_callback=self.progress.emit
            )
            self.finished.emit(output_path)
        except Exception as e:
            self.error.emit(str(e))


class ClientDialog(QDialog):
    """客户端对话框"""
    
    def __init__(self, api_client: APIClient, client_data=None, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.client_data = client_data
        self.result = None
        
        self.init_ui()
        if client_data:
            self.load_client_data()
    
    def init_ui(self):
        """初始化 UI"""
        title = "编辑客户端" if self.client_data else "创建客户端"
        self.setWindowTitle(title)
        self.setModal(True)
        self.resize(500, 300)
        
        layout = QFormLayout()
        
        # 客户端名称
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("请输入客户端名称")
        layout.addRow("客户端名称:", self.name_input)
        
        # 选择分组
        self.group_combo = QComboBox()
        self.group_combo.addItem("无分组", None)
        
        try:
            groups = self.api_client.get_groups(limit=1000)
            for group in groups:
                self.group_combo.addItem(group["name"], group["id"])
        except:
            pass
        
        layout.addRow("所属分组:", self.group_combo)
        
        # 如果是创建模式，显示生成的信息
        if not self.client_data:
            info_label = QLabel("创建后将生成客户端ID和Token，请妥善保管")
            info_label.setStyleSheet("color: blue;")
            layout.addRow("", info_label)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        save_button = QPushButton("保存")
        save_button.clicked.connect(self.save_client)
        button_layout.addWidget(save_button)
        
        cancel_button = QPushButton("取消")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        
        layout.addRow("", button_layout)
        
        self.setLayout(layout)
    
    def load_client_data(self):
        """加载客户端数据"""
        self.name_input.setText(self.client_data.get("name", ""))
        
        group_id = self.client_data.get("group_id")
        if group_id:
            for i in range(self.group_combo.count()):
                if self.group_combo.itemData(i) == group_id:
                    self.group_combo.setCurrentIndex(i)
                    break
    
    def save_client(self):
        """保存客户端"""
        name = self.name_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "提示", "请输入客户端名称")
            return
        
        group_id = self.group_combo.currentData()
        
        try:
            if self.client_data:
                # 更新客户端
                self.result = self.api_client.update_client(
                    self.client_data["id"],
                    name=name,
                    group_id=group_id
                )
            else:
                # 创建客户端
                self.result = self.api_client.create_client(name, group_id)
            
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败: {str(e)}")


class ClientTab(QWidget):
    """客户端管理标签页"""
    
    def __init__(self, api_client: APIClient):
        super().__init__()
        self.api_client = api_client
        self.clients = []
        self.is_loading = False  # 加载状态标志
        
        self.init_ui()
        # 不在初始化时刷新，由主窗口控制首次加载
        # self.refresh()
    
    def init_ui(self):
        """初始化 UI"""
        layout = QVBoxLayout()
        
        # 工具栏
        toolbar = QHBoxLayout()
        
        self.create_button = QPushButton("➕ 创建客户端")
        self.create_button.clicked.connect(self.create_client)
        toolbar.addWidget(self.create_button)
        
        self.edit_button = QPushButton("✏️ 编辑客户端")
        self.edit_button.clicked.connect(self.edit_client)
        toolbar.addWidget(self.edit_button)
        
        self.delete_button = QPushButton("🗑️ 删除客户端")
        self.delete_button.clicked.connect(self.delete_client)
        toolbar.addWidget(self.delete_button)
        
        self.token_button = QPushButton("🔑 查看Token")
        self.token_button.clicked.connect(self.view_token)
        toolbar.addWidget(self.token_button)
        
        self.package_button = QPushButton("📦 批量生成安装包")
        self.package_button.clicked.connect(self.batch_generate_package)
        toolbar.addWidget(self.package_button)
        
        self.update_button = QPushButton("🚀 远程更新")
        self.update_button.clicked.connect(self.remote_update)
        toolbar.addWidget(self.update_button)
        
        self.refresh_button = QPushButton("🔄 刷新")
        self.refresh_button.clicked.connect(self.refresh)
        toolbar.addWidget(self.refresh_button)
        
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
        
        # 客户端列表表格
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "客户端名称", "分组", "在线状态", "最后在线", "IP地址", "ID"
        ])
        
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
        self.info_label = QLabel("共 0 个客户端，在线 0 个")
        layout.addWidget(self.info_label)
        
        self.setLayout(layout)
    
    def refresh(self):
        """刷新客户端列表（异步）"""
        # 如果正在加载，跳过
        if self.is_loading:
            return
        
        self.is_loading = True
        
        # 禁用刷新按钮
        self.refresh_button.setEnabled(False)
        self.refresh_button.setText("⏳ 加载中...")
        
        # 创建异步加载器
        loader = AsyncLoader(lambda: self.api_client.get_clients(limit=1000))
        
        def on_finished(clients):
            self.clients = clients
            self.update_table()
            self.is_loading = False
            self.refresh_button.setEnabled(True)
            self.refresh_button.setText("🔄 刷新")
        
        def on_error(error_msg):
            QMessageBox.critical(self, "错误", f"刷新失败: {error_msg}")
            self.is_loading = False
            self.refresh_button.setEnabled(True)
            self.refresh_button.setText("🔄 刷新")
        
        loader.finished.connect(on_finished)
        loader.error.connect(on_error)
        loader.start()
        
        # 保存loader引用，避免被垃圾回收
        self._current_loader = loader
    
    def update_table(self):
        """更新表格"""
        self.table.setRowCount(0)
        online_count = 0
        
        for client in self.clients:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            # 客户端名称
            self.table.setItem(row, 0, QTableWidgetItem(client.get("name", "")))
            
            # 分组
            group_name = client.get("group_name", "无")
            self.table.setItem(row, 1, QTableWidgetItem(group_name))
            
            # 在线状态
            is_online = client.get("is_online", False)
            status_text = "🟢 在线" if is_online else "⚫ 离线"
            status_item = QTableWidgetItem(status_text)
            if is_online:
                status_item.setForeground(QColor(0, 128, 0))
                online_count += 1
            else:
                status_item.setForeground(QColor(128, 128, 128))
            self.table.setItem(row, 2, status_item)
            
            # 最后在线
            last_seen = client.get("last_seen", "")
            if last_seen:
                last_seen = last_seen[:19].replace("T", " ")
            else:
                last_seen = "从未连接"
            self.table.setItem(row, 3, QTableWidgetItem(last_seen))
            
            # IP地址
            ip = client.get("ip_address", "-")
            self.table.setItem(row, 4, QTableWidgetItem(ip))
            
            # ID
            self.table.setItem(row, 5, QTableWidgetItem(client.get("id", "")))
        
        self.info_label.setText(f"共 {len(self.clients)} 个客户端，在线 {online_count} 个")
    
    def create_client(self):
        """创建客户端"""
        dialog = ClientDialog(self.api_client, parent=self)
        if dialog.exec_() == QDialog.Accepted:
            result = dialog.result
            if result:
                # 显示客户端信息
                info_text = f"""客户端创建成功！

客户端名称: {result['name']}
客户端ID: {result['id']}
认证Token: {result['token']}

请将以下内容配置到客户端的 .env 文件：
CLIENT_ID={result['id']}
CLIENT_TOKEN={result['token']}

⚠️ 请妥善保管Token，关闭后将无法再次查看完整Token！
"""
                QMessageBox.information(self, "成功", info_text)
                self.refresh()
    
    def edit_client(self):
        """编辑客户端"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择要编辑的客户端")
            return
        
        row = selected_rows[0].row()
        client_id = self.table.item(row, 5).text()
        
        # 获取客户端详情（包含完整信息）
        try:
            client_data = next(c for c in self.clients if c["id"] == client_id)
            
            dialog = ClientDialog(self.api_client, client_data, self)
            if dialog.exec_() == QDialog.Accepted:
                QMessageBox.information(self, "成功", "客户端更新成功")
                self.refresh()
                
        except Exception as e:
            QMessageBox.critical(self, "错误", f"编辑失败: {str(e)}")
    
    def delete_client(self):
        """删除客户端"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择要删除的客户端")
            return
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除选中的 {len(selected_rows)} 个客户端吗？\n删除后无法恢复！",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        for index in selected_rows:
            row = index.row()
            client_id = self.table.item(row, 5).text()
            
            try:
                self.api_client.delete_client(client_id)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"删除失败: {str(e)}")
                return
        
        QMessageBox.information(self, "成功", "客户端删除成功")
        self.refresh()
    
    def view_token(self):
        """查看Token"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择客户端")
            return
        
        row = selected_rows[0].row()
        client_id = self.table.item(row, 5).text()
        
        try:
            # 获取完整客户端信息（需要管理员权限）
            client = self.api_client.get_client(client_id)
            
            info_text = f"""客户端信息：

客户端名称: {client['name']}
客户端ID: {client['id']}
认证Token: {client['token']}

配置示例：
CLIENT_ID={client['id']}
CLIENT_TOKEN={client['token']}
"""
            QMessageBox.information(self, "客户端信息", info_text)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"获取信息失败: {str(e)}")
    
    def batch_generate_package(self):
        """批量生成客户端安装包"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        # 获取选中的客户端
        selected_clients = []
        for index in selected_rows:
            row = index.row()
            client_id = self.table.item(row, 5).text()
            client_name = self.table.item(row, 0).text()
            
            selected_clients.append({
                "id": client_id,
                "name": client_name
            })
        
        # 打开批量打包对话框
        dialog = BatchPackageDialog(
            self.api_client,
            selected_clients if selected_clients else None,
            self
        )
        dialog.exec_()
    
    def generate_package(self):
        """生成客户端安装包（保留单个打包功能，供其他地方调用）"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "提示", "请先选择要生成安装包的客户端")
            return
        
        row = selected_rows[0].row()
        client_id = self.table.item(row, 5).text()
        client_name = self.table.item(row, 0).text()
        
        try:
            # 获取完整客户端信息
            client = self.api_client.get_client(client_id)
            
            # 选择输出目录
            output_dir = QFileDialog.getExistingDirectory(
                self,
                "选择安装包保存位置",
                os.path.expanduser("~/Desktop")
            )
            
            if not output_dir:
                return
            
            # 获取服务器地址
            server_url = self.api_client.base_url
            
            # 创建打包器
            builder = ClientPackageBuilder()
            
            # 检查依赖
            deps = builder.check_dependencies()
            if not deps['pyinstaller']:
                reply = QMessageBox.question(
                    self,
                    "缺少依赖",
                    "未安装 PyInstaller，是否现在安装？\n\n这可能需要几分钟时间。",
                    QMessageBox.Yes | QMessageBox.No
                )
                
                if reply == QMessageBox.Yes:
                    try:
                        import subprocess
                        import sys
                        subprocess.check_call([
                            sys.executable, '-m', 'pip', 'install', 'pyinstaller'
                        ])
                        QMessageBox.information(self, "成功", "PyInstaller 安装成功！")
                    except Exception as e:
                        QMessageBox.critical(
                            self, 
                            "错误", 
                            f"安装失败: {str(e)}\n\n请手动运行: pip install pyinstaller"
                        )
                        return
                else:
                    return
            
            if not deps['client_gui_exists'] or not deps['client_exists']:
                QMessageBox.critical(
                    self,
                    "错误",
                    "找不到客户端源代码！\n请确保 client-gui 和 client 目录存在。"
                )
                return
            
            # 创建进度对话框
            progress_dialog = QProgressDialog(
                "正在生成安装包，请稍候...",
                "取消",
                0,
                0,
                self
            )
            progress_dialog.setWindowTitle("生成客户端安装包")
            progress_dialog.setWindowModality(Qt.WindowModal)
            progress_dialog.setMinimumDuration(0)
            progress_dialog.setValue(0)
            
            # 创建打包线程
            self.build_thread = PackageBuildThread(
                builder,
                client_name,
                client['id'],
                client['token'],
                server_url,
                output_dir
            )
            
            # 连接信号
            self.build_thread.progress.connect(
                lambda msg: progress_dialog.setLabelText(msg)
            )
            
            def on_finished(output_path):
                progress_dialog.close()
                
                reply = QMessageBox.information(
                    self,
                    "成功",
                    f"客户端安装包生成成功！\n\n保存位置:\n{output_path}\n\n是否打开所在文件夹？",
                    QMessageBox.Yes | QMessageBox.No
                )
                
                if reply == QMessageBox.Yes:
                    import subprocess
                    import platform
                    
                    folder = os.path.dirname(output_path)
                    if platform.system() == 'Windows':
                        subprocess.Popen(f'explorer /select,"{output_path}"')
                    elif platform.system() == 'Darwin':  # macOS
                        subprocess.Popen(['open', '-R', output_path])
                    else:  # Linux
                        subprocess.Popen(['xdg-open', folder])
            
            def on_error(error_msg):
                progress_dialog.close()
                QMessageBox.critical(
                    self,
                    "错误",
                    f"生成安装包失败:\n\n{error_msg}"
                )
            
            self.build_thread.finished.connect(on_finished)
            self.build_thread.error.connect(on_error)
            
            # 启动打包
            self.build_thread.start()
            progress_dialog.exec_()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"操作失败: {str(e)}")
    
    def remote_update(self):
        """远程更新管理"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        # 获取选中的客户端
        selected_clients = []
        for index in selected_rows:
            row = index.row()
            client_id = self.table.item(row, 5).text()
            client_name = self.table.item(row, 0).text()
            is_online = "🟢" in self.table.item(row, 2).text()
            
            # 只添加在线的客户端
            if is_online:
                selected_clients.append({
                    "id": client_id,
                    "name": client_name
                })
        
        # 如果选择了客户端但都不在线
        if selected_rows and not selected_clients:
            QMessageBox.warning(
                self,
                "提示",
                "选中的客户端都不在线！\n\n远程更新只能推送给在线的客户端。"
            )
            return
        
        # 打开更新管理对话框
        dialog = UpdateManagementDialog(
            self.api_client,
            selected_clients if selected_clients else None,
            self
        )
        dialog.exec_()

