# 数据采集和预处理模块使用说明

## 模块概述

本项目包含完整的数据采集和预处理模块，用于知乎评论质量评估系统的数据处理。

### 模块组成

1. **data_crawler.py** - 知乎评论数据采集器
2. **data_preprocessor.py** - 数据预处理器  
3. **data_config.py** - 配置文件
4. **data_pipeline.py** - 完整的数据处理流水线

## 安装依赖

```bash
pip install requests pandas numpy jieba scikit-learn
```

## 使用方法

### 1. 数据采集

**单独使用数据采集器**：

```python
from data_crawler import ZhihuCommentCrawler

crawler = ZhihuCommentCrawler()

question_ids = ['19550225', '20273027', '21153660']
output_file = 'media/zhihu_comments.csv'

total_comments = crawler.crawl_by_question_ids(question_ids, output_file)
print(f"采集了 {total_comments} 条评论")
```

**命令行使用**：

```bash
python data_pipeline.py --mode crawl --question-ids 19550225 20273027 21153660
```

### 2. 数据预处理

**单独使用数据预处理器**：

```python
from data_preprocessor import DataPreprocessor
import pandas as pd

preprocessor = DataPreprocessor(min_length=10, max_length=500)

df = pd.read_csv('media/zhihu_comments.csv')
processed_df = preprocessor.process_pipeline(df, text_column='content')

preprocessor.save_processed_data(processed_df, 'media/processed_comments.csv')
```

**命令行使用**：

```bash
python data_pipeline.py --mode preprocess --input-file media/zhihu_comments.csv
```

### 3. 数据集划分

**划分训练集、验证集、测试集**：

```python
from data_preprocessor import DataPreprocessor
import pandas as pd

preprocessor = DataPreprocessor()

df = pd.read_csv('media/processed_comments.csv')
train_df, val_df, test_df = preprocessor.split_dataset(df)

print(f"训练集: {len(train_df)} 条")
print(f"验证集: {len(val_df)} 条")
print(f"测试集: {len(test_df)} 条")
```

**命令行使用**：

```bash
python data_pipeline.py --mode split --input-file media/processed_comments.csv
```

### 4. 完整流水线

**执行完整的数据处理流程**：

```python
from data_pipeline import DataPipeline

pipeline = DataPipeline()

question_ids = ['19550225', '20273027', '21153660']
result = pipeline.full_pipeline(question_ids)

print(f"原始数据: {result['raw_file']}")
print(f"处理数据: {result['processed_file']}")
print(f"数据集: {result['datasets']}")
```

**命令行使用**：

```bash
python data_pipeline.py --mode full --question-ids 19550225 20273027 21153660
```

## 功能特性

### 数据采集器功能

- 支持从知乎问题下采集评论
- 支持从知乎回答下采集评论
- 自动清理HTML标签和特殊字符
- 支持批量采集
- 自动延迟，避免被封禁
- 保存为CSV格式

### 数据预处理器功能

- 文本清理（去除HTML标签、URL、特殊字符）
- 去除重复数据
- 长度过滤（最小长度、最大长度）
- 移除空值和无效数据
- 文本标准化
- 添加文本特征（字符数、词数、句子数等）
- 数据集平衡（欠采样、过采样）
- 数据集划分（训练集、验证集、测试集）

## 配置说明

在 `data_config.py` 中可以配置以下参数：

### 爬虫配置

```python
CRAWLER_CONFIG = {
    'headers': {...},      # 请求头
    'request_timeout': 10,  # 请求超时时间
    'retry_times': 3,      # 重试次数
    'delay_range': (1, 3), # 延迟范围（秒）
}
```

### 预处理配置

```python
PREPROCESSOR_CONFIG = {
    'min_length': 10,      # 最小文本长度
    'max_length': 500,     # 最大文本长度
    'test_size': 0.2,      # 测试集比例
    'val_size': 0.1,       # 验证集比例
    'random_state': 42,    # 随机种子
    'balance_method': 'undersample',  # 平衡方法
}
```

## 输出文件格式

### 原始数据文件

包含以下字段：
- `content`: 评论内容
- `voteup_count`: 点赞数
- `author`: 作者
- `created_time`: 创建时间
- `question_id`: 问题ID
- `source`: 数据来源

### 处理后数据文件

包含原始字段，额外添加：
- `char_count`: 字符数
- `word_count`: 词数
- `sentence_count`: 句子数
- `avg_word_length`: 平均词长

## 注意事项

1. **爬虫使用**：请遵守知乎的使用条款，合理控制爬取频率
2. **数据隐私**：采集的数据仅用于学术研究，不得用于商业用途
3. **存储空间**：大量数据采集需要足够的存储空间
4. **网络环境**：确保网络连接稳定，避免爬取中断

## 常见问题

### 1. 爬虫无法访问知乎

- 检查网络连接
- 更换User-Agent
- 增加请求延迟时间

### 2. 数据预处理失败

- 检查输入文件格式是否正确
- 确认文件编码为UTF-8
- 检查是否有必要的列

### 3. 内存不足

- 减少单次处理的数据量
- 分批处理数据
- 增加系统内存

## 扩展功能

可以根据需要扩展以下功能：

1. 支持更多数据源（微博、豆瓣等）
2. 添加更多文本特征
3. 支持分布式爬取
4. 添加数据标注功能
5. 支持实时数据更新

## 技术支持

如有问题，请查看日志文件 `data_processing.log` 获取详细错误信息。