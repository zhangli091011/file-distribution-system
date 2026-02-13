# P2P 功能快速开始

## 🚀 5分钟启用 P2P 功能

### 步骤 1: 更新配置 (1分钟)

编辑客户端配置文件 `client/.env`：

```bash
# 添加以下配置
P2P_ENABLED=True
P2P_PORT=9000
P2P_PRIORITY=True
AUTO_UPDATE_ENABLED=True
```

### 步骤 2: 重启客户端 (1分钟)

```bash
# Windows
start_client_gui.bat

# 或命令行
cd client
python -m agent.main
```

### 步骤 3: 验证功能 (1分钟)

查看客户端日志，应该看到：

```
[INFO] P2P功能已启用
[INFO] P2P 服务器已启动，监听端口: 9000
[INFO] 扫描下载目录，添加 X 个文件到P2P共享
```

### 步骤 4: 测试下载 (2分钟)

1. 在服务端推送一个文件给多个客户端
2. 第一个客户端从服务器下载
3. 其他客户端自动从第一个客户端获取
4. 查看日志确认 P2P 下载

---

## 🎯 典型使用场景

### 场景: 10台内网机器下载同一文件

#### 传统方式
```
服务器 ─┬─> 客户端1 (10MB/s)
        ├─> 客户端2 (10MB/s)
        ├─> 客户端3 (10MB/s)
        └─> ... (10台)

服务器带宽: 100MB/s
总时间: 取决于服务器带宽
```

#### P2P方式
```
服务器 ──> 客户端1 (10MB/s)
              │
              ├─> 客户端2 (100MB/s 内网)
              ├─> 客户端3 (100MB/s 内网)
              └─> ... (9台)

服务器带宽: 10MB/s
总时间: 大幅缩短
节省带宽: 90%
```

---

## 📋 配置说明

### 最小配置（推荐）

```bash
P2P_ENABLED=True
```

就这一行！其他都有默认值。

### 完整配置

```bash
# P2P 功能
P2P_ENABLED=True              # 启用P2P
P2P_PORT=9000                 # 监听端口
P2P_CHUNK_SIZE=1048576        # 分片大小 (1MB)
P2P_PRIORITY=True             # 优先使用P2P

# 自动更新
AUTO_UPDATE_ENABLED=True      # 启用自动更新
UPDATE_CHECK_INTERVAL=3600    # 检查间隔 (1小时)
CONFIG_SYNC_INTERVAL=300      # 配置同步 (5分钟)
```

---

## 🔧 常见问题

### Q: P2P 会影响现有功能吗？
**A**: 不会。P2P 是可选功能，失败会自动回退到服务器下载。

### Q: 需要修改服务器代码吗？
**A**: 不需要。客户端自动处理 P2P 逻辑。

### Q: 如何禁用 P2P？
**A**: 设置 `P2P_ENABLED=False` 或删除该配置项。

### Q: P2P 安全吗？
**A**: 所有文件都会校验 SHA256，确保完整性。建议仅在内网使用。

### Q: 端口被占用怎么办？
**A**: 修改 `P2P_PORT=9001`（或其他可用端口）。

---

## 📊 效果验证

### 查看日志

```bash
# 客户端1（第一个下载）
[INFO] 从服务器下载: file.zip
[INFO] 下载完成: file.zip
[INFO] 添加P2P文件: file.zip

# 客户端2（后续下载）
[INFO] 尝试从P2P节点下载: file.zip
[INFO] 在节点 client-001 找到文件
[INFO] P2P下载进度: file.zip - 50%
[INFO] P2P下载完成: file.zip
```

### 监控带宽

- 服务器带宽: 仅第一个客户端占用
- 内网带宽: 后续客户端使用
- 总体效果: 服务器压力大幅降低

---

## 🎓 最佳实践

### 1. 内网部署
- 确保客户端在同一内网
- 配置防火墙允许 P2P 端口
- 优先启动"种子"客户端

### 2. 分组策略
- 每个子网至少1个种子客户端
- 种子客户端优先从服务器下载
- 其他客户端从种子获取

### 3. 监控和维护
- 定期查看日志
- 监控 P2P 节点状态
- 清理旧文件释放空间

---

## 🚀 下一步

1. ✅ 启用 P2P 功能
2. ✅ 测试下载
3. 📖 阅读 [P2P_FEATURE_GUIDE.md](P2P_FEATURE_GUIDE.md) 了解更多
4. 🔧 根据需要调整配置
5. 📊 监控效果和优化

---

## 📞 需要帮助？

- 📖 [P2P_FEATURE_GUIDE.md](P2P_FEATURE_GUIDE.md) - 完整指南
- 🐛 [PACKAGE_TROUBLESHOOTING.md](PACKAGE_TROUBLESHOOTING.md) - 故障排查
- 📝 [README.md](README.md) - 主文档

---

**开始使用 P2P，享受高速文件分发！** 🎉
