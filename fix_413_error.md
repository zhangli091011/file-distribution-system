# 快速修复 413 错误

## 问题

上传更新包时出现：`413 Request Entity Too Large`

这是 **nginx 的正常保护机制**，默认限制上传文件为 1MB。

## 最快解决方案（5分钟）

### 步骤1: 找到 nginx 配置文件

```bash
# 查看nginx配置文件位置
nginx -t

# 通常在以下位置之一：
# /etc/nginx/nginx.conf
# /etc/nginx/sites-available/default
# /etc/nginx/conf.d/default.conf
```

### 步骤2: 编辑配置文件

```bash
# 使用你喜欢的编辑器
sudo nano /etc/nginx/nginx.conf
# 或
sudo vim /etc/nginx/nginx.conf
```

### 步骤3: 添加一行配置

在 `http {` 块中添加：

```nginx
http {
    # ... 其他配置 ...
    
    # 添加这一行（允许上传500MB）
    client_max_body_size 500M;
    
    # ... 其他配置 ...
}
```

**或者**在 `server {` 块中添加：

```nginx
server {
    listen 80;
    
    # 添加这一行
    client_max_body_size 500M;
    
    location /api/ {
        proxy_pass http://localhost:8000;
    }
}
```

### 步骤4: 测试配置

```bash
sudo nginx -t
```

应该看到：`syntax is ok` 和 `test is successful`

### 步骤5: 重启 nginx

```bash
# 方法1（推荐）
sudo systemctl reload nginx

# 方法2
sudo systemctl restart nginx

# 方法3
sudo nginx -s reload
```

### 步骤6: 验证

重新在GUI中上传更新包，应该成功了！

## 完整配置示例

```nginx
http {
    # 允许上传大文件
    client_max_body_size 500M;
    client_body_timeout 300s;
    
    server {
        listen 80;
        server_name your-server.com;
        
        # API代理
        location /api/ {
            proxy_pass http://localhost:8000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            
            # 超时设置
            proxy_read_timeout 300s;
            proxy_send_timeout 300s;
        }
        
        # WebSocket
        location /ws/ {
            proxy_pass http://localhost:8000;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }
    }
}
```

## 如果没有权限修改 nginx

联系你的系统管理员，告诉他们：

> 需要在 nginx 配置中添加 `client_max_body_size 500M;` 以支持上传大文件。

或者参考 `CHUNKED_UPLOAD_SOLUTION.md` 使用分块上传（需要修改代码）。

## 常见问题

### Q: 修改后还是 413？

1. 确认修改了正确的配置文件（用 `nginx -t` 查看）
2. 确认重启了 nginx
3. 清除浏览器缓存
4. 检查是否有多层代理（如 CDN、负载均衡器）

### Q: 应该设置多大？

根据你的更新包大小：
- 更新包 < 50MB → `client_max_body_size 100M;`
- 更新包 50-200MB → `client_max_body_size 500M;`
- 更新包 > 200MB → `client_max_body_size 1G;`

### Q: 会有安全问题吗？

不会，因为：
1. 需要管理员认证才能上传
2. 只影响 `/api/updates/upload` 接口
3. 这是标准做法，所有文件上传服务都这样配置

## Windows 用户

如果你的 nginx 在 Windows 上：

1. 找到 `nginx.conf`（通常在 nginx 安装目录的 `conf` 文件夹）
2. 用记事本打开
3. 添加 `client_max_body_size 500M;`
4. 保存
5. 在命令行运行：`nginx.exe -s reload`

## 验证配置生效

```bash
# 查看当前配置
nginx -T | grep client_max_body_size

# 应该看到：
# client_max_body_size 500M;
```

## 总结

这是一个**配置问题**，不是代码问题。

✅ **5分钟解决**：在 nginx 配置中加一行 `client_max_body_size 500M;`

❌ **不推荐**：修改代码实现分块上传（复杂且不必要）

这就像你家门太小，搬不进大家具。正确做法是**把门加宽**（改配置），而不是**把家具拆成小块**（分块上传）。
