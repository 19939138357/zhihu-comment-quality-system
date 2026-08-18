import torch
import torch.nn.functional as F
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import os
import time

class ModelLoader:
    def __init__(self):
        """初始化模型加载器"""
        self.model_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'trained_models',
            'best_model_2class_clustering_20251214_114833.pth'
        )
        self.tokenizer_path = 'hfl/chinese-roberta-wwm-ext'
        self.model = None
        self.tokenizer = None
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.load_model()
    
    def load_model(self):
        """加载模型"""
        try:
            # 加载分词器
            self.tokenizer = AutoTokenizer.from_pretrained(self.tokenizer_path)
            
            # 加载模型
            self.model = AutoModelForSequenceClassification.from_pretrained(
                self.tokenizer_path,
                num_labels=2
            )
            
            # 加载训练好的权重
            if os.path.exists(self.model_path):
                state_dict = torch.load(self.model_path, map_location=self.device)
                self.model.load_state_dict(state_dict)
            
            self.model.to(self.device)
            self.model.eval()
            print(f"模型加载成功，运行在 {self.device}")
        except Exception as e:
            print(f"模型加载失败: {e}")
    
    def get_model_info(self):
        """获取模型信息"""
        return {
            'method_name': 'BERT模型',
            'accuracy': '0.8221',
            'f1_weighted': '0.8157',
            'device': str(self.device),
            'last_updated': '2026-01-15'
        }
    
    def predict(self, text):
        """预测文本质量"""
        if not self.model or not self.tokenizer:
            return None
        
        try:
            # 分词
            inputs = self.tokenizer(
                text,
                max_length=128,
                padding=True,
                truncation=True,
                return_tensors='pt'
            )
            
            # 移动到设备
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # 预测
            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits
                probabilities = F.softmax(logits, dim=1)
                predicted_class = torch.argmax(logits, dim=1).item()
            
            # 转换结果
            quality_map = {0: '低质量', 1: '高质量'}
            predicted_quality = quality_map.get(predicted_class, '未知')
            confidence = probabilities[0, predicted_class].item()
            low_quality_prob = probabilities[0, 0].item()
            high_quality_prob = probabilities[0, 1].item()
            
            # 计算质量评分 (0-100)
            quality_score = int(high_quality_prob * 100)
            
            return {
                'predicted_quality': predicted_quality,
                'confidence': confidence,
                'low_quality_prob': low_quality_prob,
                'high_quality_prob': high_quality_prob,
                'quality_score': quality_score
            }
        except Exception as e:
            print(f"预测失败: {e}")
            return None

# 全局模型实例
model_loader = ModelLoader()
