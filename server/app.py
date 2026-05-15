"""
Flask主应用入口
初始化Flask应用，注册蓝图，配置跨域，启动服务
"""
import logging
import sys
from flask import Flask, jsonify
from flask_cors import CORS

from config import Config

# 配置日志输出到控制台
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.StreamHandler(sys.stdout)  # 输出到控制台
    ]
)
logger = logging.getLogger(__name__)


def create_app():
    """
    创建并配置Flask应用实例
    注册所有蓝图、配置跨域、错误处理
    """
    app = Flask(__name__)
    # 基础配置
    app.config['SECRET_KEY'] = Config.SECRET_KEY
    app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 最大请求体50MB
    # 跨域配置
    CORS(app, supports_credentials=True, origins='*')
    # 注册蓝图（API路由）
    from routes.auth import auth_bp
    from routes.qa import qa_bp
    from routes.knowledge import knowledge_bp
    from routes.admin import admin_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(qa_bp)
    app.register_blueprint(knowledge_bp)
    app.register_blueprint(admin_bp)
    # 全局错误处理
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'code': 404, 'message': '接口不存在'}), 404
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'code': 500, 'message': '服务器内部错误'}), 500
    # 根路由
    @app.route('/')
    def index():
        return jsonify({
            'name': '企业内部知识库问答Agent系统',
            'version': '1.0.0',
            'author': 'team',
            'status': 'running'
        })
    # 健康检查路由
    @app.route('/api/health')
    def health_check():
        from models.db_connection import DBConnection
        try:
            conn = DBConnection.get_connection()
            conn.ping(reconnect=True)
            db_status = 'connected'
        except Exception:
            db_status = 'disconnected'
        return jsonify({
            'code': 200,
            'data': {
                'status': 'ok',
                'database': db_status
            }
        })
    logger.info("Flask应用创建完成，所有蓝图已注册")
    logger.info(f"注册的蓝图: {[bp.name for bp in [auth_bp, qa_bp, knowledge_bp, admin_bp]]}")
    return app


if __name__ == '__main__':
    app = create_app()
    logger.info("=" * 50)
    logger.info("企业内部知识库问答Agent系统启动")
    logger.info(f"服务地址: http://{Config.HOST}:{Config.PORT}")
    logger.info(f"调试模式: {Config.DEBUG}")
    logger.info("=" * 50)
    app.run(
        host=Config.HOST,
        port=Config.PORT,
        debug=Config.DEBUG,
        threaded=True
    )
