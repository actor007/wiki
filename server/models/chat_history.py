"""
对话历史模型 - 封装对话记录和系统日志相关的数据库操作
包括对话保存、查询、统计等功能
"""
import json
import logging
from datetime import datetime, timedelta
from models.db_connection import DBContext

logger = logging.getLogger(__name__)


class ChatHistoryModel:
    """对话历史模型类，管理问答对话记录"""

    @staticmethod
    def save_chat(user_id: int, question: str, answer: str,
                  session_id: str = '', sources: list = None) -> int or None:
        """
        保存对话记录到数据库

        Args:
            user_id: 用户ID
            question: 用户提问内容
            answer: AI回答内容
            session_id: 会话ID（用于多轮对话关联）
            sources: 参考文档来源列表

        Returns:
            int or None: 成功返回记录ID，失败返回None
        """
        try:
            with DBContext() as cursor:
                sources_json = json.dumps(sources, ensure_ascii=False) if sources else None
                sql = """
                    INSERT INTO tb_chat_history (user_id, session_id, question, answer, sources)
                    VALUES (%s, %s, %s, %s, %s)
                """
                cursor.execute(sql, (user_id, session_id, question, answer, sources_json))
                chat_id = cursor.lastrowid
                logger.debug(f"对话记录保存成功, ID={chat_id}, 用户ID={user_id}")
                return chat_id
        except Exception as e:
            logger.error(f"保存对话记录失败: {e}")
            return None

    @staticmethod
    def get_history_by_user(user_id: int, page: int = 1,
                            page_size: int = 20) -> tuple:
        """
        分页获取指定用户的对话历史

        Args:
            user_id: 用户ID
            page: 页码
            page_size: 每页数量

        Returns:
            tuple: (对话记录列表, 总数量)
        """
        try:
            with DBContext() as cursor:
                # 查询总数
                cursor.execute(
                    "SELECT COUNT(*) as total FROM tb_chat_history WHERE user_id = %s",
                    (user_id,)
                )
                total = cursor.fetchone()['total']
                # 分页查询
                offset = (page - 1) * page_size
                sql = """
                    SELECT id, user_id, session_id, question, answer, sources, feedback, created_at
                    FROM tb_chat_history
                    WHERE user_id = %s
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                """
                cursor.execute(sql, (user_id, page_size, offset))
                chats = cursor.fetchall()
                # 将JSON字符串解析为对象
                for chat in chats:
                    if chat.get('sources') and isinstance(chat['sources'], str):
                        try:
                            chat['sources'] = json.loads(chat['sources'])
                        except json.JSONDecodeError:
                            chat['sources'] = []
                return chats, total
        except Exception as e:
            logger.error(f"获取对话历史失败: {e}")
            return [], 0

    @staticmethod
    def get_all_history(page: int = 1, page_size: int = 20,
                        user_id: int = None) -> tuple:
        """
        分页获取所有用户的对话历史（管理员视图）

        Args:
            page: 页码
            page_size: 每页数量
            user_id: 可选，按用户ID筛选

        Returns:
            tuple: (对话记录列表, 总数量)
        """
        try:
            with DBContext() as cursor:
                params = []
                conditions = []
                if user_id:
                    conditions.append("ch.user_id = %s")
                    params.append(user_id)
                where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
                # 查询总数
                count_sql = f"SELECT COUNT(*) as total FROM tb_chat_history ch {where_clause}"
                cursor.execute(count_sql, params)
                total = cursor.fetchone()['total']
                # 分页查询
                offset = (page - 1) * page_size
                sql = f"""
                    SELECT ch.id, ch.user_id, ch.session_id, ch.question, ch.answer,
                           ch.sources, ch.feedback, ch.created_at, u.username, u.real_name
                    FROM tb_chat_history ch
                    LEFT JOIN tb_user u ON ch.user_id = u.id
                    {where_clause}
                    ORDER BY ch.created_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([page_size, offset])
                cursor.execute(sql, params)
                chats = cursor.fetchall()
                for chat in chats:
                    if chat.get('sources') and isinstance(chat['sources'], str):
                        try:
                            chat['sources'] = json.loads(chat['sources'])
                        except json.JSONDecodeError:
                            chat['sources'] = []
                return chats, total
        except Exception as e:
            logger.error(f"获取所有对话历史失败: {e}")
            return [], 0

    @staticmethod
    def update_feedback(chat_id: int, feedback: int) -> bool:
        """
        更新用户反馈

        Args:
            chat_id: 对话记录ID
            feedback: 反馈值，1表示有用，0表示无用

        Returns:
            bool: 是否更新成功
        """
        try:
            with DBContext() as cursor:
                sql = "UPDATE tb_chat_history SET feedback = %s WHERE id = %s"
                cursor.execute(sql, (feedback, chat_id))
                return True
        except Exception as e:
            logger.error(f"更新反馈失败: {e}")
            return False

    @staticmethod
    def get_daily_qa_count(days: int = 7) -> list:
        """
        统计最近N天每天的问答数量（用于管理后台图表）

        Args:
            days: 统计天数

        Returns:
            list: [{'date': '2024-01-01', 'count': 15}, ...]
        """
        try:
            with DBContext() as cursor:
                sql = """
                    SELECT DATE(created_at) as date, COUNT(*) as count
                    FROM tb_chat_history
                    WHERE created_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
                    GROUP BY DATE(created_at)
                    ORDER BY date ASC
                """
                cursor.execute(sql, (days,))
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"统计每日问答量失败: {e}")
            return []

    @staticmethod
    def get_total_qa_count() -> int:
        """
        获取总问答次数

        Returns:
            int: 总问答次数
        """
        try:
            with DBContext() as cursor:
                cursor.execute("SELECT COUNT(*) as total FROM tb_chat_history")
                result = cursor.fetchone()
                return result['total'] if result else 0
        except Exception as e:
            logger.error(f"获取总问答次数失败: {e}")
            return 0


class SystemLogModel:
    """系统操作日志模型类"""

    @staticmethod
    def create_log(user_id: int or None, action: str,
                   detail: str = '', ip_address: str = '') -> int or None:
        """
        创建系统操作日志

        Args:
            user_id: 操作用户ID（可为None）
            action: 操作类型（login, logout, upload, delete, query等）
            detail: 操作详情
            ip_address: 操作IP地址

        Returns:
            int or None: 成功返回日志ID
        """
        try:
            with DBContext() as cursor:
                sql = """
                    INSERT INTO tb_system_log (user_id, action, detail, ip_address)
                    VALUES (%s, %s, %s, %s)
                """
                cursor.execute(sql, (user_id, action, detail, ip_address))
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"创建系统日志失败: {e}")
            return None

    @staticmethod
    def get_recent_logs(page: int = 1, page_size: int = 50) -> tuple:
        """
        分页获取最近的系统操作日志

        Args:
            page: 页码
            page_size: 每页数量

        Returns:
            tuple: (日志列表, 总数量)
        """
        try:
            with DBContext() as cursor:
                cursor.execute("SELECT COUNT(*) as total FROM tb_system_log")
                total = cursor.fetchone()['total']
                offset = (page - 1) * page_size
                sql = """
                    SELECT sl.id, sl.user_id, sl.action, sl.detail, sl.ip_address, sl.created_at,
                           u.username
                    FROM tb_system_log sl
                    LEFT JOIN tb_user u ON sl.user_id = u.id
                    ORDER BY sl.created_at DESC
                    LIMIT %s OFFSET %s
                """
                cursor.execute(sql, (page_size, offset))
                logs = cursor.fetchall()
                return logs, total
        except Exception as e:
            logger.error(f"获取系统日志失败: {e}")
            return [], 0

    @staticmethod
    def get_action_statistics() -> list:
        """
        按操作类型统计操作次数（用于管理后台图表）

        Returns:
            list: [{'action': 'login', 'count': 100}, ...]
        """
        try:
            with DBContext() as cursor:
                sql = """
                    SELECT action, COUNT(*) as count
                    FROM tb_system_log
                    GROUP BY action
                    ORDER BY count DESC
                """
                cursor.execute(sql)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"统计操作类型失败: {e}")
            return []
