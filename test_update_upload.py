# -*- coding: utf-8 -*-
"""
测试更新包上传功能
"""

import os
import sys
import zipfile
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent / "server-gui"))

from gui.api_client import APIClient
from gui.update_manager import UpdateManager


def create_test_update_package():
    """创建测试更新包"""
    test_dir = Path("test_update_package")
    test_dir.mkdir(exist_ok=True)
    
    # 创建一个简单的更新脚本
    update_script = test_dir / "update.py"
    update_script.write_text("""
# -*- coding: utf-8 -*-
import sys
print("这是一个测试更新包")
print(f"安装目录: {sys.argv[1] if len(sys.argv) > 1 else '未指定'}")
""", encoding='utf-8')
    
    # 创建版本文件
    version_file = test_dir / "VERSION"
    version_file.write_text("1.1.0", encoding='utf-8')
    
    # 打包成ZIP
    zip_path = Path("test_update_1.1.0.zip")
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(update_script, "update.py")
        zipf.write(version_file, "VERSION")
    
    print(f"✅ 测试更新包创建成功: {zip_path}")
    print(f"   大小: {zip_path.stat().st_size / 1024:.2f} KB")
    
    return str(zip_path)


def test_update_upload():
    """测试更新包上传"""
    print("="*60)
    print("测试更新包上传功能")
    print("="*60)
    
    # 1. 创建测试更新包
    print("\n[1/4] 创建测试更新包...")
    update_file = create_test_update_package()
    
    # 2. 连接到服务端
    print("\n[2/4] 连接到服务端...")
    api_client = APIClient("http://localhost:8000")
    
    # 登录
    username = input("请输入管理员用户名 (默认: admin): ").strip() or "admin"
    password = input("请输入密码 (默认: admin123): ").strip() or "admin123"
    
    try:
        result = api_client.login(username, password)
        print(f"✅ 登录成功: {result.get('username')}")
    except Exception as e:
        print(f"❌ 登录失败: {e}")
        return
    
    # 3. 上传更新包
    print("\n[3/4] 上传更新包到服务端...")
    update_manager = UpdateManager(api_client)
    
    try:
        update_info = update_manager.add_update_package(
            version="1.1.0",
            file_path=update_file,
            changelog="测试更新包\n- 这是一个测试\n- 验证上传功能",
            force_update=False
        )
        
        print("✅ 更新包上传成功！")
        print(f"   版本: {update_info['version']}")
        print(f"   文件名: {update_info['filename']}")
        print(f"   大小: {update_info['size'] / 1024:.2f} KB")
        print(f"   SHA256: {update_info['sha256'][:16]}...")
        print(f"   下载URL: {update_info['download_url']}")
        
    except Exception as e:
        print(f"❌ 上传失败: {e}")
        return
    
    # 4. 验证更新包列表
    print("\n[4/4] 验证更新包列表...")
    try:
        updates = update_manager.get_updates()
        print(f"✅ 当前共有 {len(updates)} 个更新包")
        
        for update in updates:
            print(f"   - {update['version']}: {update['filename']}")
        
    except Exception as e:
        print(f"❌ 获取更新列表失败: {e}")
    
    print("\n" + "="*60)
    print("测试完成！")
    print("="*60)


if __name__ == "__main__":
    test_update_upload()
