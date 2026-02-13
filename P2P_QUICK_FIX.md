# P2P配置快速修复

## 问题

你的客户端 `.env` 文件中没有 P2P 配置，这是因为客户端是用旧版本打包工具生成的。

## 快速解决（3步）

### 步骤1: 复制脚本

将 `add_p2p_to_env.bat` 复制到客户端目录：

```
C:\Users\zhangli\Desktop\text_client\
├── xxx_client.exe
├── .env
├── add_p2p_to_env.bat      ← 复制到这里
└── ...
```

### 步骤2: 运行脚本

在客户端目录中，双击运行：

```
add_p2p_to_env.bat .env
```

或者在命令行中：

```bash
cd C:\Users\zhangli\Desktop\text_client
add_p2p_to_env.bat .env
```

### 步骤3: 重启客户端

关闭客户端程序，重新启动。

## 验证

查看客户端日志，应该看到：

```
P2P功能已启用，监听端口: 9000
```

## 手动方法（如果脚本不工作）

用记事本打开 `.env` 文件，在末尾添加：

```properties

# P2P配置（内网文件互传，减轻服务器压力）
P2P_ENABLED=True
P2P_PORT=9000
P2P_CHUNK_SIZE=1048576
P2P_PRIORITY=True

# 更新配置
AUTO_UPDATE_ENABLED=True
UPDATE_CHECK_INTERVAL=3600
CONFIG_SYNC_INTERVAL=300

# 连接配置
HEARTBEAT_INTERVAL=30
RECONNECT_DELAY=5
```

保存后重启客户端。

## 完整的 .env 示例

```properties
# 文件分发系统客户端配置
# 此文件由服务端自动生成，请勿手动修改

# 服务器配置
SERVER_URL=https://yhdata.zhangli.space
WS_URL=wss://yhdata.zhangli.space

# 客户端认证
CLIENT_ID=2504ea94-23c1-4740-b9e3-53abdf64d9af
CLIENT_TOKEN=108e6a469ff0b9a94675f092c90a6fc5d2277bbb67782a56560f8c4b8023b6bc

# 下载配置（默认：桌面/文件分发下载）
DOWNLOAD_DIR=./downloads
CHUNK_SIZE=1048576
MAX_CONCURRENT_DOWNLOADS=3

# 重试配置
MAX_RETRIES=3
RETRY_DELAY=5

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=./logs/client.log

# P2P配置（内网文件互传，减轻服务器压力）
P2P_ENABLED=True
P2P_PORT=9000
P2P_CHUNK_SIZE=1048576
P2P_PRIORITY=True

# 更新配置
AUTO_UPDATE_ENABLED=True
UPDATE_CHECK_INTERVAL=3600
CONFIG_SYNC_INTERVAL=300

# 连接配置
HEARTBEAT_INTERVAL=30
RECONNECT_DELAY=5
```

## P2P工作原理

```
第一台设备：从服务器下载（100MB）
第二台设备：从第一台设备下载（内网，速度快）
第三台设备：从第一、二台设备下载（负载分散）
...

结果：
- 服务器只传输一次（100MB）
- 其他都在内网传输（快速、不占服务器带宽）
- 减少90%服务器压力
```

## 下次生成新客户端

新版本的打包工具已经更新，会自动包含 P2P 配置。

在服务端 GUI 中重新生成客户端安装包，新包会自动包含所有配置。

## 需要帮助？

查看详细文档：
- `P2P_USAGE_GUIDE.md` - P2P完整使用指南
- `ADD_P2P_TO_EXISTING_CLIENTS.md` - 详细的添加步骤和故障排查
