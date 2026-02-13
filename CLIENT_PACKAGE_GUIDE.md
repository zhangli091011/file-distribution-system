# 客户端安装包生成指南

## 功能介绍

文件分发系统现在支持**一键生成预配置的客户端安装包**！

管理员可以在服务端 GUI 中为每个客户端生成专属的安装包，该安装包：
- ✅ 已预配置客户端 ID 和 Token
- ✅ 开箱即用，无需手动配置
- ✅ 绿色便携，解压即可运行
- ✅ 适合批量部署

---

## 使用方法

### 方式一：通过服务端 GUI 生成（推荐）

#### 步骤 1：启动服务端 GUI

```bash
# Windows
start_server_gui.bat

# 或手动启动
cd server-gui
python main.py
```

#### 步骤 2：登录管理平台

- 服务器地址: `http://localhost:8000`
- 用户名: `admin`
- 密码: `admin123`

#### 步骤 3：创建客户端

1. 切换到 **"💻 客户端管理"** 标签
2. 点击 **"➕ 创建客户端"**
3. 输入客户端名称（如：`生产服务器01`）
4. 选择所属分组（可选）
5. 点击保存

系统会自动生成：
- 客户端 ID
- 认证 Token

#### 步骤 4：生成安装包

1. 在客户端列表中选择刚创建的客户端
2. 点击 **"📦 生成安装包"** 按钮
3. 选择保存位置（建议保存到桌面或共享文件夹）
4. 等待打包完成（首次可能需要 2-5 分钟）

打包过程包括：
```
✓ 正在准备构建环境...
✓ 正在复制客户端文件...
✓ 正在生成配置文件...
✓ 正在创建 PyInstaller 配置...
✓ 正在打包客户端...
✓ 正在创建最终安装包...
✓ 构建完成！
```

#### 步骤 5：分发安装包

生成的安装包是一个 `.zip` 文件，包含：
```
生产服务器01_client_abcd1234.zip
├── 生产服务器01_client.exe        # 主程序
├── _internal/                       # 运行时依赖
│   ├── agent/                       # 客户端核心
│   ├── .env                         # 预配置文件
│   └── ...
└── README.txt                       # 使用说明
```

---

### 方式二：通过命令行生成

如果需要批量生成或自动化，可以使用命令行工具。

#### 语法

```bash
python build_package.py <客户端名称> <客户端ID> <客户端Token> [选项]
```

#### 示例

```bash
# 基本用法
python build_package.py "服务器01" "uuid-xxx" "token-xxx"

# 指定服务器地址
python build_package.py "服务器01" "uuid-xxx" "token-xxx" --server-url http://192.168.1.100:8000

# 指定输出目录
python build_package.py "服务器01" "uuid-xxx" "token-xxx" --output-dir D:\packages
```

#### Windows 批处理

```batch
build_client_package.bat "服务器01" "uuid-xxx" "token-xxx" "http://192.168.1.100:8000"
```

---

## 部署客户端

### 给最终用户的说明

将生成的 `.zip` 文件发送给用户后，用户只需：

1. **解压安装包**
   - 右键 → 解压到当前文件夹
   - 或使用 7-Zip、WinRAR 等工具

2. **运行客户端**
   - 双击 `xxx_client.exe`
   - 首次启动可能需要几秒钟

3. **验证连接**
   - 客户端会自动连接服务器
   - 连接成功后显示 "🟢 已连接"

4. **开始接收文件**
   - 下载的文件保存在 `downloads` 文件夹
   - 可在 GUI 中查看下载进度

### 部署位置建议

```
推荐部署目录：
- C:\Program Files\FileDistribution\
- D:\Applications\FileDistribution\
- 用户桌面\文件分发客户端\
```

### 开机自启动（可选）

**方法 1：任务计划程序**
```
1. Win + R → taskschd.msc
2. 创建基本任务
3. 触发器：用户登录时
4. 操作：启动程序 → 选择 xxx_client.exe
```

**方法 2：启动文件夹**
```
1. Win + R → shell:startup
2. 创建 xxx_client.exe 的快捷方式
3. 复制到启动文件夹
```

---

## 系统要求

### 开发/打包机器

- **操作系统**: Windows 7+ / Linux / macOS
- **Python**: 3.10 或更高版本
- **依赖**:
  - PyInstaller 6.11.1+
  - PyQt5 5.15.10
  - qasync 0.27.1
  - 其他依赖见 `requirements.txt`

**⚠️ 重要：首次打包前必须安装依赖**

```bash
# Windows - 运行依赖安装脚本
install_package_deps.bat

# 或手动安装
pip install pyinstaller
pip install -r client-gui\requirements.txt
```

### 最终用户机器

- **操作系统**: Windows 7 或更高版本
- **磁盘空间**: 至少 100MB 可用空间
- **网络**: 能够访问服务器地址
- **权限**: 普通用户权限即可（无需管理员）

---

## 常见问题

### Q1: 打包失败："PyInstaller 未安装"

**解决方法**：
```bash
# 方式 1：通过 GUI 自动安装
点击 GUI 提示的"是否现在安装"按钮

# 方式 2：手动安装
pip install pyinstaller
```

### Q2: 打包失败："找不到客户端源代码"

**原因**：`client` 或 `client-gui` 目录不存在

**解决方法**：
- 确保在项目根目录执行
- 检查目录结构是否完整
- 重新下载项目源代码

### Q3: 生成的 exe 无法运行

**可能原因**：
1. 杀毒软件拦截 → 添加白名单
2. 缺少运行时 → 确保 `_internal` 文件夹完整
3. 防火墙阻止 → 允许网络访问

### Q4: 客户端连接失败

**检查清单**：
- ✅ 服务器地址是否正确
- ✅ 服务器是否在运行
- ✅ 网络是否可达（ping 测试）
- ✅ 防火墙是否开放端口
- ✅ Client ID 和 Token 是否正确

### Q5: 如何修改服务器地址？

生成后不能直接修改，需要重新生成安装包。

如需灵活配置，使用原始客户端 GUI 手动配置。

### Q6: 打包速度很慢

首次打包需要：
- 分析所有依赖
- 编译 Python 代码
- 压缩打包文件

**优化建议**：
- 使用 SSD 硬盘
- 添加杀毒软件白名单
- 关闭实时保护（打包时）

### Q7: 安装包体积太大

正常大小：**50-100MB**

这是因为包含了：
- Python 运行时
- Qt 库
- 所有依赖包

**不建议压缩**，可能导致运行问题。

---

## 安全注意事项

### Token 安全

⚠️ **重要**：生成的安装包包含客户端 Token

- ✅ Token 嵌入在安装包中，用户无需知道
- ⚠️ 不要将安装包上传到公共位置
- ⚠️ 一个客户端 = 一个安装包（不要共享）
- ✅ 如果泄露，在服务端删除该客户端并重新生成

### 传输安全

建议通过安全渠道分发：
- 企业内网共享文件夹
- 加密的邮件附件
- VPN 内部网络
- USB 拷贝（物理隔离环境）

### 吊销客户端

如需禁用某个客户端：
```
1. 登录服务端 GUI
2. 客户端管理 → 选择客户端
3. 点击"删除客户端"
4. 该安装包立即失效
```

---

## 高级配置

### 自定义服务器地址

```python
# 在 build_package.py 中修改默认值
server_url = "http://your-server.com:8000"
```

### 自定义打包选项

编辑 `server-gui/gui/package_builder.py`:

```python
def _generate_spec_file(self, ...):
    # 添加自定义图标
    icon='path/to/icon.ico'
    
    # 单文件模式（不推荐，启动慢）
    onefile=True
```

### 批量生成脚本

```python
import requests
from gui.package_builder import ClientPackageBuilder

# 获取所有客户端
clients = api.get_clients()

# 批量生成
builder = ClientPackageBuilder()
for client in clients:
    builder.build_package(
        client['name'],
        client['id'],
        client['token'],
        'http://192.168.1.100:8000',
        f'D:/packages/{client["name"]}'
    )
```

---

## 故障排查

### 启用详细日志

修改 `client_gui.py`:

```python
# 添加控制台输出
console=True  # 在 PyInstaller spec 中
```

重新打包后，运行时会显示控制台窗口，方便调试。

### 测试连接

```bash
# 测试服务器连通性
curl http://your-server:8000/api/health

# 测试 WebSocket
wscat -c ws://your-server:8000/api/ws
```

### 查看日志

客户端运行后会生成：
```
logs/
└── client.log    # 详细运行日志
```

---

## 更新日志

### v1.0.0 (2025-12-12)
- ✅ 初始版本
- ✅ 支持 Windows 平台
- ✅ GUI 一键生成
- ✅ 命令行工具
- ✅ 预配置支持

### 未来计划
- 🔜 Linux 支持
- 🔜 macOS 支持
- 🔜 自定义品牌/图标
- 🔜 MSI 安装程序
- 🔜 自动更新功能

---

## 技术支持

如有问题，请：

1. 查看 [README.md](README.md)
2. 查看 [GUI_功能说明.txt](GUI_功能说明.txt)
3. 查看服务端日志
4. 查看客户端日志

---

## 许可证

与主项目相同


