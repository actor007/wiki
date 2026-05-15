"""
问答路由模块
处理RAG问答流式输出、对话历史查询等核心功能
"""
import logging
import json
import uuid
from flask import Blueprint, request, jsonify, Response, g, stream_with_context

from services.auth_service import login_required
from services.rag_service import RAGService
from models.chat_history import ChatHistoryModel, SystemLogModel

logger = logging.getLogger(__name__)

# 创建问答蓝图
qa_bp = Blueprint('qa', __name__, url_prefix='/api/qa')

# 延迟初始化RAG服务（在首次请求时初始化，避免导入时的依赖问题）
_rag_service = None


def get_rag_service():
    """获取RAG服务单例"""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service


@qa_bp.route('/ask', methods=['POST'])
@login_required
def ask_question():
    """
    RAG问答接口（流式输出）

    POST /api/qa/ask
    Body: { "question": "公司年假政策是什么？", "session_id": "可选会话ID" }

    Returns:
        SSE流式响应：逐字输出AI回答
    """
    try:
        data = request.get_json()
        question = data.get('question', '').strip()
        session_id = data.get('session_id', '')
        if not question:
            return jsonify({'code': 400, 'message': '问题不能为空'}), 400
        if not session_id:
            session_id = f"session_{uuid.uuid4().hex[:16]}"
        # 记录操作日志
        SystemLogModel.create_log(
            user_id=g.current_user['user_id'],
            action='query',
            detail=f"提问: {question[:100]}"
        )
        # 获取RAG服务
        rag = get_rag_service()
        # 定义SSE流式生成器
        def generate():
            try:
                # 先发送会话ID
                yield f"data: {json.dumps({'type': 'session', 'session_id': session_id}, ensure_ascii=False)}\n\n"
                # 流式输出回答
                for chunk in rag.answer_with_stream(
                    user_id=g.current_user['user_id'],
                    question=question,
                    session_id=session_id
                ):
                    yield f"data: {json.dumps({'type': 'content', 'data': chunk}, ensure_ascii=False)}\n\n"
                # 发送完成信号
                yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
            except Exception as e:
                logger.error(f"流式生成异常: {e}")
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
        return Response(
            stream_with_context(generate()),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'X-Accel-Buffering': 'no',  # 禁用nginx缓冲
                'Access-Control-Allow-Origin': '*'
            }
        )
    except Exception as e:
        logger.error(f"问答请求异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@qa_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    """
    获取当前用户的对话历史

    GET /api/qa/history?page=1&page_size=20

    Returns:
        JSON: 分页的对话历史列表
    """
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        chats, total = ChatHistoryModel.get_history_by_user(
            user_id=g.current_user['user_id'],
            page=page,
            page_size=page_size
        )
        return jsonify({
            'code': 200,
            'data': {
                'list': chats,
                'total': total,
                'page': page,
                'page_size': page_size
            }
        })
    except Exception as e:
        logger.error(f"获取对话历史异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@qa_bp.route('/feedback', methods=['POST'])
@login_required
def give_feedback():
    """
    用户对回答进行反馈

    POST /api/qa/feedback
    Body: { "chat_id": 1, "feedback": 1 }  1=有用, 0=无用

    Returns:
        JSON: 反馈结果
    """
    try:
        data = request.get_json()
        chat_id = data.get('chat_id')
        feedback = data.get('feedback')
        if not chat_id or feedback is None:
            return jsonify({'code': 400, 'message': '缺少必要参数'}), 400
        success = ChatHistoryModel.update_feedback(chat_id, int(feedback))
        if success:
            return jsonify({'code': 200, 'message': '反馈成功'})
        else:
            return jsonify({'code': 500, 'message': '反馈失败'}), 500
    except Exception as e:
        logger.error(f"反馈异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@qa_bp.route('/vector-stats', methods=['GET'])
@login_required
def get_vector_stats():
    """
    获取向量库统计信息

    GET /api/qa/vector-stats

    Returns:
        JSON: 向量库统计
    """
    try:
        rag = get_rag_service()
        stats = rag.get_collection_stats()
        return jsonify({'code': 200, 'data': stats})
    except Exception as e:
        logger.error(f"获取向量库统计异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500
