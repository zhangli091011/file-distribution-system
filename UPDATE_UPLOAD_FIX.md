# 更新包上传功能修复

## 问题描述

之前的实现中，服务端GUI在添加更新包时只是将文件保存到本地，并没有上传到服务端API服务器。这导致：

1. 推送更新通知后，客户端无法从服务端下载更新包
2. 服务端的 `updates` 目录中没有更新包文件
3. 客户端访问 `/api/updates/{filename}` 时返回 404

## 解决方案

### 1. 服务端API增强

在 `server/app/api/updates.py` 中添加了更新包上传接口：

```python
@router.post("/upload", summary="上传更新包")
async def upload_update_package(
    file: UploadFile = File(...),
    version: str = Form(...),
    changelog: str = Form(default=""),
    force_update: bool = Form(default=False),
    current_user: User = Depends(get_current_user)
):
    """上传客户端更新包到服务器"""
```

**功能特性：**
- 只有管理员可以上传更新包
- 自动计算文件SHA256哈希
- 自动更新元数据文件 `updates/metadata.json`
- 支持版本覆盖（相同版本会替换）
- 验证文件格式（只允许ZIP）
- 防止路径遍历攻击

### 2. UpdateManager修改

修改 `server-gui/gui/update_manager.py` 中的 `add_update_package` 方法：

**之前：** 只复制文件到本地 `updates` 目录

**现在：** 
1. 上传文件到服务端API
2. 同时保存到本地作为备份
3. 更新本地元数据

```python
def add_update_package(self, version, file_path, changelog, force_update):
    # 上传到服务端
    response = self.api_client.session.post(
        f"{self.api_client.base_url}/api/updates/upload",
        files={'file': ...},
        data={'version': version, 'changelog': changelog, ...}
    )
    
    # 同时保存到本地备份
    shutil.copy2(file_path, dest_path)
```

## 工作流程

### 添加更新包流程

```
服务端GUI
    ↓ 选择更新包文件
    ↓ 填写版本、更新日志等信息
    ↓ 点击"添加"
    ↓
UpdateManager.add_update_package()
    ↓ 上传文件到服务端API
    ↓ POST /api/updates/upload
    ↓
服务端API
    ↓ 验证管理员权限
    ↓ 保存文件到 updates/ 目录
    ↓ 计算SHA256哈希
    ↓ 更新 metadata.json
    ↓ 返回更新包信息
    ↓
UpdateManager
    ↓ 保存到本地备份
    ↓ 更新本地元数据
    ↓ 完成
```

### 推送更新流程

```
服务端GUI
    ↓ 选择更新包
    ↓ 选择目标客户端
    ↓ 点击"推送更新"
    ↓
UpdateManager.push_update_notification()
    ↓ 构建更新通知消息
    ↓ 通过WebSocket推送到客户端
    ↓
客户端
    ↓ 接收更新通知
    ↓ 记录日志（版本、大小、更新说明）
    ↓ 开始自动更新流程
    ↓
ClientUpdater.auto_update()
    ↓ [1/3] 检查更新
    ↓ GET /api/updates/check
    ↓ [2/3] 下载更新包
    ↓ GET /api/updates/{filename}  ← 现在可以成功下载！
    ↓ 验证SHA256哈希
    ↓ [3/3] 应用更新
    ↓ 解压并执行更新脚本
    ↓ 重启客户端
```

## 测试方法

### 1. 使用测试脚本

```bash
cd file-distribution-system
python test_update_upload.py
```

测试脚本会：
1. 创建一个测试更新包（ZIP文件）
2. 登录到服务端（需要管理员账号）
3. 上传更新包到服务端
4. 验证更新包列表

### 2. 手动测试

1. **启动服务端：**
   ```bash
   cd server
   python run.py
   ```

2. **启动服务端GUI：**
   ```bash
   cd server-gui
   python main.py
   ```

3. **添加更新包：**
   - 在GUI中点击"远程更新"
   - 点击"➕ 添加更新包"
   - 选择ZIP文件
   - 填写版本号和更新日志
   - 点击"添加"

4. **验证上传：**
   - 检查服务端 `updates/` 目录是否有文件
   - 检查 `updates/metadata.json` 是否更新
   - 在浏览器访问：`http://localhost:8000/api/updates/check?client_id=xxx&current_version=1.0.0`

5. **推送更新：**
   - 选择更新包
   - 选择目标客户端
   - 点击"📤 推送更新"
   - 观察客户端日志

## 文件变更

### 修改的文件

1. **server/app/api/updates.py**
   - 添加 `upload_update_package` 接口
   - 导入 `UploadFile`, `File`, `Form`, `get_current_user`, `User`

2. **server-gui/gui/update_manager.py**
   - 修改 `add_update_package` 方法
   - 添加文件上传到服务端的逻辑

### 新增的文件

1. **test_update_upload.py**
   - 测试更新包上传功能的脚本

## 注意事项

### 权限要求

- 上传更新包需要**管理员权限**
- 客户端下载更新包需要**客户端认证**（Bearer Token）

### 文件大小

- 上传超时设置为 300 秒（5分钟）
- 适合大多数更新包（通常 < 100MB）
- 如果更新包很大，可能需要调整超时时间

### 安全性

- 文件名验证：防止路径遍历攻击
- 格式验证：只允许 ZIP 文件
- SHA256校验：确保文件完整性
- 权限验证：只有管理员可以上传

### 网络要求

- 服务端GUI需要能访问服务端API（通常是 `http://localhost:8000`）
- 如果GUI和API在不同机器上，需要配置正确的 `base_url`

## 常见问题

### Q1: 上传失败，提示"权限不足"

**A:** 确保使用管理员账号登录服务端GUI。

### Q2: 客户端下载失败，返回404

**A:** 检查：
1. 更新包是否成功上传到服务端
2. 服务端 `updates/` 目录是否存在文件
3. `metadata.json` 是否正确更新

### Q3: 上传超时

**A:** 
1. 检查网络连接
2. 如果文件很大，增加超时时间
3. 考虑压缩更新包

### Q4: 客户端收到通知但不下载

**A:** 检查客户端日志：
1. 是否收到更新通知
2. 是否开始下载
3. 下载URL是否正确
4. 认证Token是否有效

## 后续优化建议

1. **断点续传：** 支持大文件的断点续传
2. **增量更新：** 只下载变更的文件
3. **CDN支持：** 将更新包托管到CDN
4. **版本管理：** 支持多版本并存
5. **回滚机制：** 更新失败时自动回滚
6. **进度显示：** 在GUI中显示上传进度

## 总结

此次修复解决了更新包无法从服务端下载的问题，完善了远程更新功能的完整流程。现在：

✅ 服务端GUI可以上传更新包到服务端API  
✅ 客户端可以从服务端下载更新包  
✅ 推送更新功能完整可用  
✅ 支持管理员权限控制  
✅ 支持文件完整性校验  
