# 下载目录路径修复

## 问题

打包后的客户端下载路径错误：
```
C:\Users\zhangli\Desktop\text_client\~\Desktop\文件分发下载
```

## 根本原因

1. **打包工具生成的 `.env` 文件**使用了 `~/Desktop/文件分发下载`
2. **`~` 在打包后无法正确展开**
3. **路径变成了** `程序目录\~\Desktop\文件分发下载`

## 解决方案

### 方案1: 使用相对路径（推荐）

**优点**:
- 简单可靠
- 跨平台兼容
- 打包后正常工作
- 文件在程序目录下，便于管理

**修改内容**:

1. **默认配置改为相对路径**:
   ```python
   DOWNLOAD_DIR: str = "./downloads"
   ```

2. **自动转换为绝对路径**:
   ```python
   def ensure_directories():
       download_dir = settings.DOWNLOAD_DIR
       
       if not os.path.isabs(download_dir):
           if getattr(sys, 'frozen', False):
               # 打包后：相对于exe所在目录
               base_dir = Path(sys.executable).parent
           else:
               # 开发环境：相对于项目目录
               base_dir = Path(__file__).parent.parent
           
           download_dir = str(base_dir / download_dir)
           settings.DOWNLOAD_DIR = download_dir
       
       os.makedirs(settings.DOWNLOAD_DIR, exist_ok=True)
   ```

3. **打包工具生成的 `.env` 使用相对路径**:
   ```properties
   DOWNLOAD_DIR=./downloads
   ```

### 方案2: 用户自定义绝对路径

如果用户想要自定义下载目录，可以在 `.env` 中配置：

```properties
# Windows 绝对路径
DOWNLOAD_DIR=C:\MyDownloads

# 或使用环境变量
DOWNLOAD_DIR=%USERPROFILE%\Downloads\文件分发

# Linux/Mac 绝对路径
DOWNLOAD_DIR=/home/user/downloads
```

## 路径处理逻辑

```
用户配置的路径
    ↓
是绝对路径？
    ├─ 是 → 直接使用
    └─ 否 → 转换为绝对路径
            ↓
        打包环境？
            ├─ 是 → 基于 exe 所在目录
            └─ 否 → 基于项目根目录
```

## 已修复的文件

### 1. client/agent/config.py

```python
# 修改前
DOWNLOAD_DIR: str = str(Path.home() / "Desktop" / "文件分发下载")

# 修改后
DOWNLOAD_DIR: str = "./downloads"

# 添加路径处理函数
def ensure_directories():
    # 自动将相对路径转换为绝对路径
    ...
```

### 2. server-gui/gui/package_builder.py

```python
# 修改前
DOWNLOAD_DIR=~/Desktop/文件分发下载

# 修改后
DOWNLOAD_DIR=./downloads
```

### 3. client-gui/client_gui.py

```python
# 修改前
self.download_dir_input.setPlaceholderText("~/Desktop/文件分发下载")

# 修改后
self.download_dir_input.setPlaceholderText("./downloads")
```

## 测试验证

### 测试1: 开发环境

```bash
cd client
python run.py
```

下载目录应该是：
```
项目目录/client/downloads/
```

### 测试2: 打包后

```bash
cd client-gui/dist/client_gui
client_gui.exe
```

下载目录应该是：
```
client_gui.exe所在目录/downloads/
```

### 测试3: 自定义路径

编辑 `.env`:
```properties
DOWNLOAD_DIR=C:\MyDownloads
```

下载目录应该是：
```
C:\MyDownloads\
```

## 不同路径配置示例

### 示例1: 相对路径（默认）

```properties
DOWNLOAD_DIR=./downloads
```

结果：
- 开发环境: `项目目录/client/downloads/`
- 打包后: `程序目录/downloads/`

### 示例2: 绝对路径

```properties
DOWNLOAD_DIR=C:\FileDistribution\Downloads
```

结果：
- 任何环境: `C:\FileDistribution\Downloads\`

### 示例3: 用户目录

如果确实想放在用户桌面，可以配置：

```properties
# Windows
DOWNLOAD_DIR=%USERPROFILE%\Desktop\文件分发下载

# Linux/Mac
DOWNLOAD_DIR=$HOME/Desktop/文件分发下载
```

但需要在代码中添加环境变量展开：

```python
import os
download_dir = os.path.expandvars(settings.DOWNLOAD_DIR)
```

## 推荐配置

### 对于开发者

使用相对路径，便于测试：
```properties
DOWNLOAD_DIR=./downloads
```

### 对于最终用户

有两种选择：

**选择1: 使用默认（推荐）**
```properties
DOWNLOAD_DIR=./downloads
```
文件会下载到程序所在目录的 `downloads` 文件夹。

**选择2: 自定义位置**
```properties
DOWNLOAD_DIR=D:\我的下载
```
文件会下载到指定的目录。

## 常见问题

### Q1: 为什么不用桌面作为默认目录？

**A**: 
1. 桌面路径在不同系统、不同语言版本中可能不同
2. 打包后 `~` 无法正确展开
3. 相对路径更可靠、更简单

### Q2: 如何让文件下载到桌面？

**A**: 在 `.env` 中配置：
```properties
# Windows
DOWNLOAD_DIR=%USERPROFILE%\Desktop\文件分发下载

# 或直接写绝对路径
DOWNLOAD_DIR=C:\Users\你的用户名\Desktop\文件分发下载
```

### Q3: 相对路径会有什么问题吗？

**A**: 不会。相对路径会自动转换为绝对路径，确保在任何情况下都能正常工作。

### Q4: 已经打包的程序怎么办？

**A**: 
1. 找到程序目录下的 `.env` 文件
2. 修改 `DOWNLOAD_DIR=./downloads`
3. 重启程序

或者重新打包：
```bash
cd client-gui
pyinstaller client_gui.spec
```

## 迁移指南

如果你已经有使用旧路径的客户端：

### 步骤1: 备份旧文件

```bash
# 备份旧的下载文件
xcopy "C:\Users\用户名\Desktop\文件分发下载" "备份目录" /E /I
```

### 步骤2: 更新配置

编辑 `.env`:
```properties
DOWNLOAD_DIR=./downloads
```

### 步骤3: 移动文件（可选）

如果需要保留旧文件：
```bash
# 移动到新位置
xcopy "C:\Users\用户名\Desktop\文件分发下载" "程序目录\downloads" /E /I
```

### 步骤4: 重启客户端

新下载的文件将保存到新位置。

## 总结

**问题**: `~` 在打包后无法展开

**解决**: 使用相对路径 `./downloads`

**优点**:
- ✅ 简单可靠
- ✅ 跨平台兼容
- ✅ 打包后正常工作
- ✅ 文件集中管理

**用户可以**:
- 使用默认相对路径
- 或自定义绝对路径

这是最佳实践，确保程序在各种环境下都能正常工作。
