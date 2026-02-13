# 客户端打包故障排查指南

## 常见错误及解决方案

### 错误 1: ModuleNotFoundError: No module named 'qasync'

**错误信息**:
```
Traceback (most recent call last):
  File "client_gui.py", line 24, in <module>
ModuleNotFoundError: No module named 'qasync'
```

**原因**: 打包时缺少 `qasync` 依赖

**解决方案**:

1. **重新安装依赖并打包**:
```bash
# 运行依赖安装脚本
install_package_deps.bat

# 重新打包
build_client_package.bat "客户端名称" "客户端ID" "Token" "服务器地址"
```

2. **手动安装缺失的依赖**:
```bash
pip install qasync
pip install -r client-gui\requirements.txt
```

---

### 错误 2: ModuleNotFoundError: No module named 'pydantic_settings'

**错误信息**:
```
Traceback (most recent call last):
  File "client_gui.py", line 29, in <module>
  File "agent\config.py", line 11, in <module>
    from pydantic_settings import BaseSettings
ModuleNotFoundError: No module named 'pydantic_settings'
```

**原因**: 打包时缺少 `pydantic-settings` 依赖

**解决方案**:

```bash
# 安装 pydantic-settings
pip install pydantic-settings

# 重新打包
build_client_package.bat "客户端名称" "客户端ID" "Token" "服务器地址"
```

---

### 错误 3: PyInstaller 打包失败

**错误信息**:
```
PyInstaller 未安装，请先安装: pip install pyinstaller
```

**解决方案**:

```bash
# 安装 PyInstaller
pip install pyinstaller

# 验证安装
python -m PyInstaller --version
```

---

### 错误 4: 找不到客户端源代码

**错误信息**:
```
找不到 client-gui 目录
找不到 client 目录
```

**原因**: 在错误的目录执行打包命令

**解决方案**:

确保在项目根目录执行命令：
```bash
# 检查当前目录
dir

# 应该看到以下目录：
# - client/
# - client-gui/
# - server/
# - server-gui/

# 如果不在根目录，切换到根目录
cd file-distribution-system
```

---

### 错误 5: 生成的 exe 无法运行

**症状**: 双击 exe 文件没有反应或闪退

**可能原因及解决方案**:

1. **杀毒软件拦截**
   - 添加到白名单
   - 临时关闭实时保护

2. **缺少运行时文件**
   - 确保 `_internal` 文件夹完整
   - 不要单独复制 exe 文件

3. **查看详细错误**
   - 通过命令行运行 exe 查看错误信息：
   ```cmd
   cd 客户端目录
   xxx_client.exe
   ```

---

## 完整的打包流程

### 步骤 1: 准备环境

```bash
# 1. 确保 Python 版本正确
python --version
# 应该是 Python 3.10 或更高

# 2. 安装所有依赖
install_package_deps.bat

# 3. 验证依赖安装
python -c "import qasync; import pydantic_settings; import PyQt5; print('依赖检查通过')"
```

### 步骤 2: 执行打包

```bash
# 使用批处理脚本
build_client_package.bat "测试客户端" "client-id-xxx" "token-xxx" "http://localhost:8000"

# 或使用 Python 脚本
python build_package.py "测试客户端" "client-id-xxx" "token-xxx" --server-url http://localhost:8000
```

### 步骤 3: 验证打包结果

```bash
# 1. 检查输出目录
dir dist_packages

# 2. 解压生成的 zip 文件

# 3. 测试运行
cd 解压目录
xxx_client.exe
```

---

## 依赖清单

打包需要以下 Python 包：

### 核心依赖
- `PyInstaller >= 6.11.1` - 打包工具
- `PyQt5 == 5.15.10` - GUI 框架
- `qasync == 0.27.1` - Qt 异步支持

### 网络依赖
- `websockets == 12.0` - WebSocket 客户端
- `aiohttp == 3.9.1` - HTTP 客户端
- `aiofiles == 23.2.1` - 异步文件操作

### 配置依赖
- `pydantic == 2.10.3` - 数据验证
- `pydantic-settings == 2.6.1` - 配置管理
- `python-dotenv == 1.0.0` - 环境变量

### 安装所有依赖

```bash
# 方式 1: 使用脚本（推荐）
install_package_deps.bat

# 方式 2: 手动安装
pip install pyinstaller
pip install -r client-gui\requirements.txt
```

---

## 高级故障排查

### 启用详细日志

修改打包脚本以查看详细输出：

```python
# 在 package_builder.py 的 _run_pyinstaller 方法中
# 移除 capture_output=True 以查看完整输出
```

### 测试单个模块导入

```python
# 创建测试脚本 test_imports.py
import sys

modules = [
    'PyQt5.QtCore',
    'PyQt5.QtGui',
    'PyQt5.QtWidgets',
    'qasync',
    'websockets',
    'aiohttp',
    'pydantic',
    'pydantic_settings',
]

for module in modules:
    try:
        __import__(module)
        print(f"✓ {module}")
    except ImportError as e:
        print(f"✗ {module}: {e}")
```

运行测试：
```bash
python test_imports.py
```

### 手动打包测试

```bash
# 1. 进入 client-gui 目录
cd client-gui

# 2. 手动运行 PyInstaller
python -m PyInstaller ^
    --onedir ^
    --windowed ^
    --hidden-import=qasync ^
    --hidden-import=pydantic_settings ^
    --add-data="../client/agent;agent" ^
    client_gui.py

# 3. 测试生成的 exe
cd dist\client_gui
client_gui.exe
```

---

## 环境检查清单

打包前请确认：

- [ ] Python 版本 >= 3.10
- [ ] 已安装 PyInstaller
- [ ] 已安装 client-gui/requirements.txt 中的所有依赖
- [ ] 在项目根目录执行命令
- [ ] client/ 和 client-gui/ 目录存在
- [ ] 有足够的磁盘空间（至少 500MB）
- [ ] 杀毒软件已添加白名单或临时关闭

---

## 获取帮助

如果以上方法都无法解决问题：

1. **查看完整错误日志**
   ```bash
   # 运行打包命令并保存日志
   python build_package.py ... > build.log 2>&1
   ```

2. **检查 PyInstaller 日志**
   - 位置: `build_temp/work/`
   - 查看 `warn-xxx.txt` 文件

3. **验证环境**
   ```bash
   python --version
   pip list | findstr "PyInstaller qasync pydantic"
   ```

4. **清理并重试**
   ```bash
   # 删除临时文件
   rmdir /s /q build_temp
   rmdir /s /q dist_packages
   
   # 重新安装依赖
   pip uninstall -y pyinstaller qasync pydantic pydantic-settings
   pip install pyinstaller qasync pydantic pydantic-settings
   
   # 重新打包
   build_client_package.bat ...
   ```

---

## 更新记录

- 2025-01-10: 添加 pydantic_settings 错误解决方案
- 2025-01-10: 添加 qasync 错误解决方案
- 2025-01-10: 完善依赖检查和自动安装功能
