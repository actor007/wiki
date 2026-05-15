"""
管理后台路由模块
处理管理员仪表盘数据统计、用户管理等请求
"""
import logging
from flask import Blueprint, request, jsonify, g

from services.auth_service import login_required, admin_required
from models.user import UserModel
from models.document import DocumentModel
from models.chat_history import ChatHistoryModel, SystemLogModel

logger = logging.getLogger(__name__)

# 创建管理后台蓝图
admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')


@admin_bp.route('/dashboard', methods=['GET'])
@login_required
@admin_required
def get_dashboard():
    """
    获取管理员仪表盘统计数据

    GET /api/admin/dashboard

    Returns:
        JSON: 仪表盘各项统计数据
    """
    try:
        # 用户统计
        user_role_stats = UserModel.get_user_count_by_role()
        user_dept_stats = UserModel.get_user_count_by_department()
        _, total_users = UserModel.get_all_users(1, 1)
        # 文档统计
        _, total_docs = DocumentModel.get_all_documents(1, 1)
        doc_category_stats = DocumentModel.get_document_count_by_category()
        doc_status_stats = DocumentModel.get_document_count_by_status()
        # 问答统计
        total_qa = ChatHistoryModel.get_total_qa_count()
        daily_qa_stats = ChatHistoryModel.get_daily_qa_count(7)
        # 操作日志统计
        action_stats = SystemLogModel.get_action_statistics()
        return jsonify({
            'code': 200,
            'data': {
                'summary': {
                    'total_users': total_users,
                    'total_documents': total_docs,
                    'total_qa': total_qa
                },
                'user_role_stats': user_role_stats,
                'user_dept_stats': user_dept_stats,
                'doc_category_stats': doc_category_stats,
                'doc_status_stats': doc_status_stats,
                'daily_qa_stats': daily_qa_stats,
                'action_stats': action_stats
            }
        })
    except Exception as e:
        logger.error(f"获取仪表盘数据异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@admin_bp.route('/users', methods=['GET'])
@login_required
@admin_required
def get_users():
    """
    获取所有用户列表（管理员）

    GET /api/admin/users?page=1&page_size=20

    Returns:
        JSON: 分页的用户列表
    """
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        users, total = UserModel.get_all_users(page, page_size)
        return jsonify({
            'code': 200,
            'data': {
                'list': users,
                'total': total,
                'page': page,
                'page_size': page_size
            }
        })
    except Exception as e:
        logger.error(f"获取用户列表异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@login_required
@admin_required
def update_user(user_id):
    """
    更新用户信息（管理员）

    PUT /api/admin/users/:user_id
    Body: { "role": "admin", "status": 1, "real_name": "张三" }

    Returns:
        JSON: 更新结果
    """
    try:
        data = request.get_json()
        update_fields = {}
        allowed_fields = ['role', 'status', 'real_name', 'department', 'email', 'phone', 'password']
        for field in allowed_fields:
            if field in data:
                update_fields[field] = data[field]
        if not update_fields:
            return jsonify({'code': 400, 'message': '没有需要更新的字段'}), 400
        success = UserModel.update_user(user_id, **update_fields)
        if success:
            SystemLogModel.create_log(
                user_id=g.current_user['user_id'],
                action='update_user',
                detail=f"更新用户 ID={user_id}, 字段: {list(update_fields.keys())}"
            )
            return jsonify({'code': 200, 'message': '更新成功'})
        else:
            return jsonify({'code': 500, 'message': '更新失败'}), 500
    except Exception as e:
        logger.error(f"更新用户异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@admin_bp.route('/users/<int:user_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_user(user_id):
    """
    删除用户（管理员）

    DELETE /api/admin/users/:user_id

    Returns:
        JSON: 删除结果
    """
    try:
        # 软删除：将状态设为0
        success = UserModel.update_user(user_id, status=0)
        if success:
            SystemLogModel.create_log(
                user_id=g.current_user['user_id'],
                action='delete_user',
                detail=f"删除用户 ID={user_id}"
            )
            return jsonify({'code': 200, 'message': '删除成功'})
        else:
            return jsonify({'code': 500, 'message': '删除失败'}), 500
    except Exception as e:
        logger.error(f"删除用户异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@admin_bp.route('/history', methods=['GET'])
@login_required
@admin_required
def get_all_history():
    """
    获取所有用户的对话历史（管理员）

    GET /api/admin/history?page=1&page_size=20&user_id=1

    Returns:
        JSON: 分页的对话历史列表
    """
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 20, type=int)
        user_id = request.args.get('user_id', type=int)
        chats, total = ChatHistoryModel.get_all_history(page, page_size, user_id)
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


@admin_bp.route('/logs', methods=['GET'])
@login_required
@admin_required
def get_logs():
    """
    获取系统操作日志（管理员）

    GET /api/admin/logs?page=1&page_size=50

    Returns:
        JSON: 分页的操作日志列表
    """
    try:
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 50, type=int)
        logs, total = SystemLogModel.get_recent_logs(page, page_size)
        return jsonify({
            'code': 200,
            'data': {
                'list': logs,
                'total': total,
                'page': page,
                'page_size': page_size
            }
        })
    except Exception as e:
        logger.error(f"获取操作日志异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500
