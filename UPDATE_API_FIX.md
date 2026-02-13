# 更新API路由修复说明

## 问题描述

客户端在检查更新时返回 404 错误：
```
INFO: "GET /api/client/update/check?client_id=xxx&current_version=1.0.0 HTTP/1.1" 404 Not Found
```

## 问题原因

客户端和服务端的API路由不匹配：

- **客户端请求**: `/api/client/update/check`
- **服务端路由**: `/api/updates/check`

## 修复内容

### 1. 修复客户端更新器 URL

文件: `client/agent/updater.py`

**修改前:**
```python
url = f"{self.server_url}/api/client/update/check"
url = f"{self.server_url}/api/client/config"
```

**修改后:**
```python
url = f"{self.server_url}/api/updates/check"
url = f"{self.server_url}/api/updates/config"
```

### 2. 服务端路由配置

文件: `server/app/api/__init__.py`

路由已正确注册：
```python
api_router.include_router(updates.router, prefix="/updates", tags=["更新管理"])
```

### 3. 可用的更新API端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/updates/check` | GET | 检查是否有可用更新 |
| `/api/updates/config` | GET | 获取客户端配置 |
| `/api/updates/{filename}` | GET | 下载更新包 |

## 测试方法

### 1. 测试API路由

```bash
python test_update_api.py
```

### 2. 手动测试

启动服务端后，访问：
```
http://localhost:8000/docs
```

在 Swagger UI 中查看 "更新管理" 分组下的API。

### 3. 客户端测试

1. 启动服务端
2. 启动客户端
3. 观察日志，应该看到：
   ```
   当前已是最新版本
   ```
   而不是 404 错误

## 相关文件

- `client/agent/updater.py` - 客户端更新器
- `server/app/api/updates.py` - 服务端更新API
- `server/app/api/__init__.py` - API路由注册

## 注意事项

1. **认证要求**: 所有更新API都需要JWT认证
2. **客户端ID**: 必须提供有效的客户端ID
3. **版本号**: 使用字符串比较，建议使用语义化版本号

## 后续改进建议

1. 使用 `packaging.version` 库进行版本号比较
2. 添加更新包的签名验证
3. 支持增量更新
4. 添加更新回滚功能

---

**修复日期**: 2024-01-10  
**版本**: v1.3.1
