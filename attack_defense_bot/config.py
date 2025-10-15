# config.py
import os
from dotenv import load_dotenv

# 在文件的最开始调用这个函数
# 它会自动查找并加载项目根目录下的 .env 文件
load_dotenv()

# --- 后续代码保持不变 ---
# os.getenv 会优先读取刚刚加载到环境中的变量
# 如果找不到，则使用后面的默认值

# DART平台的API基础URL
BASE_URL = os.getenv("BASE_URL", "http://default-api-url.com/api")

# 你的个人认证令牌（未设置时默认使用共享只读 token）
TOKEN = os.getenv("TOKEN", "token_common")

# 默认数据库名称，可通过环境变量覆盖
DB_NAME = os.getenv("DB_NAME", "common_dataset")

# 数据库操作的 token，默认沿用大模型 token，可单独指定共享库 token
DB_TOKEN = os.getenv("DB_TOKEN", TOKEN)

USER_NAME = os.getenv("USER_NAME", "testuser")