"""
知识文档模型 - 封装文档、分类、分块相关的数据库操作
包括文档上传、查询、分块管理、分类管理等功能
"""
import logging
from models.db_connection import DBContext

logger = logging.getLogger(__name__)


class DocumentModel:
    """知识文档模型类，提供文档CRUD和向量化状态管理的静态方法"""

    @staticmethod
    def create_document(title: str, content: str, category_id: int,
                        upload_user_id: int, file_name: str = '',
                        file_type: str = 'txt', file_size: int = 0) -> int or None:
        """
        创建新文档记录

        Args:
            title: 文档标题
            content: 文档原始内容
            category_id: 所属分类ID
            upload_user_id: 上传用户ID
            file_name: 原始文件名
            file_type: 文件类型
            file_size: 文件大小（字节）

        Returns:
            int or None: 成功返回文档ID，失败返回None
        """
        try:
            with DBContext() as cursor:
                sql = """
                    INSERT INTO tb_document (title, content, category_id, upload_user_id,
                                             file_name, file_type, file_size, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, 'pending')
                """
                cursor.execute(sql, (title, content, category_id, upload_user_id,
                                     file_name, file_type, file_size))
                doc_id = cursor.lastrowid
                logger.info(f"文档创建成功: {title}, ID={doc_id}")
                return doc_id
        except Exception as e:
            logger.error(f"创建文档失败: {e}")
            return None

    @staticmethod
    def get_by_id(doc_id: int) -> dict or None:
        """
        根据ID获取文档详情

        Args:
            doc_id: 文档ID

        Returns:
            dict or None: 文档详情字典
        """
        try:
            with DBContext() as cursor:
                sql = """
                    SELECT d.*, c.name as category_name, u.username as upload_user_name
                    FROM tb_document d
                    LEFT JOIN tb_knowledge_category c ON d.category_id = c.id
                    LEFT JOIN tb_user u ON d.upload_user_id = u.id
                    WHERE d.id = %s
                """
                cursor.execute(sql, (doc_id,))
                return cursor.fetchone()
        except Exception as e:
            logger.error(f"获取文档失败: {e}")
            return None

    @staticmethod
    def get_all_documents(page: int = 1, page_size: int = 20,
                          category_id: int = None, keyword: str = None,
                          status: str = None) -> tuple:
        """
        分页获取文档列表，支持按分类、关键词、状态筛选

        Args:
            page: 页码
            page_size: 每页数量
            category_id: 分类ID筛选（可选）
            keyword: 标题关键词搜索（可选）
            status: 状态筛选（可选）

        Returns:
            tuple: (文档列表, 总数量)
        """
        try:
            with DBContext() as cursor:
                conditions = []
                params = []
                if category_id:
                    conditions.append("d.category_id = %s")
                    params.append(category_id)
                if keyword:
                    conditions.append("d.title LIKE %s")
                    params.append(f"%{keyword}%")
                if status:
                    conditions.append("d.status = %s")
                    params.append(status)
                where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
                # 查询总数
                count_sql = f"SELECT COUNT(*) as total FROM tb_document d {where_clause}"
                cursor.execute(count_sql, params)
                total = cursor.fetchone()['total']
                # 分页查询
                offset = (page - 1) * page_size
                sql = f"""
                    SELECT d.id, d.title, d.category_id, d.file_type, d.chunk_count,
                           d.status, d.is_published, d.view_count, d.created_at,
                           c.name as category_name, u.username as upload_user_name
                    FROM tb_document d
                    LEFT JOIN tb_knowledge_category c ON d.category_id = c.id
                    LEFT JOIN tb_user u ON d.upload_user_id = u.id
                    {where_clause}
                    ORDER BY d.id DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([page_size, offset])
                cursor.execute(sql, params)
                docs = cursor.fetchall()
                return docs, total
        except Exception as e:
            logger.error(f"获取文档列表失败: {e}")
            return [], 0

    @staticmethod
    def update_document_status(doc_id: int, status: str, chunk_count: int = None) -> bool:
        """
        更新文档的向量化状态

        Args:
            doc_id: 文档ID
            status: 新状态（pending/processing/completed/failed）
            chunk_count: 分块数量（可选）

        Returns:
            bool: 是否更新成功
        """
        try:
            with DBContext() as cursor:
                if chunk_count is not None:
                    sql = "UPDATE tb_document SET status = %s, chunk_count = %s WHERE id = %s"
                    cursor.execute(sql, (status, chunk_count, doc_id))
                else:
                    sql = "UPDATE tb_document SET status = %s WHERE id = %s"
                    cursor.execute(sql, (status, doc_id))
                logger.info(f"文档 ID={doc_id} 状态更新为: {status}")
                return True
        except Exception as e:
            logger.error(f"更新文档状态失败: {e}")
            return False

    @staticmethod
    def delete_document(doc_id: int) -> bool:
        """
        删除文档（同时级联删除分块记录）

        Args:
            doc_id: 文档ID

        Returns:
            bool: 是否删除成功
        """
        try:
            with DBContext() as cursor:
                # 先删除分块记录
                cursor.execute("DELETE FROM tb_document_chunk WHERE document_id = %s", (doc_id,))
                # 再删除文档记录
                cursor.execute("DELETE FROM tb_document WHERE id = %s", (doc_id,))
                logger.info(f"文档 ID={doc_id} 删除成功")
                return True
        except Exception as e:
            logger.error(f"删除文档失败: {e}")
            return False

    @staticmethod
    def increment_view_count(doc_id: int) -> None:
        """
        增加文档浏览次数

        Args:
            doc_id: 文档ID
        """
        try:
            with DBContext() as cursor:
                sql = "UPDATE tb_document SET view_count = view_count + 1 WHERE id = %s"
                cursor.execute(sql, (doc_id,))
        except Exception as e:
            logger.error(f"更新浏览次数失败: {e}")

    @staticmethod
    def get_document_count_by_category() -> list:
        """
        按分类统计文档数量（用于管理后台图表）

        Returns:
            list: [{'category_name': '公司制度', 'count': 5}, ...]
        """
        try:
            with DBContext() as cursor:
                sql = """
                    SELECT c.name as category_name, COUNT(d.id) as count
                    FROM tb_knowledge_category c
                    LEFT JOIN tb_document d ON c.id = d.category_id
                    GROUP BY c.id, c.name
                    ORDER BY count DESC
                """
                cursor.execute(sql)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"按分类统计文档失败: {e}")
            return []

    @staticmethod
    def get_document_count_by_status() -> list:
        """
        按状态统计文档数量（用于管理后台图表）

        Returns:
            list: [{'status': 'completed', 'count': 10}, ...]
        """
        try:
            with DBContext() as cursor:
                sql = "SELECT status, COUNT(*) as count FROM tb_document GROUP BY status"
                cursor.execute(sql)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"按状态统计文档失败: {e}")
            return []


class DocumentChunkModel:
    """文档分块模型类，管理文档向量化后的分块数据"""

    @staticmethod
    def create_chunk(document_id: int, chunk_index: int,
                     chunk_content: str, chunk_vector_id: str = '') -> int or None:
        """
        创建文档分块记录

        Args:
            document_id: 所属文档ID
            chunk_index: 分块序号
            chunk_content: 分块文本内容
            chunk_vector_id: Chroma向量库中的向量ID

        Returns:
            int or None: 成功返回分块ID
        """
        try:
            with DBContext() as cursor:
                sql = """
                    INSERT INTO tb_document_chunk (document_id, chunk_index, chunk_content, chunk_vector_id)
                    VALUES (%s, %s, %s, %s)
                """
                cursor.execute(sql, (document_id, chunk_index, chunk_content, chunk_vector_id))
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"创建文档分块失败: {e}")
            return None

    @staticmethod
    def get_chunks_by_document_id(document_id: int) -> list:
        """
        获取指定文档的所有分块

        Args:
            document_id: 文档ID

        Returns:
            list: 分块列表
        """
        try:
            with DBContext() as cursor:
                sql = """
                    SELECT id, chunk_index, chunk_content, chunk_vector_id
                    FROM tb_document_chunk
                    WHERE document_id = %s
                    ORDER BY chunk_index ASC
                """
                cursor.execute(sql, (document_id,))
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"获取文档分块失败: {e}")
            return []

    @staticmethod
    def delete_chunks_by_document_id(document_id: int) -> bool:
        """
        删除指定文档的所有分块记录

        Args:
            document_id: 文档ID

        Returns:
            bool: 是否删除成功
        """
        try:
            with DBContext() as cursor:
                cursor.execute("DELETE FROM tb_document_chunk WHERE document_id = %s", (document_id,))
                logger.info(f"文档 ID={document_id} 的分块记录已删除")
                return True
        except Exception as e:
            logger.error(f"删除文档分块失败: {e}")
            return False


class CategoryModel:
    """知识分类模型类，管理知识文档分类"""

    @staticmethod
    def get_all_categories() -> list:
        """
        获取所有分类列表

        Returns:
            list: 分类列表，包含文档数量统计
        """
        try:
            with DBContext() as cursor:
                sql = """
                    SELECT c.id, c.name, c.description, c.parent_id, c.sort_order,
                           COUNT(d.id) as doc_count
                    FROM tb_knowledge_category c
                    LEFT JOIN tb_document d ON c.id = d.category_id
                    GROUP BY c.id
                    ORDER BY c.sort_order ASC
                """
                cursor.execute(sql)
                return cursor.fetchall()
        except Exception as e:
            logger.error(f"获取分类列表失败: {e}")
            return []

    @staticmethod
    def create_category(name: str, description: str = '',
                        parent_id: int = 0, sort_order: int = 0) -> int or None:
        """
        创建新分类

        Args:
            name: 分类名称
            description: 分类描述
            parent_id: 父分类ID
            sort_order: 排序序号

        Returns:
            int or None: 成功返回分类ID
        """
        try:
            with DBContext() as cursor:
                sql = """
                    INSERT INTO tb_knowledge_category (name, description, parent_id, sort_order)
                    VALUES (%s, %s, %s, %s)
                """
                cursor.execute(sql, (name, description, parent_id, sort_order))
                return cursor.lastrowid
        except Exception as e:
            logger.error(f"创建分类失败: {e}")
            return None

    @staticmethod
    def delete_category(category_id: int) -> bool:
        """
        删除分类

        Args:
            category_id: 分类ID

        Returns:
            bool: 是否删除成功
        """
        try:
            with DBContext() as cursor:
                cursor.execute("DELETE FROM tb_knowledge_category WHERE id = %s", (category_id,))
                logger.info(f"分类 ID={category_id} 删除成功")
                return True
        except Exception as e:
            logger.error(f"删除分类失败: {e}")
            return False
