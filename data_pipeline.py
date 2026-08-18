import os
import sys
import argparse
import logging
from datetime import datetime

from data_crawler import ZhihuCommentCrawler
from data_preprocessor import DataPreprocessor
import data_config as config

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DataPipeline:
    """数据处理流水线"""
    
    def __init__(self):
        self.crawler = ZhihuCommentCrawler(headers=config.CRAWLER_CONFIG['headers'])
        self.preprocessor = DataPreprocessor(
            min_length=config.PREPROCESSOR_CONFIG['min_length'],
            max_length=config.PREPROCESSOR_CONFIG['max_length']
        )
    
    def crawl_data(self, question_ids: list, output_file: str = None) -> str:
        """
        采集数据
        
        Args:
            question_ids: 问题ID列表
            output_file: 输出文件名
            
        Returns:
            输出文件路径
        """
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = os.path.join(config.DATA_ROOT, f'raw_comments_{timestamp}.csv')
        
        logger.info(f"开始采集数据，问题ID: {question_ids}")
        
        total_comments = self.crawler.crawl_by_question_ids(question_ids, output_file)
        
        logger.info(f"数据采集完成，共采集 {total_comments} 条评论")
        
        return output_file
    
    def preprocess_data(self, input_file: str, output_file: str = None) -> str:
        """
        预处理数据
        
        Args:
            input_file: 输入文件路径
            output_file: 输出文件路径
            
        Returns:
            输出文件路径
        """
        if not output_file:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = os.path.join(config.DATA_ROOT, f'processed_comments_{timestamp}.csv')
        
        logger.info(f"开始预处理数据，输入文件: {input_file}")
        
        import pandas as pd
        df = pd.read_csv(input_file)
        logger.info(f"原始数据: {len(df)} 条")
        
        processed_df = self.preprocessor.process_pipeline(df, text_column='content')
        
        self.preprocessor.save_processed_data(processed_df, output_file)
        
        logger.info(f"数据预处理完成，输出文件: {output_file}")
        
        return output_file
    
    def split_dataset(self, input_file: str, output_dir: str = None) -> dict:
        """
        划分数据集
        
        Args:
            input_file: 输入文件路径
            output_dir: 输出目录
            
        Returns:
            数据集文件路径字典
        """
        if not output_dir:
            output_dir = config.DATA_ROOT
        
        logger.info(f"开始划分数据集，输入文件: {input_file}")
        
        import pandas as pd
        df = pd.read_csv(input_file)
        
        train_df, val_df, test_df = self.preprocessor.split_dataset(
            df,
            test_size=config.PREPROCESSOR_CONFIG['test_size'],
            val_size=config.PREPROCESSOR_CONFIG['val_size'],
            random_state=config.PREPROCESSOR_CONFIG['random_state']
        )
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        train_file = os.path.join(output_dir, f'train_{timestamp}.csv')
        val_file = os.path.join(output_dir, f'val_{timestamp}.csv')
        test_file = os.path.join(output_dir, f'test_{timestamp}.csv')
        
        self.preprocessor.save_processed_data(train_df, train_file)
        self.preprocessor.save_processed_data(val_df, val_file)
        self.preprocessor.save_processed_data(test_df, test_file)
        
        logger.info(f"数据集划分完成 - 训练集: {train_file}, 验证集: {val_file}, 测试集: {test_file}")
        
        return {
            'train': train_file,
            'val': val_file,
            'test': test_file
        }
    
    def full_pipeline(self, question_ids: list, output_dir: str = None) -> dict:
        """
        完整的数据处理流水线
        
        Args:
            question_ids: 问题ID列表
            output_dir: 输出目录
            
        Returns:
            处理结果字典
        """
        if not output_dir:
            output_dir = config.DATA_ROOT
        
        logger.info("开始完整的数据处理流水线")
        
        raw_file = self.crawl_data(question_ids)
        processed_file = self.preprocess_data(raw_file)
        dataset_files = self.split_dataset(processed_file, output_dir)
        
        result = {
            'raw_file': raw_file,
            'processed_file': processed_file,
            'datasets': dataset_files
        }
        
        logger.info("完整数据处理流水线执行完成")
        
        return result


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='数据处理流水线')
    parser.add_argument('--mode', type=str, choices=['crawl', 'preprocess', 'split', 'full'], 
                       default='full', help='处理模式')
    parser.add_argument('--question-ids', type=str, nargs='+', 
                       default=['19550225', '20273027', '21153660'], 
                       help='知乎问题ID列表')
    parser.add_argument('--input-file', type=str, help='输入文件路径')
    parser.add_argument('--output-dir', type=str, help='输出目录')
    
    args = parser.parse_args()
    
    pipeline = DataPipeline()
    
    if args.mode == 'crawl':
        output_file = pipeline.crawl_data(args.question_ids)
        print(f"数据采集完成: {output_file}")
    
    elif args.mode == 'preprocess':
        if not args.input_file:
            print("错误: 预处理模式需要指定输入文件")
            sys.exit(1)
        output_file = pipeline.preprocess_data(args.input_file)
        print(f"数据预处理完成: {output_file}")
    
    elif args.mode == 'split':
        if not args.input_file:
            print("错误: 数据集划分模式需要指定输入文件")
            sys.exit(1)
        dataset_files = pipeline.split_dataset(args.input_file, args.output_dir)
        print(f"数据集划分完成: {dataset_files}")
    
    elif args.mode == 'full':
        result = pipeline.full_pipeline(args.question_ids, args.output_dir)
        print(f"完整流水线执行完成:")
        print(f"  原始数据: {result['raw_file']}")
        print(f"  处理数据: {result['processed_file']}")
        print(f"  数据集: {result['datasets']}")


if __name__ == '__main__':
    main()