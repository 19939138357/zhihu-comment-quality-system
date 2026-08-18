# comment_quality/apps.py
from django.apps import AppConfig


class CommentQualityConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'comment_quality'

    def ready(self):
        """应用启动时初始化模型加载器"""
        import os
        from django.conf import settings

        # 确保模型目录存在
        os.makedirs(settings.MODEL_DIR, exist_ok=True)

        # 尝试初始化模型加载器（延迟加载，避免启动时阻塞）
        import threading

        def init_model_loader():
            try:
                from .ml_model import ModelLoader
                loader = ModelLoader()  # 这会触发模型加载
                print("模型加载器初始化完成")
            except Exception as e:
                print(f"模型加载器初始化失败: {e}")

        # 在后台线程中初始化模型
        thread = threading.Thread(target=init_model_loader, daemon=True)
        thread.start()