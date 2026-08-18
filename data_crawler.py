import requests
import time
import random
import json
import csv
import os
from datetime import datetime
from typing import List, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ZhihuCommentCrawler:
    """知乎评论数据采集器"""
    
    def __init__(self, headers: Optional[Dict] = None):
        self.base_url = "https://www.zhihu.com/api/v4"
        self.session = requests.Session()
        
        if headers:
            self.session.headers.update(headers)
        else:
            self.session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
                'Referer': 'https://www.zhihu.com/',
            })
    
    def get_question_comments(self, question_id: str, limit: int = 100, offset: int = 0) -> List[Dict]:
        """
        获取问题下的评论
        
        Args:
            question_id: 问题ID
            limit: 每次获取的评论数量
            offset: 偏移量
            
        Returns:
            评论列表
        """
        comments = []
        url = f"{self.base_url}/questions/{question_id}/answers"
        
        params = {
            'limit': limit,
            'offset': offset,
            'include': 'data[*].content,voteup_count,author,created_time'
        }
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if 'data' in data:
                for item in data['data']:
                    comment = {
                        'content': self._clean_content(item.get('content', '')),
                        'voteup_count': item.get('voteup_count', 0),
                        'author': item.get('author', {}).get('name', '匿名用户'),
                        'created_time': datetime.fromtimestamp(item.get('created_time', 0)).strftime('%Y-%m-%d %H:%M:%S'),
                        'question_id': question_id,
                        'source': 'zhihu'
                    }
                    comments.append(comment)
                    
            logger.info(f"从问题 {question_id} 获取了 {len(comments)} 条评论")
            time.sleep(random.uniform(1, 3))
            
        except Exception as e:
            logger.error(f"获取问题 {question_id} 的评论失败: {e}")
        
        return comments
    
    def get_answer_comments(self, answer_id: str, limit: int = 20) -> List[Dict]:
        """
        获取回答下的评论
        
        Args:
            answer_id: 回答ID
            limit: 评论数量限制
            
        Returns:
            评论列表
        """
        comments = []
        url = f"{self.base_url}/answers/{answer_id}/comments"
        
        params = {
            'limit': limit,
            'order': 'normal',
            'status': 'open'
        }
        
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if 'data' in data:
                for item in data['data']:
                    comment = {
                        'content': self._clean_content(item.get('content', '')),
                        'voteup_count': item.get('voteup_count', 0),
                        'author': item.get('author', {}).get('name', '匿名用户'),
                        'created_time': datetime.fromtimestamp(item.get('created', 0)).strftime('%Y-%m-%d %H:%M:%S'),
                        'answer_id': answer_id,
                        'source': 'zhihu'
                    }
                    comments.append(comment)
                    
            logger.info(f"从回答 {answer_id} 获取了 {len(comments)} 条评论")
            time.sleep(random.uniform(1, 2))
            
        except Exception as e:
            logger.error(f"获取回答 {answer_id} 的评论失败: {e}")
        
        return comments
    
    def _clean_content(self, content: str) -> str:
        """
        清理评论内容
        
        Args:
            content: 原始内容
            
        Returns:
            清理后的内容
        """
        if not content:
            return ""
        
        import re
        
        content = re.sub(r'<[^>]+>', '', content)
        content = re.sub(r'&nbsp;', ' ', content)
        content = re.sub(r'&lt;', '<', content)
        content = re.sub(r'&gt;', '>', content)
        content = re.sub(r'&amp;', '&', content)
        content = re.sub(r'\s+', ' ', content)
        content = content.strip()
        
        return content
    
    def save_to_csv(self, comments: List[Dict], filename: str):
        """
        保存评论到CSV文件
        
        Args:
            comments: 评论列表
            filename: 文件名
        """
        if not comments:
            logger.warning("没有评论需要保存")
            return
        
        os.makedirs(os.path.dirname(filename) if os.path.dirname(filename) else '.', exist_ok=True)
        
        fieldnames = ['content', 'voteup_count', 'author', 'created_time', 'question_id', 'answer_id', 'source']
        
        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(comments)
        
        logger.info(f"已保存 {len(comments)} 条评论到 {filename}")
    
    def crawl_by_question_ids(self, question_ids: List[str], output_file: str = 'zhihu_comments.csv'):
        """
        根据问题ID列表批量采集评论
        
        Args:
            question_ids: 问题ID列表
            output_file: 输出文件名
            
        Returns:
            采集的评论总数
        """
        all_comments = []
        
        for question_id in question_ids:
            logger.info(f"正在采集问题 {question_id} 的评论...")
            comments = self.get_question_comments(question_id)
            all_comments.extend(comments)
        
        if all_comments:
            self.save_to_csv(all_comments, output_file)
        
        return len(all_comments)


def main():
    """主函数 - 示例用法"""
    
    crawler = ZhihuCommentCrawler()
    
    question_ids = [
        '19550225',
        '20273027',
        '21153660',
    ]
    
    output_file = os.path.join('media', f'zhihu_comments_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
    
    total_comments = crawler.crawl_by_question_ids(question_ids, output_file)
    
    logger.info(f"数据采集完成，共采集 {total_comments} 条评论")


if __name__ == '__main__':
    main()