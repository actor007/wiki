"""
RAG企业内部知识库问答Agent系统 - 配置文件
包含数据库、阿里千问API、Chroma向量库等所有配置项
"""
import os
from dotenv import load_dotenv

# 自动查找当前目录或其父目录中的 .env 文件并加载
load_dotenv()

class Config:
    """全局配置类，所有配置项集中管理"""

    # ==================== Flask 基础配置 ====================
    JWT_EXPIRATION_HOURS = os.environ.get('JWT_EXPIRATION_HOURS', 7200)
    SECRET_KEY = os.environ.get('SECRET_KEY', 'enterprise-qa-secret-key-2024')
    DEBUG = os.environ.get('DEBUG', 'True').lower() == 'true'
    HOST = os.environ.get('HOST', '0.0.0.0')  # Flask服务绑定地址
    PORT = int(os.environ.get('PORT', 5000))  # Flask服务端口
    JSON_AS_ASCII = False  # 支持中文JSON输出

    # ==================== MySQL 数据库配置 ====================
    MYSQL_HOST = os.environ.get('MYSQL_HOST', '127.0.0.1')
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT', 3306))
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '123456')
    MYSQL_DATABASE = os.environ.get('MYSQL_DATABASE', 'db_wiki')
    MYSQL_CHARSET = 'utf8mb4'

    # ==================== 阿里千问大模型配置（DashScope） ====================
    # 请替换为您自己的DashScope API Key
    DASHSCOPE_API_KEY = os.environ.get('DASHSCOPE_API_KEY', 'Your DASHSCOPE_API_KEY')
    # 千问大模型名称
    LLM_MODEL_NAME = os.environ.get('LLM_MODEL_NAME', 'qwen-plus')
    # 嵌入模型名称
    EMBEDDING_MODEL_NAME = os.environ.get('EMBEDDING_MODEL_NAME', 'text-embedding-v2')

    # ==================== Chroma 向量数据库配置 ====================
    CHROMA_PERSIST_DIR = os.environ.get('CHROMA_PERSIST_DIR', './chroma_db')
    CHROMA_COLLECTION_NAME = os.environ.get('CHROMA_COLLECTION_NAME', 'enterprise_knowledge')

    # ==================== RAG 检索配置 ====================
    RETRIEVAL_TOP_K = int(os.environ.get('RETRIEVAL_TOP_K', 3))  # 检索返回的相关文档块数量
    CHUNK_SIZE = int(os.environ.get('CHUNK_SIZE', 500))  # 文档分块大小（字符数）
    CHUNK_OVERLAP = int(os.environ.get('CHUNK_OVERLAP', 50))  # 分块重叠大小

    # ==================== LLM 生成配置 ====================
    LLM_TEMPERATURE = float(os.environ.get('LLM_TEMPERATURE', 0.7))  # 生成温度，控制随机性
    LLM_MAX_TOKENS = int(os.environ.get('LLM_MAX_TOKENS', 2000))  # 单次生成最大Token数

    # ==================== 日志配置 ====================
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'DEBUG')
    LOG_FORMAT = '%(asctime)s [%(levelname)s] %(name)s - %(message)s'

