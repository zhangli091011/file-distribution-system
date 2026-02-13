# -*- coding: utf-8 -*-
"""
异步加载工具

用于在后台线程加载数据，避免阻塞 UI
"""

from PyQt5.QtCore import QThread, pyqtSignal


class AsyncLoader(QThread):
    """
    异步加载线程
    
    在后台线程执行数据加载，完成后通过信号通知主线程
    """
    
    # 加载完成信号
    finished = pyqtSignal(object)  # 传递加载的数据
    # 加载失败信号
    error = pyqtSignal(str)  # 传递错误消息
    
    def __init__(self, load_func, parent=None):
        """
        初始化异步加载器
        
        Args:
            load_func: 加载数据的函数（无参数）
            parent: 父对象
        """
        super().__init__(parent)
        self.load_func = load_func
    
    def run(self):
        """执行加载"""
        try:
            # 在后台线程执行加载函数
            result = self.load_func()
            # 发送完成信号
            self.finished.emit(result)
        except Exception as e:
            # 发送错误信号
            self.error.emit(str(e))


class CachedAsyncLoader:
    """
    带缓存的异步加载器
    
    自动管理缓存，减少不必要的请求
    """
    
    def __init__(self, cache_timeout=60):
        """
        初始化
        
        Args:
            cache_timeout: 缓存过期时间（秒），0表示不缓存
        """
        self.cache_timeout = cache_timeout
        self.cache = {}
        self.cache_time = {}
    
    def load(self, key, load_func, callback, error_callback=None, force_refresh=False):
        """
        加载数据
        
        Args:
            key: 缓存键
            load_func: 加载函数
            callback: 成功回调
            error_callback: 错误回调
            force_refresh: 是否强制刷新
        """
        import time
        
        # 检查缓存
        if not force_refresh and key in self.cache:
            cache_age = time.time() - self.cache_time.get(key, 0)
            if cache_age < self.cache_timeout:
                # 缓存有效，直接返回
                callback(self.cache[key])
                return
        
        # 创建异步加载器
        loader = AsyncLoader(load_func)
        
        def on_finished(result):
            # 更新缓存
            self.cache[key] = result
            self.cache_time[key] = time.time()
            # 调用回调
            callback(result)
        
        def on_error(error_msg):
            if error_callback:
                error_callback(error_msg)
        
        loader.finished.connect(on_finished)
        loader.error.connect(on_error)
        loader.start()
    
    def clear_cache(self, key=None):
        """
        清除缓存
        
        Args:
            key: 缓存键，None表示清除所有
        """
        if key is None:
            self.cache.clear()
            self.cache_time.clear()
        else:
            self.cache.pop(key, None)
            self.cache_time.pop(key, None)


