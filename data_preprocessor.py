import pandas as pd
import numpy as np
import re
import jieba
import os
import logging
from typing import List, Dict, Tuple, Optional
from datetime import datetime
from sklearn.model_selection import train_test_split

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DataPreprocessor:
    """数据预处理器"""
    
    def __init__(self, min_length: int = 10, max_length: int = 500):
        self.min_length = min_length
        self.max_length = max_length
        self.stopwords = self._load_stopwords()
    
    def _load_stopwords(self) -> set:
        """
        加载停用词
        
        Returns:
            停用词集合
        """
        stopwords = set()
        
        common_stopwords = [
            '的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一',
            '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有',
            '看', '好', '自己', '这', '那', '个', '吗', '吧', '啊', '呢', '哦', '嗯',
            '什么', '怎么', '为什么', '因为', '所以', '但是', '然后', '还是', '或者',
            '虽然', '如果', '只要', '只有', '可以', '能够', '应该', '需要', '想要',
            '这个', '那个', '这些', '那些', '这种', '那种', '这里', '那里', '现在',
            '已经', '还是', '还是', '还是', '还是', '还是', '还是', '还是', '还是'
        ]
        
        stopwords.update(common_stopwords)
        return stopwords
    
    def clean_text(self, text: str) -> str:
        """
        清理文本
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        if not isinstance(text, str):
            return ""
        
        text = text.strip()
        
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'&nbsp;', ' ', text)
        text = re.sub(r'&lt;', '<', text)
        text = re.sub(r'&gt;', '>', text)
        text = re.sub(r'&amp;', '&', text)
        
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s，。！？、；：""''（）《》【】]', '', text)
        
        text = re.sub(r'\s+', ' ', text)
        
        text = text.strip()
        
        return text
    
    def remove_duplicates(self, df: pd.DataFrame, column: str = 'content') -> pd.DataFrame:
        """
        去除重复数据
        
        Args:
            df: 数据框
            column: 用于去重的列名
            
        Returns:
            去重后的数据框
        """
        original_count = len(df)
        df = df.drop_duplicates(subset=[column], keep='first')
        removed_count = original_count - len(df)
        
        logger.info(f"去重完成，移除了 {removed_count} 条重复数据")
        
        return df
    
    def filter_by_length(self, df: pd.DataFrame, column: str = 'content') -> pd.DataFrame:
        """
        根据文本长度过滤数据
        
        Args:
            df: 数据框
            column: 文本列名
            
        Returns:
            过滤后的数据框
        """
        original_count = len(df)
        
        df['text_length'] = df[column].str.len()
        df = df[(df['text_length'] >= self.min_length) & (df['text_length'] <= self.max_length)]
        df = df.drop('text_length', axis=1)
        
        removed_count = original_count - len(df)
        
        logger.info(f"长度过滤完成，移除了 {removed_count} 条不符合长度要求的数据")
        
        return df
    
    def remove_empty_or_invalid(self, df: pd.DataFrame, column: str = 'content') -> pd.DataFrame:
        """
        移除空值或无效数据
        
        Args:
            df: 数据框
            column: 文本列名
            
        Returns:
            清理后的数据框
        """
        original_count = len(df)
        
        df = df.dropna(subset=[column])
        df = df[df[column].str.strip() != '']
        df = df[df[column].str.len() > 0]
        
        removed_count = original_count - len(df)
        
        logger.info(f"空值过滤完成，移除了 {removed_count} 条空值或无效数据")
        
        return df
    
    def normalize_text(self, df: pd.DataFrame, column: str = 'content') -> pd.DataFrame:
        """
        标准化文本
        
        Args:
            df: 数据框
            column: 文本列名
            
        Returns:
            标准化后的数据框
        """
        logger.info("开始文本标准化...")
        
        df[column] = df[column].apply(self.clean_text)
        
        logger.info("文本标准化完成")
        
        return df
    
    def add_text_features(self, df: pd.DataFrame, column: str = 'content') -> pd.DataFrame:
        """
        添加文本特征
        
        Args:
            df: 数据框
            column: 文本列名
            
        Returns:
            添加特征后的数据框
        """
        logger.info("开始添加文本特征...")
        
        df['char_count'] = df[column].str.len()
        df['word_count'] = df[column].apply(lambda x: len(list(jieba.cut(x))))
        df['sentence_count'] = df[column].apply(lambda x: len(re.split(r'[。！？；]', x)))
        
        df['avg_word_length'] = df['char_count'] / (df['word_count'] + 1)
        
        logger.info("文本特征添加完成")
        
        return df
    
    def balance_dataset(self, df: pd.DataFrame, label_column: str = 'label', method: str = 'undersample') -> pd.DataFrame:
        """
        平衡数据集
        
        Args:
            df: 数据框
            label_column: 标签列名
            method: 平衡方法 ('undersample' 或 'oversample')
            
        Returns:
            平衡后的数据框
        """
        if label_column not in df.columns:
            logger.warning(f"数据框中不存在 {label_column} 列，跳过数据平衡")
            return df
        
        label_counts = df[label_column].value_counts()
        logger.info(f"原始数据分布: {label_counts.to_dict()}")
        
        if method == 'undersample':
            min_count = label_counts.min()
            balanced_dfs = []
            
            for label in label_counts.index:
                label_df = df[df[label_column] == label]
                if len(label_df) > min_count:
                    label_df = label_df.sample(n=min_count, random_state=42)
                balanced_dfs.append(label_df)
            
            balanced_df = pd.concat(balanced_dfs, ignore_index=True)
            balanced_df = balanced_df.sample(frac=1, random_state=42).reset_index(drop=True)
            
        elif method == 'oversample':
            max_count = label_counts.max()
            balanced_dfs = []
            
            for label in label_counts.index:
                label_df = df[df[label_column] == label]
                if len(label_df) < max_count:
                    repeat_times = max_count // len(label_df) + 1
                    label_df = pd.concat([label_df] * repeat_times, ignore_index=True)
                    label_df = label_df.sample(n=max_count, random_state=42)
                balanced_dfs.append(label_df)
            
            balanced_df = pd.concat(balanced_dfs, ignore_index=True)
            balanced_df = balanced_df.sample(frac=1, random_state=42).reset_index(drop=True)
        
        else:
            logger.warning(f"未知的平衡方法: {method}，跳过数据平衡")
            return df
        
        logger.info(f"平衡后数据分布: {balanced_df[label_column].value_counts().to_dict()}")
        
        return balanced_df
    
    def split_dataset(self, df: pd.DataFrame, test_size: float = 0.2, val_size: float = 0.1, 
                     random_state: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        划分数据集
        
        Args:
            df: 数据框
            test_size: 测试集比例
            val_size: 验证集比例
            random_state: 随机种子
            
        Returns:
            训练集、验证集、测试集
        """
        logger.info(f"开始划分数据集 (测试集: {test_size}, 验证集: {val_size})...")
        
        train_df, temp_df = train_test_split(df, test_size=(test_size + val_size), random_state=random_state)
        val_df, test_df = train_test_split(temp_df, test_size=test_size/(test_size + val_size), random_state=random_state)
        
        logger.info(f"数据集划分完成 - 训练集: {len(train_df)}, 验证集: {len(val_df)}, 测试集: {len(test_df)}")
        
        return train_df, val_df, test_df
    
    def process_pipeline(self, df: pd.DataFrame, text_column: str = 'content', 
                        label_column: Optional[str] = None) -> pd.DataFrame:
        """
        完整的数据预处理流程
        
        Args:
            df: 原始数据框
            text_column: 文本列名
            label_column: 标签列名（可选）
            
        Returns:
            处理后的数据框
        """
        logger.info("开始数据预处理流程...")
        
        original_count = len(df)
        
        df = self.remove_empty_or_invalid(df, text_column)
        df = self.normalize_text(df, text_column)
        df = self.remove_duplicates(df, text_column)
        df = self.filter_by_length(df, text_column)
        df = self.add_text_features(df, text_column)
        
        if label_column and label_column in df.columns:
            df = self.balance_dataset(df, label_column)
        
        final_count = len(df)
        logger.info(f"数据预处理完成，从 {original_count} 条数据减少到 {final_count} 条数据")
        
        return df
    
    def save_processed_data(self, df: pd.DataFrame, output_file: str):
        """
        保存处理后的数据
        
        Args:
            df: 数据框
            output_file: 输出文件名
        """
        os.makedirs(os.path.dirname(output_file) if os.path.dirname(output_file) else '.', exist_ok=True)
        
        if output_file.endswith('.csv'):
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
        elif output_file.endswith('.xlsx'):
            df.to_excel(output_file, index=False)
        else:
            df.to_csv(output_file, index=False, encoding='utf-8-sig')
        
        logger.info(f"已保存处理后的数据到 {output_file}")


def main():
    """主函数 - 示例用法"""
    
    input_file = 'media/zhihu_comments.csv'
    output_file = os.path.join('media', f'processed_comments_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
    
    if not os.path.exists(input_file):
        logger.error(f"输入文件不存在: {input_file}")
        return
    
    logger.info(f"开始处理文件: {input_file}")
    
    df = pd.read_csv(input_file)
    logger.info(f"原始数据: {len(df)} 条")
    
    preprocessor = DataPreprocessor(min_length=10, max_length=500)
    
    processed_df = preprocessor.process_pipeline(df, text_column='content')
    
    preprocessor.save_processed_data(processed_df, output_file)
    
    logger.info("数据处理完成！")


if __name__ == '__main__':
    main()
