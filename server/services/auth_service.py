"""
认证授权服务
提供JWT令牌生成、验证以及用户登录注册等认证逻辑
"""
import jwt
import datetime
import logging
from functools import wraps
from flask import request, jsonify, g

from config import Config
from models.user import UserModel
from models.chat_history import SystemLogModel

logger = logging.getLogger(__name__)


class AuthService:
    """认证授权服务类"""

    @staticmethod
    def generate_token(user: dict) -> str:
        """
        生成JWT访问令牌

        Args:
            user: 用户信息字典，需包含id, username, role字段

        Returns:
            str: JWT令牌字符串
        """
        payload = {
            'user_id': user['id'],
            'username': user['username'],
            'role': user['role'],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(
                hours=Config.JWT_EXPIRATION_HOURS
            ),
            'iat': datetime.datetime.utcnow()
        }
        token = jwt.encode(payload, Config.SECRET_KEY, algorithm='HS256')
        logger.debug(f"生成JWT令牌: username={user['username']}, role={user['role']}")
        return token

    @staticmethod
    def verify_token(token: str) -> dict or None:
        """
        验证JWT令牌

        Args:
            token: JWT令牌字符串

        Returns:
            dict or None: 验证通过返回payload，失败返回None
        """
        try:
            payload = jwt.decode(token, Config.SECRET_KEY, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("令牌已过期")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"无效令牌: {e}")
            return None

    @staticmethod
    def login(username: str, password: str, ip_address: str = '') -> dict or None:
        """
        用户登录逻辑

        Args:
            username: 用户名
            password: 原始密码
            ip_address: 客户端IP地址

        Returns:
            dict or None: 登录成功返回用户信息+token，失败返回None
        """
        user = UserModel.authenticate(username, password)
        if not user:
            return None
        # 生成令牌
        token = AuthService.generate_token(user)
        # 记录登录日志
        SystemLogModel.create_log(
            user_id=user['id'],
            action='login',
            detail=f"用户 {username} 登录成功",
            ip_address=ip_address
        )
        logger.info(f"用户登录成功: {username}")
        return {
            'user': {
                'id': user['id'],
                'username': user['username'],
                'role': user['role'],
                'real_name': user.get('real_name', ''),
                'department': user.get('department', ''),
                'email': user.get('email', ''),
                'avatar_url': user.get('avatar_url', '')
            },
            'token': token
        }

    @staticmethod
    def register(username: str, password: str, real_name: str = '',
                 department: str = '') -> dict or None:
        """
        用户注册逻辑

        Args:
            username: 用户名
            password: 普通密码
            real_name: 真实姓名
            department: 部门

        Returns:
            dict or None: 注册成功返回用户信息
        """
        user_id = UserModel.create_user(
            username=username,
            password=password,
            role='user',
            real_name=real_name,
            department=department
        )
        if not user_id:
            return None
        logger.info(f"新用户注册成功: {username}, ID={user_id}")
        return {'id': user_id, 'username': username, 'role': 'user'}


def login_required(f):
    """
    JWT认证装饰器
    验证请求头中的Authorization Bearer令牌

    Args:
        f: 被装饰的路由函数

    Returns:
        function: 包装后的函数
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'code': 401, 'message': '未提供认证令牌'}), 401
        token = auth_header[7:]
        payload = AuthService.verify_token(token)
        if not payload:
            return jsonify({'code': 401, 'message': '令牌无效或已过期'}), 401
        # 将用户信息存入g对象，供后续使用
        g.current_user = {
            'user_id': payload['user_id'],
            'username': payload['username'],
            'role': payload['role']
        }
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """
    管理员权限装饰器
    必须在login_required之后使用

    Args:
        f: 被装饰的路由函数

    Returns:
        function: 包装后的函数
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not hasattr(g, 'current_user'):
            return jsonify({'code': 401, 'message': '请先登录'}), 401
        if g.current_user.get('role') != 'admin':
            return jsonify({'code': 403, 'message': '需要管理员权限'}), 403
        return f(*args, **kwargs)
    return decorated_function
