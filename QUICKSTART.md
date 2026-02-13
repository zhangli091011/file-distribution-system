# 快速启动指南

本指南将帮助您在 5 分钟内启动并运行分布式文件下发系统。

## 第一步：启动服务端

```powershell
# 1. 进入服务端目录
cd file-distribution-system/server

# 2. 创建虚拟环境
python -m venv venv

# 3. 激活虚拟环境
.\venv\Scripts\activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 创建配置文件（复制示例配置）
copy env.example.txt .env

# 6. 启动服务端
python run.py
```

服务端启动后，您会看到：
```
============================================================
  分布式文件下发系统 - 主控端
============================================================
  服务地址: http://0.0.0.0:8000
  API 文档: http://localhost:8000/docs
============================================================
```

## 第二步：登录并创建客户端

### 1. 获取管理员 Token

打开浏览器访问 http://localhost:8000/docs

使用 `/api/auth/login` 接口登录：
```json
{
  "username": "admin",
  "password": "admin123"
}
```

复制返回的 `access_token`。

### 2. 创建分组（可选）

使用 `/api/groups` 接口创建分组：
```json
{
  "name": "生产服务器",
  "description": "生产环境的服务器"
}
```

### 3. 创建客户端

使用 `/api/clients` 接口创建客户端：
```json
{
  "name": "客户端1",
  "group_id": "上一步创建的分组ID（可不填）"
}
```

响应会返回 `id` 和 `token`，这两个值需要配置到客户端。

## 第三步：启动客户端

打开新的终端窗口：

```powershell
# 1. 进入客户端目录
cd file-distribution-system/client

# 2. 创建虚拟环境
python -m venv venv

# 3. 激活虚拟环境
.\venv\Scripts\activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 创建配置文件
copy env.example.txt .env

# 6. 编辑 .env 文件，填入服务端返回的客户端ID和Token
# CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
# CLIENT_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# 7. 启动客户端
python run.py
```

客户端启动后会自动连接服务端。

## 第四步：测试文件分发

### 1. 上传文件

使用 `/api/files/upload` 接口上传文件，或使用 curl：

```bash
curl -X POST "http://localhost:8000/api/files/upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@test.txt"
```

### 2. 创建分发任务

使用 `/api/tasks` 接口创建任务：
```json
{
  "file_id": "上传返回的文件ID",
  "client_ids": ["客户端ID"]
}
```

### 3. 查看任务状态

客户端会自动开始下载，您可以：
- 在客户端终端查看下载进度
- 使用 `/api/tasks` 接口查询任务状态
- 下载完成的文件在 `client/downloads` 目录

## 常用命令

### 服务端

```powershell
# 启动服务端
python run.py

# 查看 API 文档
# 浏览器打开 http://localhost:8000/docs
```

### 客户端

```powershell
# 启动客户端
python run.py

# 查看下载的文件
dir downloads
```

## 故障排除

### 1. 客户端连接失败

- 检查服务端是否正在运行
- 检查 CLIENT_ID 和 CLIENT_TOKEN 是否正确
- 检查 SERVER_URL 是否可访问

### 2. 文件下载失败

- 检查网络连接
- 查看客户端日志输出
- 尝试重试任务（使用 `/api/tasks/{task_id}/retry`）

### 3. 数据库错误

- 删除 `server/data.db` 文件，重新启动服务端

## 下一步

- 阅读完整的 [README.md](README.md)
- 了解 [API 文档](http://localhost:8000/docs)
- 探索更多功能：分组管理、权限控制、日志查看

