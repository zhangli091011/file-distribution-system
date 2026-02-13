# P2P 文件分发功能指南

## 🎯 功能概述

新增的 P2P（点对点）文件分发功能允许客户端之间直接传输文件，大幅减少服务器带宽压力，特别适合内网环境。

### 核心特性

- ✅ **智能下载策略** - 优先从内网P2P节点下载，失败自动回退到服务器
- ✅ **自动文件共享** - 下载完成的文件自动共享给其他客户端
- ✅ **断点续传支持** - P2P下载也支持分片和断点续传
- ✅ **健康检查** - 自动检测节点可用性
- ✅ **远程更新** - 支持客户端自动更新和配置同步
- ✅ **零配置** - 自动发现内网节点，无需手动配置

---

## 📋 工作原理

### 1. 文件下载流程

```
┌─────────────┐
│  服务器推送  │
│  下载任务   │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│ 客户端收到任务  │
└──────┬──────────┘
       │
       ▼
┌──────────────────┐      YES     ┌──────────────┐
│ P2P功能已启用？  ├─────────────>│ 查找P2P节点  │
└──────┬───────────┘              └──────┬───────┘
       │ NO                               │
       │                                  ▼
       │                        ┌─────────────────┐
       │                        │ 找到拥有文件的  │
       │                        │   节点？        │
       │                        └────┬────────┬───┘
       │                             │ YES    │ NO
       │                             ▼        │
       │                   ┌──────────────┐   │
       │                   │ 从P2P节点    │   │
       │                   │ 下载文件     │   │
       │                   └──────┬───────┘   │
       │                          │           │
       │                          ▼           │
       │                   ┌──────────────┐   │
       │                   │ 下载成功？   │   │
       │                   └────┬────┬────┘   │
       │                        │YES │NO      │
       │                        │    └────────┘
       │                        │             │
       ▼                        ▼             ▼
┌──────────────────┐    ┌──────────────────────┐
│  从服务器下载    │<───│  从服务器下载        │
└──────┬───────────┘    └──────┬───────────────┘
       │                       │
       ▼                       ▼
┌──────────────────┐    ┌──────────────────┐
│  下载完成        │    │  添加到P2P共享   │
└──────┬───────────┘    └──────────────────┘
       │
       ▼
┌──────────────────┐
│  添加到P2P共享   │
└──────────────────┘
```

### 2. P2P 节点发现

- 服务器维护所有在线客户端的P2P端口信息
- 客户端连接时，服务器推送其他节点列表
- 客户端定期检查节点健康状态

### 3. 文件共享机制

- 客户端下载完成的文件自动添加到P2P共享
- 启动时扫描下载目录，共享所有已有文件
- 其他客户端可以通过文件哈希值查找和下载

---

## 🚀 快速开始

### 1. 启用 P2P 功能

编辑客户端配置文件 `.env`：

```bash
# P2P 配置
P2P_ENABLED=True          # 启用P2P功能
P2P_PORT=9000             # P2P服务器端口
P2P_CHUNK_SIZE=1048576    # 分片大小（1MB）
P2P_PRIORITY=True         # 优先使用P2P下载
```

### 2. 启动客户端

```bash
# Windows
start_client_gui.bat

# 或命令行模式
cd client
python -m agent.main
```

### 3. 验证 P2P 功能

客户端启动后，查看日志：

```
[INFO] P2P功能已启用
[INFO] P2P 服务器已启动，监听端口: 9000
[INFO] 扫描下载目录，添加 5 个文件到P2P共享
[INFO] 收到P2P节点列表，共 3 个节点
```

---

## 📊 使用场景

### 场景 1: 内网批量部署

**问题**: 100台内网机器需要下载同一个大文件（1GB）

**传统方式**:
- 服务器带宽: 100GB
- 下载时间: 取决于服务器带宽

**P2P方式**:
- 第1台: 从服务器下载（1GB）
- 第2-10台: 从第1台下载（内网千兆速度）
- 第11-100台: 从前10台并发下载
- 服务器带宽: 仅1GB
- 下载时间: 大幅缩短

### 场景 2: 跨地域分发

**问题**: 多个分公司需要同步文件

**方案**:
- 每个分公司部署1台"种子"客户端
- 种子客户端从服务器下载
- 同分公司其他客户端从种子下载
- 减少跨地域带宽消耗

### 场景 3: 离线环境

**问题**: 部分机器无法访问外网服务器

**方案**:
- 1台机器连接服务器下载
- 其他机器通过P2P从该机器获取
- 实现离线环境文件分发

---

## ⚙️ 配置详解

### P2P 配置项

```bash
# 是否启用P2P功能
P2P_ENABLED=True

# P2P服务器监听端口
# 注意：确保防火墙允许此端口
P2P_PORT=9000

# P2P分片大小（字节）
# 建议: 1MB (1048576) 适合大多数场景
P2P_CHUNK_SIZE=1048576

# P2P优先级
# True: 优先从P2P下载，失败回退到服务器
# False: 仅在服务器不可用时使用P2P
P2P_PRIORITY=True
```

### 更新配置项

```bash
# 是否启用自动更新
AUTO_UPDATE_ENABLED=True

# 更新检查间隔（秒）
# 3600 = 1小时
UPDATE_CHECK_INTERVAL=3600

# 配置同步间隔（秒）
# 300 = 5分钟
CONFIG_SYNC_INTERVAL=300
```

---

## 🔧 高级功能

### 1. 远程更新客户端

服务器可以推送客户端更新：

```python
# 服务端代码示例
update_notification = {
    "type": "update_notification",
    "version": "1.1.0",
    "download_url": "/api/updates/client-1.1.0.zip",
    "sha256": "abc123...",
    "changelog": "修复bug，新增功能"
}

# 推送给所有客户端
await broadcast_message(update_notification)
```

客户端收到通知后自动下载并应用更新。

### 2. 远程配置同步

服务器可以动态更新客户端配置：

```python
# 服务端代码示例
config_update = {
    "type": "config_update",
    "config": {
        "MAX_RETRIES": 5,
        "RETRY_DELAY": 10,
        "P2P_ENABLED": True
    }
}

# 推送给特定客户端
await send_to_client(client_id, config_update)
```

客户端收到后立即应用新配置，无需重启。

### 3. 手动触发更新

```python
# 客户端代码
from agent.updater import ClientUpdater

updater = ClientUpdater()

# 检查更新
update_info = await updater.check_update()

if update_info:
    print(f"发现新版本: {update_info['version']}")
    
    # 下载更新
    update_file = await updater.download_update(update_info)
    
    # 应用更新
    await updater.apply_update(update_file)
```

### 4. P2P 节点管理

```python
# 客户端代码
from agent.p2p_client import P2PClient

p2p_client = P2PClient()

# 手动添加节点
p2p_client.add_peer("client-001", "192.168.1.100", 9000)

# 检查节点健康
for peer in p2p_client.peers.values():
    is_healthy = await p2p_client.check_peer_health(peer)
    print(f"{peer.client_id}: {'在线' if is_healthy else '离线'}")

# 查看节点文件列表
files = await p2p_client.get_peer_files(peer)
for file_info in files:
    print(f"  - {file_info['name']} ({file_info['size']} bytes)")
```

---

## 🔒 安全考虑

### 1. 网络隔离

- P2P功能仅在内网使用
- 不要将P2P端口暴露到公网
- 使用防火墙限制访问

### 2. 文件校验

- 所有P2P下载都会校验SHA256
- 校验失败自动回退到服务器下载
- 确保文件完整性和安全性

### 3. 访问控制

建议在P2P服务器中添加认证：

```python
# 在 p2p_server.py 中添加
async def authenticate(request):
    token = request.headers.get('Authorization')
    if not verify_token(token):
        raise web.HTTPUnauthorized()
```

---

## 📈 性能优化

### 1. 调整分片大小

```bash
# 小文件（< 10MB）
P2P_CHUNK_SIZE=262144  # 256KB

# 中等文件（10MB - 100MB）
P2P_CHUNK_SIZE=1048576  # 1MB

# 大文件（> 100MB）
P2P_CHUNK_SIZE=4194304  # 4MB
```

### 2. 并发控制

```bash
# 同时下载的文件数
CONCURRENT_DOWNLOADS=3

# 增加并发可提高速度，但会占用更多资源
CONCURRENT_DOWNLOADS=5
```

### 3. 节点选择策略

优先选择：
- 内网节点（低延迟）
- 负载较低的节点
- 地理位置近的节点

---

## 🐛 故障排查

### 问题 1: P2P 服务器启动失败

**错误**: `P2P 服务器启动失败: [Errno 10048] 地址已被使用`

**解决**:
```bash
# 检查端口占用
netstat -ano | findstr :9000

# 修改端口
P2P_PORT=9001
```

### 问题 2: 无法发现 P2P 节点

**检查清单**:
- [ ] 客户端是否连接到服务器
- [ ] P2P_ENABLED 是否为 True
- [ ] 防火墙是否允许 P2P 端口
- [ ] 其他客户端是否在线

**查看日志**:
```
[INFO] 收到P2P节点列表，共 0 个节点  # 没有其他节点
[INFO] 收到P2P节点列表，共 3 个节点  # 正常
```

### 问题 3: P2P 下载失败

**原因**:
- 节点离线
- 网络不通
- 文件已被删除

**自动处理**:
- 系统会自动回退到服务器下载
- 无需人工干预

### 问题 4: 更新失败

**检查**:
```bash
# 查看更新日志
tail -f logs/client.log | grep "更新"

# 手动检查更新
python -c "
from agent.updater import ClientUpdater
import asyncio
updater = ClientUpdater()
asyncio.run(updater.check_update())
"
```

---

## 📊 监控和统计

### P2P 服务器统计

```python
# 获取P2P服务器状态
stats = p2p_server.get_stats()
print(f"监听端口: {stats['port']}")
print(f"共享文件数: {stats['available_files']}")
print(f"活跃传输: {stats['active_transfers']}")
```

### P2P 客户端统计

```python
# 获取P2P客户端状态
stats = p2p_client.get_stats()
print(f"总节点数: {stats['total_peers']}")
print(f"可用节点: {stats['available_peers']}")

for peer in stats['peers']:
    print(f"  {peer['client_id']}: {peer['ip']}:{peer['port']}")
```

---

## 🎓 最佳实践

### 1. 内网部署

- 在每个子网部署至少1个"种子"客户端
- 种子客户端优先从服务器下载
- 其他客户端从种子获取

### 2. 带宽管理

- 限制P2P服务器的并发连接数
- 使用QoS控制P2P流量优先级
- 避免影响业务网络

### 3. 文件管理

- 定期清理旧文件
- 保留常用文件在P2P共享中
- 监控磁盘空间使用

### 4. 监控告警

- 监控P2P节点可用性
- 监控下载成功率
- 监控带宽使用情况

---

## 🔄 版本更新

### v1.0.0 (当前版本)
- ✅ P2P文件分发
- ✅ 智能下载策略
- ✅ 自动文件共享
- ✅ 远程更新支持
- ✅ 配置同步

### 未来计划
- 🔜 P2P节点负载均衡
- 🔜 多源并发下载
- 🔜 DHT分布式节点发现
- 🔜 加密传输
- 🔜 带宽限制

---

## 📞 技术支持

如有问题，请：

1. 查看日志文件 `logs/client.log`
2. 检查配置文件 `.env`
3. 参考本文档故障排查部分
4. 查看 [README.md](README.md) 主文档

---

## 📄 相关文档

- [README.md](README.md) - 项目主文档
- [CLIENT_PACKAGE_GUIDE.md](CLIENT_PACKAGE_GUIDE.md) - 客户端打包指南
- [PACKAGE_TROUBLESHOOTING.md](PACKAGE_TROUBLESHOOTING.md) - 打包故障排查
- [GUI_README.md](GUI_README.md) - GUI使用指南
