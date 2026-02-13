# 更新日志 v1.2.0

## 版本信息
- **版本号**: v1.2.0
- **发布日期**: 2025-12-12
- **类型**: 功能更新 + Bug修复

---

## 🎉 新增功能

### 1. 客户端后台运行支持 ⭐重要

客户端现在支持完整的后台运行模式！

#### 系统托盘功能
- ✅ 客户端可最小化到系统托盘
- ✅ 托盘图标显示连接状态和任务数
- ✅ 右键菜单快速控制启动/停止
- ✅ 双击托盘图标显示/隐藏主窗口

#### 开机自启动
- ✅ 一键设置开机自动启动
- ✅ 自动写入 Windows 注册表
- ✅ 启动时自动后台运行（不显示窗口）
- ✅ 可随时启用/禁用

#### 任务完成通知
- ✅ 所有下载任务完成时自动弹出通知
- ✅ 显示完成的任务数量
- ✅ 通知持续 5 秒后自动消失

#### 窗口行为优化
- ✅ 关闭窗口 = 最小化到托盘（不退出）
- ✅ 程序持续后台运行
- ✅ 支持 `--minimized` 启动参数

**使用场景**:
```bash
# 后台启动
client_gui.exe --minimized

# 设置自启动
右键托盘图标 → 勾选"开机自启动"
```

### 2. 打包依赖修复 ⭐重要

修复了生成的客户端安装包缺少依赖的问题。

#### 问题
打包后的客户端运行时报错：
```
ModuleNotFoundError: No module named 'pydantic_settings'
```

#### 解决方案
- ✅ 在 PyInstaller 配置中添加完整的 `hiddenimports` 列表
- ✅ 包含所有必要的模块（共 20+ 个）
- ✅ 确保所有依赖都被正确打包

#### 新增的隐藏导入
```python
'pydantic',
'pydantic_settings',
'pydantic_core',
'pydantic.deprecated',
'pydantic.json_schema',
'dotenv',
'asyncio',
'aiosignal',
'frozenlist',
'multidict',
'yarl',
'attrs',
'certifi',
'charset_normalizer',
'idna',
'urllib3',
```

**影响**: 所有重新生成的安装包都将包含完整依赖

---

## 🔧 改进优化

### 依赖版本升级

#### client/requirements.txt
```diff
- pydantic==2.5.2
+ pydantic==2.10.3

- pydantic-settings==2.1.0
+ pydantic-settings==2.6.1
```

**原因**: 
- 支持 Python 3.13
- 修复打包兼容性问题
- 统一版本（与 client-gui 一致）

### 应用行为优化

- ✅ 窗口关闭不再退出应用
- ✅ 应用不在所有窗口关闭时退出（`setQuitOnLastWindowClosed(False)`）
- ✅ 托盘图标始终可见
- ✅ 优化首次使用体验（最小化提示）

---

## 📁 新增文件

### 文档 (3个)
```
BACKGROUND_MODE_GUIDE.md        # 后台运行完整指南
PACKAGING_FIX.md                # 打包问题修复说明
CHANGELOG_v1.2.md               # 版本更新日志（本文件）
```

---

## 🔄 修改文件

### 核心代码 (3个)

#### 1. `client-gui/client_gui.py`
**主要改动**:
- 添加系统托盘支持
- 实现开机自启动功能
- 添加任务完成通知
- 支持 `--minimized` 启动参数
- 优化窗口关闭行为

**新增导入**:
```python
import winreg           # 注册表操作
import argparse         # 命令行参数
from PyQt5.QtWidgets import QSystemTrayIcon, QMenu, QAction
```

**新增方法**:
- `init_tray()` - 初始化系统托盘
- `on_tray_activated()` - 托盘图标激活事件
- `show_window()` - 显示主窗口
- `hide_to_tray()` - 隐藏到托盘
- `is_autostart_enabled()` - 检查自启动状态
- `toggle_autostart()` - 切换自启动
- `enable_autostart()` - 启用自启动
- `disable_autostart()` - 禁用自启动
- `quit_application()` - 退出应用
- `show_task_complete_notification()` - 显示任务完成通知

**修改方法**:
- `__init__()` - 添加 `start_minimized` 参数
- `start_client()` - 更新托盘菜单状态
- `stop_client()` - 更新托盘图标和菜单
- `update_status()` - 更新托盘提示和任务通知
- `closeEvent()` - 最小化到托盘而不是退出
- `main()` - 添加命令行参数解析

**新增代码量**: 约 200 行

#### 2. `server-gui/gui/package_builder.py`
**主要改动**:
- 在 `_generate_spec_file()` 中添加完整的 `hiddenimports` 列表

**改动行数**: +16 行

#### 3. `client/requirements.txt`
**主要改动**:
- 升级 `pydantic` 到 `2.10.3`
- 升级 `pydantic-settings` 到 `2.6.1`

### 文档 (4个)

#### 1. `README.md`
- 添加后台运行功能说明
- 更新功能特性列表

#### 2. `GUI_功能说明.txt`
- 添加客户端后台运行详细说明
- 添加使用场景和注意事项
- 更新总结部分

#### 3. `CLIENT_PACKAGE_GUIDE.md`
- （如需要）添加打包问题排查章节

#### 4. `QUICKSTART.md`
- （如需要）添加后台运行快速开始

---

## 🐛 问题修复

### 修复1: 客户端安装包缺少依赖

**问题描述**:
```
ModuleNotFoundError: No module named 'pydantic_settings'
```

**影响范围**: 所有通过安装包生成功能创建的客户端

**根本原因**: 
PyInstaller 无法自动检测动态导入的模块

**解决方案**:
在 `package_builder.py` 的 `hiddenimports` 中添加所有必要模块

**验证方法**:
1. 重新生成安装包
2. 解压并运行 .exe 文件
3. 检查能否正常启动和连接

### 修复2: Python 3.13 兼容性

**问题描述**:
旧版 pydantic 需要 Rust 编译，Python 3.13 没有预编译轮子

**解决方案**:
升级到 pydantic 2.10.3（支持 Python 3.13）

---

## 📊 代码统计

### 新增代码
- Python 代码: 约 200 行
- 文档: 约 800 行
- **总计: 约 1000 行**

### 修改代码
- client-gui/client_gui.py: +200 行
- package_builder.py: +16 行
- requirements.txt: 2 行修改
- **总计: 约 218 行改动**

### 新增文件
- 3 个文档文件

---

## 🔄 升级指南

### 对于开发者

#### 更新代码
```bash
# 拉取最新代码
git pull

# 更新客户端依赖
cd client
pip install -r requirements.txt --upgrade

cd ../client-gui
pip install -r requirements.txt --upgrade
```

#### 测试新功能
```bash
# 测试后台启动
cd client-gui
python client_gui.py --minimized

# 测试托盘功能
# 右键点击托盘图标
# 勾选"开机自启动"
```

### 对于已部署的客户端

#### 方式1: 重新生成安装包（推荐）

```
1. 启动服务端 GUI
2. 客户端管理 → 选择客户端
3. 点击"生成安装包"
4. 分发新的安装包给用户
```

**优势**:
- 包含所有依赖修复
- 包含后台运行功能
- 用户体验最佳

#### 方式2: 手动更新（不推荐）

手动在每台客户端更新代码和依赖，操作复杂不推荐。

---

## 🎯 使用指南

### 后台运行模式

#### 场景1: 办公电脑（推荐）

```
1. 启动客户端 GUI
2. 配置服务器信息
3. 点击"启动客户端"
4. 右键托盘图标 → 勾选"开机自启动"
5. 关闭窗口（自动最小化到托盘）
6. 完成！以后开机自动运行
```

#### 场景2: 服务器部署

```bash
# 使用后台启动参数
client_gui.exe --minimized

# 或设置自启动
# 开机后自动以后台模式运行
```

#### 场景3: 临时使用

```
不勾选"开机自启动"
手动启动和停止
完成后彻底退出
```

### 托盘功能

#### 托盘菜单
- **显示主窗口** - 打开客户端界面
- **隐藏到托盘** - 最小化到后台
- **启动客户端** - 开始接收任务
- **停止客户端** - 停止服务
- **开机自启动** - 切换自启动设置（可勾选）
- **退出程序** - 完全退出

#### 快捷操作
- 双击托盘图标 = 显示/隐藏窗口
- 悬停托盘图标 = 查看状态和任务数
- 关闭窗口 = 最小化到托盘（不退出）

---

## ⚠️ 注意事项

### 重要提醒

1. **关闭窗口 ≠ 退出程序**
   - 关闭窗口只是最小化到托盘
   - 程序继续在后台运行
   - 要完全退出需要：托盘菜单 → 退出程序

2. **旧安装包需要重新生成**
   - v1.1.0 生成的安装包缺少依赖
   - 需要用新版本重新生成
   - 已分发的需要通知用户更新

3. **自启动权限**
   - 需要写注册表权限（HKCU）
   - 普通用户权限即可
   - 不需要管理员权限

4. **Python 版本**
   - 推荐使用 Python 3.10-3.11
   - Python 3.13 已支持（需新版 pydantic）

### 兼容性

- ✅ Windows 7+
- ✅ Python 3.10+
- ✅ Python 3.13 支持
- ⚠️ Linux/macOS 托盘功能需要额外适配

---

## 📚 相关文档

### 新增文档
- [BACKGROUND_MODE_GUIDE.md](BACKGROUND_MODE_GUIDE.md) - 后台运行完整指南
- [PACKAGING_FIX.md](PACKAGING_FIX.md) - 打包问题修复说明
- [CHANGELOG_v1.2.md](CHANGELOG_v1.2.md) - 本文件

### 现有文档
- [README.md](README.md) - 项目总览
- [CLIENT_PACKAGE_GUIDE.md](CLIENT_PACKAGE_GUIDE.md) - 安装包生成指南
- [GUI_README.md](GUI_README.md) - GUI 使用指南
- [QUICKSTART.md](QUICKSTART.md) - 快速入门

---

## 🚀 下一步计划

### v1.3.0 (计划中)
- [ ] Linux 系统托盘支持
- [ ] macOS 系统托盘支持
- [ ] 自定义托盘图标
- [ ] 更丰富的通知类型
- [ ] 配置导入/导出

### v2.0.0 (未来)
- [ ] 自动更新功能
- [ ] 多语言支持
- [ ] 主题切换
- [ ] 高级统计面板

---

## 👥 贡献者

- AI Assistant - 功能开发和文档编写

---

## 🔒 安全说明

### 自启动安全
- 写入位置：`HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`
- 仅影响当前用户
- 可随时禁用
- 不需要管理员权限

### 注册表键值
```
键名: FileDistributionClient
键值: "<程序路径>" --minimized
类型: REG_SZ
```

---

## 📞 问题反馈

如遇到问题：

1. 查看对应文档
   - 后台运行问题 → BACKGROUND_MODE_GUIDE.md
   - 打包问题 → PACKAGING_FIX.md

2. 检查日志文件
   - `logs/client.log`

3. 常见问题
   - Q: 找不到托盘图标
   - A: 点击任务栏 ^ (展开) 图标

   - Q: 开机没有自启动
   - A: 重新勾选一次"开机自启动"

   - Q: 安装包运行出错
   - A: 重新生成安装包（使用新版本）

---

**版本**: v1.2.0  
**发布日期**: 2025-12-12  
**制作**: AI Assistant


