# 知乎评论质量评估系统

一个基于 Django 与 BERT 的中文评论质量分析平台，是我的毕业设计项目。系统支持单条评论评估、CSV/Excel 批量处理、结果导出、统计可视化，并包含用户认证与角色管理功能。

## 项目特点

- 基于 BERT 的中文评论二分类与置信度输出
- 单条评论在线评估与批量文件处理
- Plotly 数据可视化与历史结果分析
- Django 用户注册、登录、管理员和普通用户角色
- 数据采集、清洗、平衡、训练集划分与模型训练脚本
- 完整的系统设计文档和毕业设计说明书

## 技术栈

- Python 3.10+
- Django 4.2
- PyTorch / Transformers
- pandas / NumPy / scikit-learn / jieba
- Plotly
- SQLite（开发环境）

## 仓库结构

```text
accounts/                  用户认证与角色管理
comment_quality/           评论评估、批量任务与可视化
zhihu_quality_system/      Django 项目配置
data_crawler.py            数据采集
data_preprocessor.py       数据清洗与预处理
data_pipeline.py           数处理流水线
train_model.py             模型训练入口
SYSTEM_DESIGN.md           系统设计文档
DATA_PROCESSING_README.md  数据处理说明
```

## 本地运行

1. 创建虚拟环境并安装依赖：

   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. 设置环境变量。可参考 `.env.example`，至少在非本地环境中替换 `DJANGO_SECRET_KEY` 并关闭调试模式。

3. 准备训练好的模型文件：

   ```text
   trained_models/best_model_2class_*.pth
   ```

4. 初始化数据库并启动：

   ```bash
   python manage.py migrate
   python manage.py runserver
   ```

5. 访问 `http://127.0.0.1:8000/`。

## 模型与数据说明

原始训练权重约 390 MB，超过 GitHub 普通 Git 单文件限制，因此未放入代码仓库。原始训练数据、批量预测结果、本地 SQLite 数据库和用户上传文件也未公开，以避免泄露运行数据。

如需完整复现预测效果，请将与当前网络结构匹配的权重放入 `trained_models/` 目录。`BERT_MODEL_PATH` 可指向本地基础模型目录，也可使用 Hugging Face 模型 ID。

## 文档

- [系统设计文档](SYSTEM_DESIGN.md)
- [数据采集与预处理说明](DATA_PROCESSING_README.md)
- `知乎评论质量评估系统说明书.docx`

## 仓库边界

这是毕业设计的代码展示版。仓库不包含虚拟环境、IDE 配置、密钥、运行数据、数据库、大模型权重和批处理结果。
