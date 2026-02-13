# 文件分发系统 v1.3.0 更新说明

## 🎉 欢迎使用 v1.3.0

本次更新新增了三个重要功能，提升了系统的易用性和部署效率。

---

## 📦 新增功能概览

### 1. 🛡️ 防火墙自动检查
- 首次启动自动检查防火墙规则
- 智能提示管理员权限需求
- 支持服务端和客户端
- 支持 P2P 端口检查

### 2. 📦 批量生成安装包
- 从数据库批量生成客户端安装包
- 从配置文件批量生成
- 适合大规模部署（50+ 客户端）
- 自动生成预配置的安装包

### 3. 👥 用户管理工具
- 命令行工具管理系统用户
- 添加/删除用户
- 修改密码和角色
- 支持管理员和普通用户

---

## 🚀 快速开始

### 1. 首次启动（推荐以管理员身份运行）

**服务端：**
```batch
右键点击 start_server_gui.bat → 以管理员身份运行
```

**客户端：**
```batch
右键点击 start_client_gui.bat → 以管理员身份运行
```

系统会自动配置防火墙规则。

### 2. 管理用户

```batch
双击运行 user_manager.bat
```

功能：
- 列出所有用户
- 添加新用户
- 删除用户
- 修改密码
- 修改角色

### 3. 批量打包客户端

```batch
双击运行 batch_package_builder.bat
```

选项：
1. 从数据库批量生成（所有客户端）
2. 从数据库批量生成（指定客户端）
3. 从配置文件批量生成
4. 生成示例配置文件

---

## 📚 详细文档

- **[NEW_FEATURES_GUIDE.md](NEW_FEATURES_GUIDE.md)** - 新功能详细使用指南
- **[CHANGELOG_v1.3.md](CHANGELOG_v1.3.md)** - 完整更新日志
- **[README.md](README.md)** - 项目总览

---

## 🧪 测试新功能

运行测试脚本验证新功能：

```batch
双击运行 test_new_features.bat
```

测试内容：
- ✅ 防火墙管理器
- ✅ 打包构建器
- ✅ 批量打包构建器
- ✅ 用户管理器
- ✅ 启动脚本
- ✅ 文档完整性

---

## 📋 新增文件清单

### 核心功能
- `utils/firewall_manager.py` - 防火墙管理模块
- `batch_package_builder.py` - 批量打包工具
- `user_manager.py` - 用户管理工具

### 启动脚本
- `batch_package_builder.bat` - 批量打包启动脚本
- `user_manager.bat` - 用户管理启动脚本

### 文档
- `NEW_FEATURES_GUIDE.md` - 新功能使用指南
- `CHANGELOG_v1.3.md` - 更新日志
- `UPDATE_v1.3_README.md` - 本文件

### 测试
- `test_new_features.py` - 新功能测试脚本
- `test_new_features.bat` - 测试启动脚本

---

## 🔧 修改的文件

### 启动流程增强
- `server/run.py` - 添加防火墙检查
- `client/run.py` - 添加防火墙检查
- `server-gui/main.py` - 添加防火墙检查
- `client-gui/client_gui.py` - 添加防火墙检查

### 文档更新
- `README.md` - 添加新功能说明

---

## 💡 使用建议

### 首次部署流程

```
1. 以管理员身份启动服务端
   → start_server_gui.bat (右键 → 以管理员身份运行)
   → 自动配置防火墙

2. 创建系统用户
   → user_manager.bat
   → 添加管理员和普通用户

3. 在服务端 GUI 中创建客户端
   → 记录客户端信息

4. 批量生成安装包
   → batch_package_builder.bat
   → 选择从数据库生成

5. 分发安装包
   → 将 .zip 文件发送给用户
   → 用户解压后双击 .exe 运行
```

### 大规模部署（50+ 客户端）

```
1. 准备配置文件
   → batch_package_builder.bat
   → 选择"生成示例配置文件"
   → 编辑 batch_package_config.example.json

2. 批量打包
   → batch_package_builder.bat
   → 选择"从配置文件批量生成"
   → 等待打包完成（约 2-5 分钟/个）

3. 自动化分发
   → 使用脚本或网络共享
   → 配合远程桌面工具
```

---

## ⚠️ 注意事项

### 防火墙功能
- 添加防火墙规则需要管理员权限
- 如果没有权限，程序会提示但不会阻止启动
- 建议首次运行时以管理员身份启动

### 批量打包功能
- 需要安装 PyInstaller：`pip install pyinstaller`
- 单个客户端打包约需 2-5 分钟
- 批量打包时间较长，请耐心等待

### 用户管理功能
- 不能删除默认管理员账户 `admin`
- 密码最少 6 位字符
- 建议首次部署后修改默认密码

---

## 🔄 从 v1.2.x 升级

1. **备份数据**
   ```
   备份 server/data.db
   ```

2. **更新代码**
   ```
   复制新版本文件覆盖旧版本
   ```

3. **首次启动**
   ```
   以管理员身份运行（配置防火墙）
   ```

4. **完成！**
   ```
   所有功能正常使用
   ```

---

## 📞 获取帮助

### 文档
- [NEW_FEATURES_GUIDE.md](NEW_FEATURES_GUIDE.md) - 详细使用指南
- [README.md](README.md) - 项目总览
- [QUICKSTART.md](QUICKSTART.md) - 快速开始
- [GUI_README.md](GUI_README.md) - GUI 使用指南

### 测试
```batch
test_new_features.bat  # 测试新功能
```

---

## 🎯 下一步

1. **测试新功能**
   ```batch
   test_new_features.bat
   ```

2. **阅读详细文档**
   ```
   NEW_FEATURES_GUIDE.md
   ```

3. **开始使用**
   ```
   根据使用场景选择合适的功能
   ```

---

**版本**: v1.3.0  
**发布日期**: 2024-01-10  
**兼容性**: 完全兼容 v1.2.x

🎉 享受新功能带来的便利！
