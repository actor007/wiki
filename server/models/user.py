"""
用户模型 - 封装用户相关的数据库操作
包括用户查询、创建、更新、认证等功能
"""
import hashlib
import logging
from models.db_connection import DBContext

logger = logging.getLogger(__name__)


class UserModel:
    """用户模型类，提供用户CRUD操作的静态方法"""

    @staticmethod
    def md5_encrypt(password: str) -> str:
        """
        对密码进行MD5加密

        Args:
            password: 原始密码

        Returns:
            str: MD5加密后的32位小写字符串
        """
        return hashlib.md5(password.encode('utf-8')).hexdigest()

    @staticmethod
    def authenticate(username: str, password: str) -> dict or None:
        """
        用户认证：验证用户名和密码

        Args:
            username: 用户名
            password: 原始密码（会自动MD5加密后比对）

        Returns:
            dict or None: 认证成功返回用户信息字典，失败返回None
        """
        password_md5 = UserModel.md5_encrypt(password)
        try:
            with DBContext() as cursor:
                sql = """
                    SELECT id, username, role, real_name, department, email, phone, avatar_url, status
                    FROM tb_user
                    WHERE username = %s AND password_md5 = %s AND status = 1
                """
                cursor.execute(sql, (username, password_md5))
                user = cursor.fetchone()
                if user:
                    logger.info(f"用户 {username} 认证成功")
                else:
                    logger.warning(f"用户 {username} 认证失败")
                return user
        except Exception as e:
            logger.error(f"用户认证异常: {e}")
            return None

    @staticmethod
    def get_by_id(user_id: int) -> dict or None:
        """
        根据ID获取用户信息

        Args:
            user_id: 用户ID

        Returns:
            dict or None: 用户信息字典
        """
        try:
            with DBContext() as cursor:
                sql = """
                    SELECT id, username, role, real_name, department, email, phone, avatar_url, status, created_at
                    FROM tb_user WHERE id = %s
                """
                cursor.execute(sql, (user_id,))
                return cursor.fetchone()
        except Exception as e:
            logger.error(f"获取用户信息失败: {e}")
            return None

    @staticmethod
    def get_all_users(page: int = 1, page_size: int = 20) -> tuple:
        """
        分页获取所有用户列表

        Args:
            page: 页码，从1开始
            page_size: 每页数量

        Returns:
            tuple: (用户列表, 总数量)
        """
        try:
            with DBContext() as cursor:
                # 查询总数
                cursor.execute("SELECT COUNT(*) as total FROM tb_user")
                total = cursor.fetchone()['total']
                # 分页查询
                offset = (page - 1) * page_size
                sql = """
                    SELECT id, username, role, real_name, department, email, phone, status, created_at
                    FROM tb_user
                    ORDER BY id ASC
                    LIMIT %s OFFSET %s
                """
                cursor.execute(sql, (page_size, offset))
                users = cursor.fetchall()
                return users, total
        except Exception as e:
            logger.error(f"获取用户列表失败: {e}")
            return [], 0

    @staticmethod
    def create_user(username: str, password: str, role: str = 'user',
                    real_name: str = '', department: str = '') -> int or None:
        """
        创建新用户

        Args:
            username: 用户名
            password: 原始密码（自动MD5加密）
            role: 角色，admin或user
            real_name: 真实姓名
            department: 部门

        Returns:
            int or None: 成功返回新用户ID，失败返回None
        """
        password_md5 = UserModel.md5_encrypt(password)
        try:
            with DBContext() as cursor:
                sql = """
                    INSERT INTO tb_user (username, password_md5, role, real_name, department)
                    VALUES (%s, %s, %s, %s, %s)
                """
                cursor.execute(sql, (username, password_md5, role, real_name, department))
                new_id = cursor.lastrowid
                logger.info(f"创建用户成功: {username}, ID={new_id}")
                return new_id
        except Exception as e:
            logger.error(f"创建用户失败: {e}")
            return None

    @staticmethod
    def update_user(user_id: int, **kwargs) -> bool:
        """
        更新用户信息

        Args:
            user_id: 用户ID
            **kwargs: 需要更新的字段，如 real_name, department, status, role等
                      如果包含password字段，会自动MD5加密

        Returns:
            bool: 是否更新成功
        """
        if not kwargs:
            return False
        # 如果更新密码，先加密
        if 'password' in kwargs:
            kwargs['password_md5'] = UserModel.md5_encrypt(kwargs.pop('password'))
        try:
            with DBContext() as cursor:
                set_clause = ', '.join([f"{k} = %s" for k in kwargs.keys()])
                values = list(kwargs.values()) + [user_id]
                sql = f"UPDATE tb_user SET {set_clause} WHERE id = %s"
                cursor.execute(sql, values)
                logger.info(f"更新用户 ID={user_id} 成功，更新字段: {list(kwargs.keys())}")
                return True
        except Exception as e:
            logger.error(f"更新用户失败: {e}")
            return False

    @staticmethod
    def get_user_count_by_role() -> list:
        """
        按角色统计用户数量（用于管理后台图表）

        Returns:
            list: [{'role': 'admin', 'count': 2}, ...]
        """
        try:
            with DBContext() as cursor:
                sql = "SELECT role, COUNT(*) as count FROM tb_user WHERE status = 1 GROUP BY role"
                cursor.execute(sql)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"按角色统计用户失败: {e}")
            return []

    @staticmethod
    def get_user_count_by_department() -> list:
        """
        按部门统计用户数量（用于管理后台图表）

        Returns:
            list: [{'department': '研发部', 'count': 5}, ...]
        """
        try:
            with DBContext() as cursor:
                sql = """
                    SELECT department, COUNT(*) as count
                    FROM tb_user
                    WHERE status = 1 AND department != ''
                    GROUP BY department
                    ORDER BY count DESC
                """
                cursor.execute(sql)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"按部门统计用户失败: {e}")
            return []
