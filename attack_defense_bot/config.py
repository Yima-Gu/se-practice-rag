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

# 数据库相似度度量方式（Milvus metric type），默认使用 cosine
DB_METRIC_TYPE = os.getenv("DB_METRIC_TYPE", "cosine")

# 可选：为前端展示增加数据库标签
DB_LABEL = os.getenv("DB_LABEL", DB_NAME)

# 备用数据库（例如共享 common_dataset）配置
FALLBACK_DB_NAME = os.getenv("FALLBACK_DB_NAME")
FALLBACK_DB_TOKEN = os.getenv("FALLBACK_DB_TOKEN", os.getenv("PUBLIC_DB_TOKEN", "token_common"))
FALLBACK_DB_METRIC_TYPE = os.getenv("FALLBACK_DB_METRIC_TYPE", os.getenv("PUBLIC_DB_METRIC_TYPE", DB_METRIC_TYPE))
FALLBACK_DB_LABEL = os.getenv("FALLBACK_DB_LABEL", FALLBACK_DB_NAME if os.getenv("FALLBACK_DB_NAME") else None)

USER_NAME = os.getenv("USER_NAME", "testuser")

# 查询重写相似度阈值：当原始问题和重写后的相似度低于该阈值时，认为重写有效
# 值在 0.0 - 1.0 之间，默认 0.8
QUERY_REWRITE_SIMILARITY_THRESHOLD = float(os.getenv("QUERY_REWRITE_SIMILARITY_THRESHOLD", "0.8"))
QUERY_REWRITE_SUGGESTION_MIN_CONTEXT_SIMILARITY = float(os.getenv("QUERY_REWRITE_SUGGESTION_MIN_CONTEXT_SIMILARITY", "0.15"))