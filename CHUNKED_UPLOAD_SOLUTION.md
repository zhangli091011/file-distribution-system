# 分块上传解决方案（备选）

## 适用场景

如果你**无法修改 nginx 配置**（例如使用云服务、没有管理员权限等），可以使用分块上传。

## 方案对比

| 方案 | 优点 | 缺点 | 推荐度 |
|-----|------|------|--------|
| 修改Nginx配置 | 简单、快速、标准做法 | 需要服务器权限 | ⭐⭐⭐⭐⭐ |
| 分块上传 | 不需要修改服务器配置 | 实现复杂、需要改代码 | ⭐⭐⭐ |

## 实现分块上传

### 1. 服务端API修改

在 `server/app/api/updates.py` 中添加分块上传接口：

```python
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, status
from pathlib import Path
import hashlib
import json

# 临时存储分块的目录
CHUNKS_DIR = Path("uploads_chunks")
CHUNKS_DIR.mkdir(exist_ok=True)

@router.post("/upload/chunk", summary="上传更新包分块")
async def upload_chunk(
    chunk: UploadFile = File(...),
    chunk_index: int = Form(...),
    total_chunks: int = Form(...),
    file_hash: str = Form(...),
    version: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    """
    分块上传更新包
    
    - chunk: 分块数据
    - chunk_index: 当前分块索引（从0开始）
    - total_chunks: 总分块数
    - file_hash: 文件MD5（用于标识文件）
    - version: 版本号
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    
    # 创建文件专用目录
    file_dir = CHUNKS_DIR / file_hash
    file_dir.mkdir(exist_ok=True)
    
    # 保存分块
    chunk_path = file_dir / f"chunk_{chunk_index}"
    content = await chunk.read()
    
    with open(chunk_path, 'wb') as f:
        f.write(content)
    
    # 检查是否所有分块都已上传
    uploaded_chunks = len(list(file_dir.glob("chunk_*")))
    
    if uploaded_chunks == total_chunks:
        # 合并分块
        final_file = await merge_chunks(file_dir, version, file_hash)
        
        # 清理分块
        import shutil
        shutil.rmtree(file_dir)
        
        return {
            "success": True,
            "completed": True,
            "message": "上传完成",
            "update_info": final_file
        }
    else:
        return {
            "success": True,
            "completed": False,
            "uploaded_chunks": uploaded_chunks,
            "total_chunks": total_chunks
        }


async def merge_chunks(chunk_dir: Path, version: str, file_hash: str):
    """合并分块文件"""
    filename = f"client_update_{version}.zip"
    final_path = UPDATES_DIR / filename
    
    # 按顺序合并分块
    with open(final_path, 'wb') as outfile:
        chunk_files = sorted(chunk_dir.glob("chunk_*"), 
                           key=lambda x: int(x.name.split('_')[1]))
        
        for chunk_file in chunk_files:
            with open(chunk_file, 'rb') as infile:
                outfile.write(infile.read())
    
    # 计算SHA256
    sha256_hash = hashlib.sha256()
    with open(final_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256_hash.update(chunk)
    
    file_size = final_path.stat().st_size
    
    # 更新元数据
    metadata_file = UPDATES_DIR / "metadata.json"
    if metadata_file.exists():
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
    else:
        metadata = {"updates": [], "current_version": "1.0.0"}
    
    from datetime import datetime
    update_info = {
        "version": version,
        "filename": filename,
        "sha256": sha256_hash.hexdigest(),
        "size": file_size,
        "created_at": datetime.now().isoformat(),
        "download_url": f"/api/updates/{filename}"
    }
    
    metadata["updates"].append(update_info)
    metadata["current_version"] = version
    
    with open(metadata_file, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    
    return update_info
```

### 2. 客户端（UpdateManager）修改

在 `server-gui/gui/update_manager.py` 中修改上传方法：

```python
def add_update_package_chunked(
    self,
    version: str,
    file_path: str,
    changelog: str = "",
    force_update: bool = False,
    chunk_size: int = 1024 * 1024  # 1MB per chunk
) -> dict:
    """
    分块上传更新包
    
    Args:
        version: 版本号
        file_path: 更新包文件路径
        changelog: 更新日志
        force_update: 是否强制更新
        chunk_size: 每个分块的大小（字节）
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"更新包文件不存在: {file_path}")
    
    # 计算文件MD5
    import hashlib
    md5_hash = hashlib.md5()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b""):
            md5_hash.update(chunk)
    file_hash = md5_hash.hexdigest()
    
    # 计算总分块数
    file_size = os.path.getsize(file_path)
    total_chunks = (file_size + chunk_size - 1) // chunk_size
    
    print(f"文件大小: {file_size / 1024 / 1024:.2f} MB")
    print(f"分块大小: {chunk_size / 1024:.2f} KB")
    print(f"总分块数: {total_chunks}")
    
    # 上传每个分块
    with open(file_path, 'rb') as f:
        for chunk_index in range(total_chunks):
            chunk_data = f.read(chunk_size)
            
            # 上传分块
            files = {
                'chunk': (f'chunk_{chunk_index}', chunk_data, 'application/octet-stream')
            }
            data = {
                'chunk_index': chunk_index,
                'total_chunks': total_chunks,
                'file_hash': file_hash,
                'version': version
            }
            
            headers = {}
            if self.api_client.token:
                headers['Authorization'] = f'Bearer {self.api_client.token}'
            
            response = self.api_client.session.post(
                f"{self.api_client.base_url}/api/updates/upload/chunk",
                files=files,
                data=data,
                headers=headers,
                timeout=60
            )
            
            if response.status_code != 200:
                raise Exception(f"分块 {chunk_index} 上传失败: {response.text}")
            
            result = response.json()
            progress = (chunk_index + 1) * 100 // total_chunks
            print(f"上传进度: {progress}% ({chunk_index + 1}/{total_chunks})")
            
            # 如果是最后一个分块且上传完成
            if result.get('completed'):
                update_info = result.get('update_info')
                
                # 保存到本地备份
                filename = f"client_update_{version}.zip"
                dest_path = self.updates_dir / filename
                import shutil
                shutil.copy2(file_path, dest_path)
                
                # 更新本地元数据
                self.metadata["updates"].append(update_info)
                self.metadata["current_version"] = version
                self._save_metadata()
                
                return update_info
    
    raise Exception("上传未完成")
```

### 3. UI修改

在 `server-gui/gui/widgets/update_dialog.py` 中修改：

```python
def add_update(self):
    """添加更新包"""
    version = self.version_input.text().strip()
    changelog = self.changelog_input.toPlainText().strip()
    force_update = self.force_update_checkbox.isChecked()
    
    if not version:
        QMessageBox.warning(self, "提示", "请输入版本号")
        return
    
    if not self.update_file:
        QMessageBox.warning(self, "提示", "请选择更新包文件")
        return
    
    # 检查文件大小，决定使用哪种上传方式
    import os
    file_size = os.path.getsize(self.update_file)
    file_size_mb = file_size / 1024 / 1024
    
    # 如果文件大于10MB，使用分块上传
    use_chunked = file_size_mb > 10
    
    # 创建进度对话框
    if use_chunked:
        progress_text = f"正在分块上传更新包到服务端...\n文件大小: {file_size_mb:.2f} MB"
    else:
        progress_text = "正在上传更新包到服务端..."
    
    progress = QProgressDialog(progress_text, "取消", 0, 100, self)
    progress.setWindowTitle("上传更新包")
    progress.setWindowModality(Qt.WindowModal)
    progress.setMinimumDuration(0)
    progress.setValue(0)
    progress.show()
    
    try:
        if use_chunked:
            # 使用分块上传
            self.result = self.update_manager.add_update_package_chunked(
                version,
                self.update_file,
                changelog,
                force_update
            )
        else:
            # 使用普通上传
            self.result = self.update_manager.add_update_package(
                version,
                self.update_file,
                changelog,
                force_update
            )
        
        progress.close()
        
        QMessageBox.information(
            self,
            "成功",
            f"更新包已成功上传到服务端！\n\n"
            f"版本: {version}\n"
            f"文件: {self.result['filename']}\n"
            f"大小: {self.result['size'] / 1024 / 1024:.2f} MB\n"
            f"上传方式: {'分块上传' if use_chunked else '直接上传'}\n\n"
            f"现在可以推送更新到客户端了。"
        )
        
        self.accept()
        
    except Exception as e:
        progress.close()
        QMessageBox.critical(
            self, 
            "上传失败", 
            f"更新包上传到服务端失败！\n\n"
            f"错误信息: {str(e)}\n\n"
            f"请检查：\n"
            f"1. 服务端是否正常运行\n"
            f"2. 网络连接是否正常\n"
            f"3. 是否有管理员权限"
        )
```

## 使用建议

1. **优先修改 Nginx 配置** - 这是标准做法，简单可靠
2. **如果无法修改配置** - 使用分块上传方案
3. **混合使用** - 小文件直接上传，大文件分块上传

## 性能对比

| 文件大小 | 直接上传 | 分块上传 |
|---------|---------|---------|
| < 10MB  | ✅ 推荐 | ❌ 不必要 |
| 10-50MB | ⚠️ 看配置 | ✅ 推荐 |
| > 50MB  | ❌ 可能失败 | ✅ 推荐 |

## 总结

- **最佳方案**: 修改 nginx 配置（参考 `NGINX_CONFIG_FIX.md`）
- **备选方案**: 实现分块上传（本文档）
- **推荐做法**: 先尝试修改配置，如果不行再用分块上传
