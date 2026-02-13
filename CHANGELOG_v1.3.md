# 更新日志 v1.3.0

**发布日期**: 2024-01-10

---

## 🎉 新增功能

### 1. 防火墙自动检查与权限申请

**功能描述：**
首次启动主控端和客户端时，系统会自动检查 Windows 防火墙规则，并在需要时申请权限。

**实现细节：**
- 新增 `utils/firewall_manager.py` 防火墙管理模块
- 支持检查防火墙规则是否存在
- 支持自动添加防火墙规则（需要管理员权限）
- 支持程序规则和端口规则
- 智能提示用户权限需求

**修改的文件：**
- `server/run.py` - 添加防火墙检查
- `client/run.py` - 添加防火墙检查
- `server-gui/main.py` - 添加防火墙检查
- `client-gui/client_gui.py` - 添加防火墙检查

**使用方法：**
```batch
# 以管理员身份运行
右键点击启动脚本 → 选择"以管理员身份运行"
```

**防火墙规则：**
- `FileDistribution_Server` - 服务端程序
- `FileDistribution_ServerGUI` - 服务端GUI
- `FileDistribution_Client` - 客户端程序
- `FileDistribution_ClientGUI` - 客户端GUI
- `FileDistribution_Client_P2P` - 客户端P2P端口

---

### 2. 批量生成客户端安装包

**功能描述：**
支持从数据库或配置文件批量生成预配置的客户端安装包，适合大规模部署场景。

**实现细节：**
- 新增 `batch_package_builder.py` 批量打包工具
- 支持从数据库批量生成（所有客户端或指定客户端）
- 支持从 JSON 配置文件批量生成
- 自动生成预配置的 .env 文件
- 自动创建包含 README 的压缩包
- 实时显示打包进度
- 打包完成后显示统计信息

**新增文件：**
- `batch_package_builder.py` - 批量打包主程序
- `batch_package_builder.bat` - 批量打包启动脚本

**使用方法：**

**方式一：从数据库批量生成**
```batch
batch_package_builder.bat
选择选项 1 或 2
```

**方式二：从配置文件批量生成**
```batch
batch_package_builder.bat
选择选项 4 生成示例配置
编辑配置文件
选择选项 3 从配置文件生成
```

**配置文件格式：**
```json
{
  "clients": [
    {
      "name": "客户端1",
      "id": "client-uuid-1",
      "token": "client-token-1"
    }
  ]
}
```

**性能：**
- 单个客户端打包：2-5 分钟
- 批量打包 10 个：20-50 分钟
- 支持实时进度显示

---

### 3. 用户管理工具

**功能描述：**
提供命令行工具用于管理系统用户，包括添加、删除、修改密码和角色。

**实现细节：**
- 新增 `user_manager.py` 用户管理工具
- 支持列出所有用户
- 支持添加新用户（管理员/普通用户）
- 支持删除用户（保护默认管理员）
- 支持修改用户密码
- 支持修改用户角色
- 密码输入使用 `getpass` 隐藏显示
- 完整的输入验证和错误处理

**新增文件：**
- `user_manager.py` - 用户管理主程序
- `user_manager.bat` - 用户管理启动脚本

**使用方法：**
```batch
# 启动用户管理工具
user_manager.bat

# 选择操作
1. 列出所有用户
2. 添加新用户
3. 删除用户
4. 修改密码
5. 修改角色
```

**角色说明：**
- `admin` - 管理员：拥有所有权限
- `user` - 普通用户：只能查看和下载文件

**安全特性：**
- 密码最少 6 位
- 密码哈希存储
- 不能删除默认管理员
- 不能修改默认管理员角色

---

## 📝 文档更新

### 新增文档

1. **NEW_FEATURES_GUIDE.md** - 新功能使用指南
   - 防火墙检查详细说明
   - 批量打包完整教程
   - 用户管理使用指南
   - 最佳实践建议

2. **CHANGELOG_v1.3.md** - 本更新日志

### 更新文档

1. **README.md**
   - 添加新功能特性说明
   - 更新项目结构
   - 添加新功能工具使用说明

---

## 🔧 技术改进

### 代码结构

1. **新增 utils 模块**
   ```
   utils/
   └── firewall_manager.py  # 防火墙管理工具
   ```

2. **防火墙管理器类**
   - `FirewallManager.is_admin()` - 检查管理员权限
   - `FirewallManager.check_firewall_rule()` - 检查规则
   - `FirewallManager.add_firewall_rule()` - 添加规则
   - `FirewallManager.check_and_request_firewall_permission()` - 一键检查

3. **批量打包构建器类**
   - `BatchPackageBuilder.build_from_database()` - 从数据库生成
   - `BatchPackageBuilder.build_from_config()` - 从配置文件生成
   - 支持进度回调
   - 完整的错误处理

4. **用户管理器类**
   - `UserManager.list_users()` - 列出用户
   - `UserManager.add_user()` - 添加用户
   - `UserManager.delete_user()` - 删除用户
   - `UserManager.change_password()` - 修改密码
   - `UserManager.change_role()` - 修改角色

### 启动流程优化

**服务端启动流程：**
```
1. 加载环境变量
2. 检查防火墙规则 ⭐新增
3. 初始化数据库
4. 启动 FastAPI 服务
```

**客户端启动流程：**
```
1. 加载环境变量
2. 检查防火墙规则 ⭐新增
3. 检查 P2P 端口（如果启用）⭐新增
4. 连接服务器
5. 启动下载任务
```

---

## 🐛 Bug 修复

无重大 Bug 修复，本版本主要为功能新增。

---

## ⚠️ 注意事项

### 防火墙功能

1. **管理员权限**
   - 添加防火墙规则需要管理员权限
   - 如果没有权限，程序会提示但不会阻止启动
   - 建议首次运行时以管理员身份启动

2. **防火墙规则**
   - 规则名称以 `FileDistribution_` 开头
   - 可以在 Windows 防火墙高级设置中查看
   - 如需手动删除，在防火墙设置中删除对应规则

### 批量打包功能

1. **依赖要求**
   - 需要安装 PyInstaller：`pip install pyinstaller`
   - 需要安装所有客户端依赖
   - 建议在性能较好的机器上进行

2. **打包时间**
   - 单个客户端约需 2-5 分钟
   - 批量打包时间较长，请耐心等待
   - 可以看到实时进度

3. **输出文件**
   - 默认保存在 `./dist_packages` 目录
   - 每个安装包约 50-100MB
   - 包含完整的 Python 运行时和依赖

### 用户管理功能

1. **默认管理员**
   - 用户名：admin
   - 不能删除
   - 不能修改角色
   - 建议首次部署后修改密码

2. **密码安全**
   - 最少 6 位字符
   - 建议使用强密码
   - 密码哈希存储，不可逆

---

## 📊 兼容性

### 系统要求

- Windows 7 或更高版本
- Python 3.9+
- 管理员权限（用于防火墙配置）

### 向后兼容

- ✅ 完全兼容 v1.2.x
- ✅ 数据库结构无变化
- ✅ API 接口无变化
- ✅ 配置文件格式无变化

### 升级说明

从 v1.2.x 升级到 v1.3.0：

1. 备份数据库文件 `server/data.db`
2. 更新代码文件
3. 安装新依赖（如果有）
4. 首次启动时以管理员身份运行（配置防火墙）
5. 完成！

---

## 🎯 使用场景

### 场景 1：首次部署

```
1. 以管理员身份启动服务端
   → 自动配置防火墙

2. 使用用户管理工具创建账户
   → user_manager.bat

3. 在服务端 GUI 中创建客户端
   → 记录客户端信息

4. 使用批量打包工具生成安装包
   → batch_package_builder.bat

5. 分发安装包给用户
   → 用户解压运行即可
```

### 场景 2：大规模部署（50+ 客户端）

```
1. 准备配置文件
   → 使用 Excel 生成客户端列表
   → 转换为 JSON 配置文件

2. 批量打包
   → batch_package_builder.bat
   → 选择"从配置文件批量生成"

3. 自动化分发
   → 使用脚本或网络共享
   → 配合远程桌面工具
```

### 场景 3：权限管理

```
1. 创建不同角色的用户
   → 管理员：用于系统管理
   → 普通用户：用于日常操作

2. 定期审计
   → 列出所有用户
   → 删除不再使用的账户

3. 安全加固
   → 修改默认管理员密码
   → 使用强密码策略
```

---

## 📞 技术支持

如有问题，请查看：
- [NEW_FEATURES_GUIDE.md](NEW_FEATURES_GUIDE.md) - 新功能详细指南
- [README.md](README.md) - 项目总览
- [QUICKSTART.md](QUICKSTART.md) - 快速开始
- [GUI_README.md](GUI_README.md) - GUI 使用指南

---

## 🚀 下一步计划

v1.4.0 计划功能：
- [ ] GUI 用户管理界面
- [ ] 批量打包进度条（GUI）
- [ ] 防火墙规则管理界面
- [ ] 客户端分组批量打包
- [ ] 打包模板管理
- [ ] 更多安全特性

---

**版本**: v1.3.0  
**发布日期**: 2024-01-10  
**贡献者**: Kiro AI Assistant
