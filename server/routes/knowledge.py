"""
知识库管理路由模块
处理文档上传、分类管理、文档列表等请求
"""
import io
import logging
from flask import Blueprint, request, jsonify, g

import docx
import PyPDF2

from services.auth_service import login_required, admin_required
from services.rag_service import RAGService
from models.document import DocumentModel, DocumentChunkModel, CategoryModel
from models.chat_history import SystemLogModel

logger = logging.getLogger(__name__)

# 创建知识库蓝图
knowledge_bp = Blueprint('knowledge', __name__, url_prefix='/api/knowledge')

# 延迟初始化RAG服务
_rag_service = None


def get_rag_service():
    """获取RAG服务单例"""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service


def _extract_pdf_text(raw_bytes: bytes, filename: str) -> str:
    """从 PDF 文件的字节数据中提取纯文本"""
    try:
        reader = PyPDF2.PdfReader(io.BytesIO(raw_bytes))
        pages = [page.extract_text() or '' for page in reader.pages]
        text = '\n'.join(pages).strip()
        if not text:
            logger.warning(f"PDF 文件未提取到文本: {filename}")
        return text
    except Exception as e:
        logger.error(f"PDF 解析失败 ({filename}): {e}")
        raise ValueError(f"PDF 文件解析失败，请确认文件未加密且包含可提取的文本: {e}")


def _extract_docx_text(raw_bytes: bytes, filename: str) -> str:
    """从 DOCX 文件的字节数据中提取纯文本"""
    try:
        d = docx.Document(io.BytesIO(raw_bytes))
        paragraphs = [p.text for p in d.paragraphs if p.text.strip()]
        text = '\n'.join(paragraphs).strip()
        if not text:
            logger.warning(f"DOCX 文件未提取到文本: {filename}")
        return text
    except Exception as e:
        logger.error(f"DOCX 解析失败 ({filename}): {e}")
        raise ValueError(f"DOCX 文件解析失败: {e}")


# ========== 分类管理 ==========

@knowledge_bp.route('/categories', methods=['GET'])
@login_required
def get_categories():
    """
    获取知识分类列表

    GET /api/knowledge/categories

    Returns:
        JSON: 分类列表
    """
    try:
        categories = CategoryModel.get_all_categories()
        return jsonify({
            'code': 200,
            'data': categories
        })
    except Exception as e:
        logger.error(f"获取分类列表异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@knowledge_bp.route('/categories', methods=['POST'])
@login_required
@admin_required
def create_category():
    """
    创建知识分类（管理员）

    POST /api/knowledge/categories
    Body: { "name": "公司制度", "description": "描述", "parent_id": 0, "sort_order": 1 }

    Returns:
        JSON: 创建结果
    """
    try:
        data = request.get_json()
        name = data.get('name', '').strip()
        if not name:
            return jsonify({'code': 400, 'message': '分类名称不能为空'}), 400
        description = data.get('description', '').strip()
        parent_id = data.get('parent_id', 0)
        sort_order = data.get('sort_order', 0)
        cat_id = CategoryModel.create_category(name, description, parent_id, sort_order)
        if cat_id:
            SystemLogModel.create_log(
                user_id=g.current_user['user_id'],
                action='create_category',
                detail=f"创建分类: {name}"
            )
            return jsonify({'code': 200, 'message': '创建成功', 'data': {'id': cat_id}})
        else:
            return jsonify({'code': 500, 'message': '创建失败'}), 500
    except Exception as e:
        logger.error(f"创建分类异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@knowledge_bp.route('/categories/<int:cat_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_category(cat_id):
    """
    删除知识分类（管理员）

    DELETE /api/knowledge/categories/:cat_id

    Returns:
        JSON: 删除结果
    """
    try:
        success = CategoryModel.delete_category(cat_id)
        if success:
            SystemLogModel.create_log(
                user_id=g.current_user['user_id'],
                action='delete_category',
                detail=f"删除分类ID: {cat_id}"
            )
            return jsonify({'code': 200, 'message': '删除成功'})
        else:
            return jsonify({'code': 500, 'message': '删除失败'}), 500
    except Exception as e:
        logger.error(f"删除分类异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


# ========== 文档管理 ==========

@knowledge_bp.route('/documents', methods=['GET'])
@login_required
def get_documents():
    """
    获取文档列表（支持分页、分类筛选、关键词搜索）

    GET /api/knowledge/documents?page=1&page_size=20&category_id=1&keyword=制度&status=completed

    Returns:
        JSON: 分页的文档列表
    """
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        category_id = request.args.get('category_id', type=int)
        keyword = request.args.get('keyword', '').strip() or None
        status = request.args.get('status', '').strip() or None
        docs, total = DocumentModel.get_all_documents(
            page=page, page_size=page_size,
            category_id=category_id, keyword=keyword, status=status
        )
        return jsonify({
            'code': 200,
            'data': {
                'list': docs,
                'total': total,
                'page': page,
                'page_size': page_size
            }
        })
    except Exception as e:
        logger.error(f"获取文档列表异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@knowledge_bp.route('/documents/<int:doc_id>', methods=['GET'])
@login_required
def get_document_detail(doc_id):
    """
    获取文档详情

    GET /api/knowledge/documents/:doc_id

    Returns:
        JSON: 文档详细信息（包含分块列表）
    """
    try:
        doc = DocumentModel.get_by_id(doc_id)
        if not doc:
            return jsonify({'code': 404, 'message': '文档不存在'}), 404
        # 增加浏览次数
        DocumentModel.increment_view_count(doc_id)
        # 获取分块列表（不返回content，太大了）
        chunks = DocumentChunkModel.get_chunks_by_document_id(doc_id)
        # 处理日期格式
        if doc.get('created_at'):
            doc['created_at'] = str(doc['created_at'])
        if doc.get('updated_at'):
            doc['updated_at'] = str(doc['updated_at'])
        return jsonify({
            'code': 200,
            'data': {
                'document': doc,
                'chunks': chunks
            }
        })
    except Exception as e:
        logger.error(f"获取文档详情异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@knowledge_bp.route('/documents/upload', methods=['POST'])
@login_required
@admin_required
def upload_document():
    """
    上传新文档（管理员），支持文件上传和JSON文本两种方式

    POST /api/knowledge/documents/upload
    文件上传: multipart/form-data { file, title, category_id }
    JSON上传: application/json { "title": "...", "content": "...", "category_id": 1 }

    Returns:
        JSON: 创建结果，包含文档ID
    """
    try:
        file_type = 'txt'

        # 判断请求类型：文件上传 vs JSON 文本上传
        if request.content_type and 'multipart/form-data' in request.content_type:
            # 文件上传方式
            category_id = int(request.form.get('category_id', 0) or 0)
            uploaded_file = request.files.get('file')
            # 未传标题时自动使用文件名（不含扩展名）
            title = uploaded_file.filename.rsplit('.', 1)[0] if uploaded_file.filename else '未命名文档'
            if not category_id:
                return jsonify({'code': 400, 'message': '请选择分类'}), 400
            if not uploaded_file or uploaded_file.filename == '':
                return jsonify({'code': 400, 'message': '请选择文件'}), 400

            file_name = uploaded_file.filename
            # 提取文件扩展名
            if '.' in file_name:
                file_type = file_name.rsplit('.', 1)[1].lower()
            # 根据文件类型读取内容
            raw_bytes = uploaded_file.read()
            if file_type == 'pdf':
                content = _extract_pdf_text(raw_bytes, file_name)
            elif file_type == 'docx':
                content = _extract_docx_text(raw_bytes, file_name)
            else:
                # txt, md, csv, json 等纯文本文件
                try:
                    content = raw_bytes.decode('utf-8')
                except UnicodeDecodeError:
                    content = raw_bytes.decode('gbk', errors='ignore')
        else:
            # JSON 文本上传方式
            data = request.get_json(silent=True)
            if not data:
                return jsonify({'code': 400, 'message': '请求数据格式错误，请使用 JSON 或 multipart/form-data'}), 400
            title = data.get('title', '').strip()
            content = data.get('content', '').strip()
            category_id = data.get('category_id', 0)
            file_name = data.get('file_name', '')
            file_type = data.get('file_type', 'txt')
            if not title or not content:
                return jsonify({'code': 400, 'message': '标题和内容不能为空'}), 400
            if not category_id:
                return jsonify({'code': 400, 'message': '请选择分类'}), 400

        # 创建文档记录
        doc_id = DocumentModel.create_document(
            title=title,
            content=content,
            category_id=category_id,
            upload_user_id=g.current_user['user_id'],
            file_name=file_name,
            file_type=file_type,
            file_size=len(content.encode('utf-8'))
        )
        if not doc_id:
            return jsonify({'code': 500, 'message': '创建文档失败'}), 500
        # 异步向量化文档
        rag = get_rag_service()
        rag.vectorize_document(doc_id)
        # 记录操作日志
        SystemLogModel.create_log(
            user_id=g.current_user['user_id'],
            action='upload',
            detail=f"上传文档: {title}"
        )
        logger.info(f"文档上传成功: {title}, ID={doc_id}")
        return jsonify({
            'code': 200,
            'message': '文档上传成功，正在向量化处理...',
            'data': {'id': doc_id}
        })
    except Exception as e:
        logger.error(f"上传文档异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@knowledge_bp.route('/documents/<int:doc_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_document(doc_id):
    """
    删除文档（管理员），同时清除向量库中的向量

    DELETE /api/knowledge/documents/:doc_id

    Returns:
        JSON: 删除结果
    """
    try:
        doc = DocumentModel.get_by_id(doc_id)
        if not doc:
            return jsonify({'code': 404, 'message': '文档不存在'}), 404
        # 从Chroma删除向量
        rag = get_rag_service()
        rag.delete_document_vectors(doc_id)
        # 从MySQL删除文档及分块记录
        DocumentModel.delete_document(doc_id)
        # 记录操作日志
        SystemLogModel.create_log(
            user_id=g.current_user['user_id'],
            action='delete',
            detail=f"删除文档: {doc.get('title', '')}"
        )
        logger.info(f"文档删除成功: ID={doc_id}")
        return jsonify({'code': 200, 'message': '删除成功'})
    except Exception as e:
        logger.error(f"删除文档异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@knowledge_bp.route('/documents/<int:doc_id>/re-vectorize', methods=['POST'])
@login_required
@admin_required
def re_vectorize_document(doc_id):
    """
    重新向量化文档（管理员）

    POST /api/knowledge/documents/:doc_id/re-vectorize

    Returns:
        JSON: 重新向量化结果
    """
    try:
        doc = DocumentModel.get_by_id(doc_id)
        if not doc:
            return jsonify({'code': 404, 'message': '文档不存在'}), 404
        # 删除旧向量
        rag = get_rag_service()
        rag.delete_document_vectors(doc_id)
        # 重新向量化
        success = rag.vectorize_document(doc_id)
        if success:
            return jsonify({'code': 200, 'message': '重新向量化成功'})
        else:
            return jsonify({'code': 500, 'message': '重新向量化失败'}), 500
    except Exception as e:
        logger.error(f"重新向量化异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500
