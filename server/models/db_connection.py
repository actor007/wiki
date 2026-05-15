"""
数据库连接管理模块
提供MySQL数据库连接的获取、释放和上下文管理
"""
import pymysql
import logging
from config import Config

logger = logging.getLogger(__name__)


def get_db_connection():
    """
    获取MySQL数据库连接
    使用PyMySQL连接池方式，每次调用返回一个新连接

    Returns:
        pymysql.Connection: 数据库连接对象
    """
    try:
        conn = pymysql.connect(
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            charset=Config.MYSQL_CHARSET,
            cursorclass=pymysql.cursors.DictCursor,  # 返回字典格式结果
            autocommit=False
        )
        logger.debug(f"数据库连接成功: {Config.MYSQL_HOST}:{Config.MYSQL_PORT}/{Config.MYSQL_DATABASE}")
        return conn
    except Exception as e:
        logger.error(f"数据库连接失败: {e}")
        raise


def close_db_connection(conn):
    """
    关闭数据库连接

    Args:
        conn: 数据库连接对象
    """
    if conn:
        try:
            conn.close()
            logger.debug("数据库连接已关闭")
        except Exception as e:
            logger.warning(f"关闭数据库连接时出错: {e}")


class DBContext:
    """
    数据库上下文管理器
    使用 with 语句自动管理连接的获取和释放
    用法:
        with DBContext() as cursor:
            cursor.execute(sql)
    """

    def __init__(self):
        self.conn = None
        self.cursor = None

    def __enter__(self):
        """进入上下文时获取连接和游标"""
        self.conn = get_db_connection()
        self.cursor = self.conn.cursor()
        return self.cursor

    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出上下文时提交或回滚，并关闭连接"""
        if exc_type is None:
            self.conn.commit()
        else:
            self.conn.rollback()
            logger.error(f"数据库操作异常，已回滚: {exc_val}")
        if self.cursor:
            self.cursor.close()
        close_db_connection(self.conn)
        return False  # 不吞没异常
