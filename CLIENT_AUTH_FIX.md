# 客户端认证修复说明

## 问题描述

客户端在访问更新API时返回 401 Unauthorized 错误：
```
WARNING - JWT 解码失败: Not enough segments
INFO: "GET /api/updates/check?client_id=xxx&current_version=1.0.0 HTTP/1.1" 401 Unauthorized
```

## 问题原因

更新API原本使用用户JWT认证（`get_current_user`），但客户端只有客户端token，不是JWT格式。

- **客户端发送**: `Authorization: Bearer <CLIENT_TOKEN>`
- **服务端期望**: `Authorization: Bearer <JWT_TOKEN>`

## 解决方案

### 1. 添加客户端认证依赖

文件: `server/app/middlewares/auth.py`

新增 `get_current_client` 函数，支持使用客户端token进行认证：

```python
async def get_current_client(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Client:
    """
    获取当前客户端
    
    使用客户端token进行认证
    用于客户端API（如更新检查）
    """
    token = credentials.credentials
    
    # 查询客户端（通过token）
    result = await db.execute(
        select(Client).where(Client.token == token)
    )
    client = result.scalar_one_or_none()
    
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的客户端认证凭据"
        )
    
    return client
```

### 2. 修改更新API认证方式

文件: `server/app/api/updates.py`

**修改前:**
```python
async def check_update(
    client_id: str = Query(...),
    current_version: str = Query(...),
    current_user: User = Depends(get_current_user)  # 用户JWT认证
):
```

**修改后:**
```python
async def check_update(
    client_id: str = Query(...),
    current_version: str = Query(...),
    current_client: Client = Depends(get_current_client)  # 客户端token认证
):
    # 验证客户端ID
    if str(current_client.id) != client_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="客户端ID不匹配"
        )
```

### 3. 所有更新API端点都已修改

- `/api/updates/check` - 使用客户端认证
- `/api/updates/config` - 使用客户端认证
- `/api/updates/{filename}` - 使用客户端认证

## 认证流程

### 客户端请求

```python
headers = {
    'Authorization': f'Bearer {CLIENT_TOKEN}'
}
response = requests.get(
    f"{server_url}/api/updates/check",
    params={'client_id': CLIENT_ID, 'current_version': '1.0.0'},
    headers=headers
)
```

### 服务端验证

1. 从 Authorization 头提取 token
2. 在数据库中查找匹配的客户端
3. 验证客户端ID是否匹配
4. 返回更新信息

## 安全性

### 优点

- 客户端使用自己的token，无需用户登录
- 每个客户端有独立的token
- token存储在数据库中，可以随时撤销

### 注意事项

1. **Token保护**: 客户端token应该妥善保管
2. **ID验证**: 服务端会验证token对应的客户端ID
3. **HTTPS**: 生产环境应使用HTTPS传输

## 测试方法

### 1. 重启服务端

```bash
# 停止服务端
Ctrl+C

# 重新启动
python server/run.py
# 或
start_server_gui.bat
```

### 2. 重启客户端

```bash
# 停止客户端
Ctrl+C

# 重新启动
python client/run.py
# 或
start_client_gui.bat
```

### 3. 观察日志

应该看到：
```
当前已是最新版本
```

而不是：
```
JWT 解码失败: Not enough segments
401 Unauthorized
```

## 相关文件

- `server/app/middlewares/auth.py` - 认证中间件
- `server/app/api/updates.py` - 更新API
- `client/agent/updater.py` - 客户端更新器

## 后续改进

1. 添加token过期机制
2. 支持token刷新
3. 添加请求频率限制
4. 记录API访问日志

---

**修复日期**: 2024-01-10  
**版本**: v1.3.2
