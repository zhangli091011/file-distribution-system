# Nginx 413 错误修复指南

## 问题

上传更新包时出现 `413 Request Entity Too Large` 错误，这是因为 nginx 默认限制上传文件大小为 1MB。

## 解决方案

### 方案1: 修改 Nginx 配置（推荐）

找到你的 nginx 配置文件，通常在：
- Linux: `/etc/nginx/nginx.conf` 或 `/etc/nginx/sites-available/default`
- Windows: `nginx安装目录/conf/nginx.conf`

#### 步骤1: 编辑配置文件

在 `http` 或 `server` 或 `location` 块中添加：

```nginx
# 允许上传最大 500MB 的文件
client_max_body_size 500M;

# 如果上传很慢，也增加超时时间
client_body_timeout 300s;
proxy_read_timeout 300s;
proxy_send_timeout 300s;
```

**完整示例配置：**

```nginx
http {
    # 全局设置（影响所有server）
    client_max_body_size 500M;
    client_body_timeout 300s;
    
    server {
        listen 80;
        server_name your-domain.com;
        
        # 或者只针对特定location
        location /api/updates/upload {
            client_max_body_size 500M;
            client_body_timeout 300s;
            proxy_read_timeout 300s;
            
            proxy_pass http://localhost:8000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
        
        # 其他API
        location /api/ {
            proxy_pass http://localhost:8000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
    }
}
```

#### 步骤2: 测试配置

```bash
# Linux
sudo nginx -t

# Windows
nginx.exe -t
```

#### 步骤3: 重启 Nginx

```bash
# Linux
sudo systemctl restart nginx
# 或
sudo service nginx restart

# Windows
nginx.exe -s reload
```

#### 步骤4: 验证

```bash
# 查看当前配置
nginx -T | grep client_max_body_size
```

### 方案2: 如果没有 Nginx

如果你直接访问 FastAPI（没有 nginx），需要配置 FastAPI/Uvicorn：

在 `server/run.py` 中：

```python
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        # 增加请求体大小限制（500MB）
        limit_max_requests=1000,
        timeout_keep_alive=300
    )
```

### 方案3: 临时测试（不推荐生产环境）

如果只是测试，可以临时禁用限制：

```nginx
client_max_body_size 0;  # 0 表示不限制
```

## 推荐配置值

根据更新包大小选择：

| 更新包大小 | 推荐配置 |
|----------|---------|
| < 50MB   | `client_max_body_size 100M;` |
| 50-200MB | `client_max_body_size 500M;` |
| > 200MB  | `client_max_body_size 1G;` |

## 常见问题

### Q1: 修改后还是 413 错误？

**检查清单：**
1. 确认修改了正确的配置文件
2. 确认配置在正确的块中（http/server/location）
3. 确认重启了 nginx
4. 检查是否有多个 nginx 实例
5. 查看 nginx 错误日志

```bash
# 查看错误日志
tail -f /var/log/nginx/error.log
```

### Q2: 如何找到 nginx 配置文件？

```bash
# Linux
nginx -t
# 会显示配置文件路径

# 或者
ps aux | grep nginx
# 查看nginx进程，找到配置文件路径
```

### Q3: 修改后如何确认生效？

```bash
# 查看当前配置
nginx -T | grep client_max_body_size

# 或者测试上传
curl -X POST http://your-server/api/updates/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@large_file.zip" \
  -F "version=1.0.0"
```

### Q4: 还有其他限制吗？

是的，可能还需要检查：

1. **PHP限制**（如果使用PHP）：
   ```ini
   upload_max_filesize = 500M
   post_max_size = 500M
   ```

2. **FastAPI/Uvicorn限制**：
   默认没有限制，但可以配置

3. **操作系统限制**：
   检查磁盘空间和临时目录

4. **防火墙/负载均衡器**：
   可能也有大小限制

## 完整的 Nginx 配置示例

```nginx
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log;
pid /run/nginx.pid;

events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;
    
    # 日志格式
    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for"';
    
    access_log /var/log/nginx/access.log main;
    
    # 性能优化
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    
    # 文件上传配置
    client_max_body_size 500M;
    client_body_timeout 300s;
    client_body_buffer_size 128k;
    
    # Gzip压缩
    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types text/plain text/css text/xml text/javascript 
               application/json application/javascript application/xml+rss;
    
    # 上游服务器（FastAPI）
    upstream fastapi_backend {
        server 127.0.0.1:8000;
    }
    
    server {
        listen 80;
        server_name your-domain.com;
        
        # 访问日志
        access_log /var/log/nginx/app_access.log;
        error_log /var/log/nginx/app_error.log;
        
        # API代理
        location /api/ {
            proxy_pass http://fastapi_backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # 超时设置
            proxy_connect_timeout 300s;
            proxy_send_timeout 300s;
            proxy_read_timeout 300s;
        }
        
        # WebSocket代理
        location /ws/ {
            proxy_pass http://fastapi_backend;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            
            # WebSocket超时
            proxy_read_timeout 3600s;
            proxy_send_timeout 3600s;
        }
        
        # 健康检查
        location /health {
            proxy_pass http://fastapi_backend;
            access_log off;
        }
    }
}
```

## 验证修复

修改配置后，运行测试：

```bash
cd file-distribution-system
python test_update_upload.py
```

应该能成功上传更新包。

## 监控上传

查看上传进度：

```bash
# 实时查看nginx日志
tail -f /var/log/nginx/access.log

# 查看上传的文件大小
ls -lh server/updates/
```

## 总结

413 错误是 nginx 的正常保护机制，修改配置即可解决：

1. 找到 nginx 配置文件
2. 添加 `client_max_body_size 500M;`
3. 重启 nginx
4. 测试上传

这是标准做法，所有需要上传大文件的Web应用都需要这样配置。
