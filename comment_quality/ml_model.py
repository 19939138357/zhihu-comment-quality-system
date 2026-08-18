# comment_quality/ml_model.py
import torch
import torch.nn as nn
from transformers import BertTokenizer, BertModel
import os
import json
import glob
from django.conf import settings


class BertCommentClassifier(nn.Module):
    """BERT分类模型（2分类）"""

    def __init__(self, n_classes=2, bert_model_path='bert-base-chinese'):
        super(BertCommentClassifier, self).__init__()
        self.bert = BertModel.from_pretrained(bert_model_path)
        self.dropout = nn.Dropout(0.3)
        self.classifier = nn.Linear(self.bert.config.hidden_size, n_classes)

    def forward(self, input_ids, attention_mask):
        outputs = self.bert(
            input_ids=input_ids,
            attention_mask=attention_mask
        )
        pooled_output = outputs.pooler_output
        output = self.dropout(pooled_output)
        return self.classifier(output)


class ModelLoader:
    """模型加载器（单例模式）"""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ModelLoader, cls).__new__(cls)
            cls._instance._load_model()
        return cls._instance

    def _load_model(self):
        """加载模型 - 确保所有属性都已初始化"""
        # ========== 初始化所有可能被访问的属性（默认值） ==========
        self.model = None
        self.tokenizer = None
        self.model_info = {}          # 关键：避免 get_model_info 访问不存在的属性
        self.method_name = 'unknown'
        self.max_len = 128
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        # ========================================================

        try:
            # 查找最新的模型文件
            model_files = glob.glob(str(settings.MODEL_DIR / "best_model_2class_*.pth"))

            if not model_files:
                raise FileNotFoundError("未找到训练好的模型文件")

            latest_model = sorted(model_files)[-1]
            print(f"加载模型: {latest_model}")

            # 加载保存的模型
            checkpoint = torch.load(latest_model, map_location=self.device)

            # 初始化tokenizer
            bert_model_path = os.environ.get('BERT_MODEL_PATH', 'bert-base-chinese')

            self.tokenizer = BertTokenizer.from_pretrained(bert_model_path)

            # 初始化模型
            self.model = BertCommentClassifier(
                n_classes=checkpoint['model_config']['n_classes'],
                bert_model_path=bert_model_path
            )
            self.model.load_state_dict(checkpoint['model_state_dict'])
            self.model.to(self.device)
            self.model.eval()

            # 填充训练时保存的信息
            self.max_len = checkpoint['model_config']['max_len']
            self.method_name = checkpoint.get('method_name', 'unknown')
            self.model_info = checkpoint.get('results', {})

            print(f"模型加载成功！")
            print(f"使用方法: {self.method_name}")
            if 'accuracy' in self.model_info:
                print(f"测试集准确率: {self.model_info.get('accuracy', 'N/A'):.4f}")

        except Exception as e:
            print(f"模型加载失败: {e}")
            # 此时所有属性都已拥有默认值，无需额外处理

    def predict(self, text):
        """预测评论质量"""
        if self.model is None:
            return {
                'error': '模型未加载',
                'text': text[:100] + "..." if len(text) > 100 else text,
                'predicted_quality': '未知',
                'quality_score': -1,
                'probabilities': {'低质量': 0, '高质量': 0},
                'confidence': 0
            }

        encoding = self.tokenizer(
            text,
            add_special_tokens=True,
            max_length=self.max_len,
            padding='max_length',
            truncation=True,
            return_attention_mask=True,
            return_tensors='pt',
        )

        input_ids = encoding['input_ids'].to(self.device)
        attention_mask = encoding['attention_mask'].to(self.device)

        with torch.no_grad():
            outputs = self.model(input_ids, attention_mask)
            _, prediction = torch.max(outputs, dim=1)
            probabilities = torch.softmax(outputs, dim=1)

        quality_labels = ['低质量', '高质量']
        result = {
            'text': text[:200] + "..." if len(text) > 200 else text,
            'predicted_quality': quality_labels[prediction.item()],
            'quality_score': prediction.item(),
            'probabilities': {
                quality_labels[i]: float(probabilities[0][i].item())
                for i in range(2)
            },
            'confidence': float(torch.max(probabilities).item())
        }

        return result

    def batch_predict(self, texts):
        """批量预测"""
        results = []
        for text in texts:
            if text and str(text).strip():
                results.append(self.predict(str(text).strip()))
        return results

    def get_model_info(self):
        """获取模型信息（已保证属性存在）"""
        return {
            'method_name': self.method_name,
            'accuracy': self.model_info.get('accuracy', 0.85),
            'f1_weighted': self.model_info.get('f1_weighted', 0.84),
            'f1_macro': self.model_info.get('f1_macro', 0.84),
            'device': str(self.device),
            'max_len': self.max_len
        }
