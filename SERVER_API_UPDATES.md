# 服务器端 API 更新说明

## 📋 更新概述

为支持P2P文件分发和远程更新功能，服务器端添加了以下新的API端点。

---

## 🆕 新增 API 端点

### 1. 消息推送 API

#### 发送消息到指定客户端

```http
POST /api/clients/{client_id}/message
```

**权限**: 管理员

**参数**:
- `client_id` (path): 客户端ID
- `message` (body): 消息内容（JSON对象）

**请求示例**:
```json
{
    "type": "update_notification",
    "version": "1.1.0",
    "download_url": "/api/updates/client_update_1.1.0.zip",
    "sha256": "abc123...",
    "size": 52428800,
    "changelog": "修复bug，新增功能",
    "force_update": false
}
```

**响应示例**:
```json
{
    "status": "sent",
    "client_id": "client-001",
    "message_type": "update_notification"
}
```

**错误响应**:
- `404`: 客户端不存在
- `400`: 客户端不在线
- `500`: 消息发送失败

---

#### 广播消息到所有在线客户端

```http
POST /api/clients/broadcast
```

**权限**: 管理员

**参数**:
- `message` (body): 消息内容（JSON对象）

**请求示例**:
```json
{
    "type": "config_update",
    "config": {
        "P2P_ENABLED": true,
        "P2P_PORT": 9000,
        "MAX_RETRIES": 5
    },
    "timestamp": "2025-01-10T12:00:00"
}
```

**响应示例**:
```json
{
    "status": "broadcasted",
    "sent_count": 10,
    "message_type": "config_update"
}
```

---

### 2. P2P 节点管理 API

#### 获取P2P节点列表

```http
GET /api/clients/p2p/peers
```

**权限**: 已认证用户

**响应示例**:
```json
{
    "peers": [
        {
            "client_id": "client-001",
            "name": "服务器01",
            "ip": "192.168.1.100",
            "port": 9000
        },
        {
            "client_id": "client-002",
            "name": "服务器02",
            "ip": "192.168.1.101",
            "port": 9000
        }
    ],
    "total": 2
}
```

---

### 3. 更新管理 API

#### 下载更新包

```http
GET /api/updates/{filename}
```

**权限**: 已认证用户

**参数**:
- `filename` (path): 更新包文件名

**响应**: 文件下载（application/zip）

**错误响应**:
- `400`: 无效的文件名
- `404`: 更新包不存在

---

#### 检查更新

```http
GET /api/updates/check?client_id={client_id}&current_version={version}
```

**权限**: 已认证用户

**参数**:
- `client_id` (query): 客户端ID
- `current_version` (query): 当前版本号

**响应示例（有更新）**:
```json
{
    "has_update": true,
    "version": "1.1.0",
    "download_url": "/api/updates/client_update_1.1.0.zip",
    "sha256": "abc123...",
    "size": 52428800,
    "changelog": "修复bug，新增功能",
    "force_update": false
}
```

**响应示例（无更新）**:
```json
{
    "has_update": false,
    "message": "当前已是最新版本"
}
```

---

#### 获取客户端配置

```http
GET /api/updates/config?client_id={client_id}
```

**权限**: 已认证用户

**参数**:
- `client_id` (query): 客户端ID

**响应示例**:
```json
{
    "P2P_ENABLED": true,
    "P2P_PORT": 9000,
    "P2P_CHUNK_SIZE": 1048576,
    "P2P_PRIORITY": true,
    "MAX_RETRIES": 3,
    "RETRY_DELAY": 5,
    "CONCURRENT_DOWNLOADS": 3,
    "AUTO_UPDATE_ENABLED": true,
    "UPDATE_CHECK_INTERVAL": 3600,
    "CONFIG_SYNC_INTERVAL": 300
}
```

---

## 🔄 WebSocket 消息扩展

### 客户端 -> 服务器

#### P2P信息上报

```json
{
    "type": "p2p_info",
    "port": 9000
}
```

客户端启动P2P服务器后，上报其监听端口。

---

### 服务器 -> 客户端

#### P2P节点列表推送

```json
{
    "type": "peer_list",
    "peers": [
        {
            "client_id": "client-002",
            "name": "服务器02",
            "ip": "192.168.1.101",
            "port": 9000
        }
    ]
}
```

服务器推送其他在线客户端的P2P节点信息。

#### 更新通知

```json
{
    "type": "update_notification",
    "version": "1.1.0",
    "download_url": "/api/updates/client_update_1.1.0.zip",
    "sha256": "abc123...",
    "size": 52428800,
    "changelog": "修复bug，新增功能",
    "force_update": false
}
```

服务器推送更新通知给客户端。

#### 配置更新

```json
{
    "type": "config_update",
    "config": {
        "P2P_ENABLED": true,
        "P2P_PORT": 9000,
        "MAX_RETRIES": 5
    },
    "timestamp": "2025-01-10T12:00:00"
}
```

服务器推送配置更新给客户端。

---

## 📁 修改的文件

### 新增文件 (1个)

1. **server/app/api/updates.py**
   - 更新包下载API
   - 更新检查API
   - 配置获取API

### 修改文件 (4个)

1. **server/app/api/clients.py**
   - 添加 `send_message_to_client()` 端点
   - 添加 `broadcast_message()` 端点
   - 添加 `get_p2p_peers()` 端点

2. **server/app/api/websocket.py**
   - 添加 `handle_p2p_info()` 处理函数
   - 添加 `push_peer_list_to_client()` 推送函数
   - 扩展消息处理逻辑

3. **server/app/services/ws_manager.py**
   - 添加 `client_p2p_ports` 存储
   - 添加 `set_client_p2p_port()` 方法
   - 添加 `get_client_p2p_port()` 方法

4. **server/app/api/__init__.py**
   - 注册 `updates` 路由

---

## 🔧 使用示例

### 示例 1: 推送更新到指定客户端

```python
import requests

# 登录获取token
response = requests.post(
    "http://localhost:8000/api/auth/login",
    json={"username": "admin", "password": "admin123"}
)
token = response.json()["access_token"]

# 推送更新通知
message = {
    "type": "update_notification",
    "version": "1.1.0",
    "download_url": "/api/updates/client_update_1.1.0.zip",
    "sha256": "abc123...",
    "size": 52428800,
    "changelog": "修复bug，新增功能",
    "force_update": False
}

response = requests.post(
    "http://localhost:8000/api/clients/client-001/message",
    json=message,
    headers={"Authorization": f"Bearer {token}"}
)

print(response.json())
```

### 示例 2: 广播配置更新

```python
# 广播配置更新
message = {
    "type": "config_update",
    "config": {
        "P2P_ENABLED": True,
        "P2P_PORT": 9000,
        "MAX_RETRIES": 5
    }
}

response = requests.post(
    "http://localhost:8000/api/clients/broadcast",
    json=message,
    headers={"Authorization": f"Bearer {token}"}
)

print(response.json())
```

### 示例 3: 获取P2P节点列表

```python
response = requests.get(
    "http://localhost:8000/api/clients/p2p/peers",
    headers={"Authorization": f"Bearer {token}"}
)

peers = response.json()["peers"]
for peer in peers:
    print(f"{peer['name']}: {peer['ip']}:{peer['port']}")
```

### 示例 4: 客户端检查更新

```python
response = requests.get(
    "http://localhost:8000/api/updates/check",
    params={
        "client_id": "client-001",
        "current_version": "1.0.0"
    },
    headers={"Authorization": f"Bearer {token}"}
)

update_info = response.json()
if update_info["has_update"]:
    print(f"发现新版本: {update_info['version']}")
    print(f"下载地址: {update_info['download_url']}")
```

---

## 🚀 部署说明

### 1. 更新代码

```bash
cd file-distribution-system/server
git pull  # 或复制新文件
```

### 2. 无需安装新依赖

所有新功能使用现有依赖，无需安装额外的包。

### 3. 重启服务器

```bash
# Windows
start_server.bat

# 或
cd server
python run.py
```

### 4. 验证API

访问 API 文档查看新端点：
```
http://localhost:8000/docs
```

---

## 📊 API 完整列表

### 认证 API
- `POST /api/auth/login` - 用户登录
- `POST /api/auth/register` - 用户注册

### 文件管理 API
- `POST /api/files` - 上传文件
- `GET /api/files` - 获取文件列表
- `GET /api/files/{file_id}` - 获取文件详情
- `DELETE /api/files/{file_id}` - 删除文件
- `GET /api/files/{file_id}/chunk/{chunk_index}` - 下载文件分片

### 任务管理 API
- `POST /api/tasks` - 创建任务
- `POST /api/tasks/by-group` - 按分组创建任务
- `GET /api/tasks` - 获取任务列表
- `GET /api/tasks/{task_id}` - 获取任务详情
- `POST /api/tasks/{task_id}/retry` - 重试任务
- `DELETE /api/tasks/{task_id}` - 取消任务

### 客户端管理 API
- `POST /api/clients` - 创建客户端
- `GET /api/clients` - 获取客户端列表
- `GET /api/clients/online` - 获取在线统计
- `GET /api/clients/{client_id}` - 获取客户端详情
- `PUT /api/clients/{client_id}` - 更新客户端
- `DELETE /api/clients/{client_id}` - 删除客户端
- `POST /api/clients/{client_id}/regenerate-token` - 重新生成令牌
- `POST /api/clients/{client_id}/message` - 发送消息 🆕
- `POST /api/clients/broadcast` - 广播消息 🆕
- `GET /api/clients/p2p/peers` - 获取P2P节点列表 🆕

### 分组管理 API
- `POST /api/groups` - 创建分组
- `GET /api/groups` - 获取分组列表
- `GET /api/groups/{group_id}` - 获取分组详情
- `PUT /api/groups/{group_id}` - 更新分组
- `DELETE /api/groups/{group_id}` - 删除分组

### 更新管理 API 🆕
- `GET /api/updates/{filename}` - 下载更新包
- `GET /api/updates/check` - 检查更新
- `GET /api/updates/config` - 获取客户端配置

### WebSocket API
- `WS /ws/{client_id}` - WebSocket连接

---

## 🔒 安全注意事项

1. **认证**: 所有API都需要认证（除了登录和注册）
2. **权限**: 消息推送和广播仅管理员可用
3. **文件名验证**: 更新包下载时验证文件名，防止路径遍历攻击
4. **在线检查**: 发送消息前检查客户端是否在线

---

## 📞 技术支持

如有问题，请：

1. 查看 API 文档: `http://localhost:8000/docs`
2. 查看服务器日志
3. 参考 [REMOTE_UPDATE_GUIDE.md](REMOTE_UPDATE_GUIDE.md)
4. 参考 [P2P_FEATURE_GUIDE.md](P2P_FEATURE_GUIDE.md)

---

**服务器端API更新完成！** 🎉
