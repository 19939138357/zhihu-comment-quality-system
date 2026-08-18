import os
import logging
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
DATA_ROOT = os.path.join(MEDIA_ROOT, 'data')
RESULTS_ROOT = os.path.join(MEDIA_ROOT, 'results')

os.makedirs(DATA_ROOT, exist_ok=True)
os.makedirs(RESULTS_ROOT, exist_ok=True)

CRAWLER_CONFIG = {
    'headers': {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Referer': 'https://www.zhihu.com/',
    },
    'request_timeout': 10,
    'retry_times': 3,
    'delay_range': (1, 3),
}

PREPROCESSOR_CONFIG = {
    'min_length': 10,
    'max_length': 500,
    'test_size': 0.2,
    'val_size': 0.1,
    'random_state': 42,
    'balance_method': 'undersample',
}

DATASET_CONFIG = {
    'train_file': 'train.csv',
    'val_file': 'val.csv',
    'test_file': 'test.csv',
    'raw_file': 'raw_comments.csv',
    'processed_file': 'processed_comments.csv',
}

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(BASE_DIR, 'data_processing.log')),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)