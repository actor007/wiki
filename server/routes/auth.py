"""
认证路由模块
处理用户登录、注册、获取当前用户信息等请求
"""
import logging
from flask import Blueprint, request, jsonify, g

from services.auth_service import AuthService, login_required
from models.user import UserModel
from models.chat_history import SystemLogModel

logger = logging.getLogger(__name__)

# 创建认证蓝图
auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    用户登录接口

    POST /api/auth/login
    Body: { "username": "admin", "password": "123456" }

    Returns:
        JSON: 登录结果，成功包含用户信息和token
    """
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        if not username or not password:
            return jsonify({'code': 400, 'message': '用户名和密码不能为空'}), 400
        # 获取客户端IP
        ip_address = request.remote_addr or ''
        # 执行登录
        result = AuthService.login(username, password, ip_address)
        if result is None:
            return jsonify({'code': 401, 'message': '用户名或密码错误'}), 401
        logger.info(f"登录成功: {username}")
        return jsonify({
            'code': 200,
            'message': '登录成功',
            'data': result
        })
    except Exception as e:
        logger.error(f"登录异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@auth_bp.route('/register', methods=['POST'])
def register():
    """
    用户注册接口

    POST /api/auth/register
    Body: { "username": "newuser", "password": "123456", "real_name": "张三", "department": "研发部" }

    Returns:
        JSON: 注册结果
    """
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        real_name = data.get('real_name', '').strip()
        department = data.get('department', '').strip()
        if not username or not password:
            return jsonify({'code': 400, 'message': '用户名和密码不能为空'}), 400
        if len(password) < 6:
            return jsonify({'code': 400, 'message': '密码长度不能少于6位'}), 400
        result = AuthService.register(username, password, real_name, department)
        if result is None:
            return jsonify({'code': 400, 'message': '注册失败，用户名可能已存在'}), 400
        logger.info(f"新用户注册: {username}")
        return jsonify({
            'code': 200,
            'message': '注册成功',
            'data': result
        })
    except Exception as e:
        logger.error(f"注册异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@auth_bp.route('/userinfo', methods=['GET'])
@login_required
def get_userinfo():
    """
    获取当前登录用户信息

    GET /api/auth/userinfo
    Headers: Authorization: Bearer <token>

    Returns:
        JSON: 当前用户详细信息
    """
    try:
        user = UserModel.get_by_id(g.current_user['user_id'])
        if not user:
            return jsonify({'code': 404, 'message': '用户不存在'}), 404
        return jsonify({
            'code': 200,
            'data': {
                'id': user['id'],
                'username': user['username'],
                'role': user['role'],
                'real_name': user.get('real_name', ''),
                'department': user.get('department', ''),
                'email': user.get('email', ''),
                'phone': user.get('phone', ''),
                'avatar_url': user.get('avatar_url', ''),
                'created_at': str(user.get('created_at', ''))
            }
        })
    except Exception as e:
        logger.error(f"获取用户信息异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500


@auth_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    """
    修改密码接口

    POST /api/auth/change-password
    Body: { "old_password": "123456", "new_password": "654321" }

    Returns:
        JSON: 修改结果
    """
    try:
        data = request.get_json()
        old_password = data.get('old_password', '')
        new_password = data.get('new_password', '')
        if not old_password or not new_password:
            return jsonify({'code': 400, 'message': '旧密码和新密码不能为空'}), 400
        if len(new_password) < 6:
            return jsonify({'code': 400, 'message': '新密码长度不能少于6位'}), 400
        # 验证旧密码
        user = UserModel.get_by_id(g.current_user['user_id'])
        if not user:
            return jsonify({'code': 404, 'message': '用户不存在'}), 404
        from models.user import UserModel as UM
        auth_user = UM.authenticate(user['username'], old_password)
        if not auth_user:
            return jsonify({'code': 400, 'message': '旧密码错误'}), 400
        # 更新密码
        success = UserModel.update_user(g.current_user['user_id'], password=new_password)
        if success:
            logger.info(f"用户 {user['username']} 修改密码成功")
            return jsonify({'code': 200, 'message': '密码修改成功'})
        else:
            return jsonify({'code': 500, 'message': '密码修改失败'}), 500
    except Exception as e:
        logger.error(f"修改密码异常: {e}")
        return jsonify({'code': 500, 'message': f'服务器内部错误: {str(e)}'}), 500
