-- ============================================
-- RAG企业内部知识库问答Agent系统 - 建表SQL
-- 数据库：db_wiki
-- 版本：MySQL 8.0
-- ============================================

-- 创建数据库
CREATE DATABASE IF NOT EXISTS db_wiki
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

USE db_wiki;

-- --------------------------------------------
-- 1. 用户表
-- --------------------------------------------
DROP TABLE IF EXISTS tb_user;
CREATE TABLE tb_user (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '用户ID',
    username VARCHAR(50) NOT NULL UNIQUE COMMENT '用户名，唯一',
    password_md5 VARCHAR(32) NOT NULL COMMENT 'MD5加密后的密码',
    role ENUM('admin', 'user') NOT NULL DEFAULT 'user' COMMENT '角色：admin管理员，user普通用户',
    real_name VARCHAR(50) DEFAULT '' COMMENT '真实姓名',
    department VARCHAR(100) DEFAULT '' COMMENT '所属部门',
    email VARCHAR(100) DEFAULT '' COMMENT '电子邮箱',
    phone VARCHAR(20) DEFAULT '' COMMENT '联系电话',
    avatar_url VARCHAR(255) DEFAULT '' COMMENT '头像URL',
    status TINYINT DEFAULT 1 COMMENT '状态：1启用，0禁用',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_username (username),
    INDEX idx_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- --------------------------------------------
-- 2. 知识分类表
-- --------------------------------------------
DROP TABLE IF EXISTS tb_knowledge_category;
CREATE TABLE tb_knowledge_category (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '分类ID',
    name VARCHAR(100) NOT NULL COMMENT '分类名称',
    description VARCHAR(500) DEFAULT '' COMMENT '分类描述',
    parent_id INT DEFAULT 0 COMMENT '父分类ID，0表示顶级分类',
    sort_order INT DEFAULT 0 COMMENT '排序序号',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_parent_id (parent_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识分类表';

-- --------------------------------------------
-- 3. 知识文档表
-- --------------------------------------------
DROP TABLE IF EXISTS tb_document;
CREATE TABLE tb_document (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '文档ID',
    title VARCHAR(200) NOT NULL COMMENT '文档标题',
    content LONGTEXT NOT NULL COMMENT '文档原始内容',
    category_id INT DEFAULT 0 COMMENT '所属分类ID',
    upload_user_id INT NOT NULL COMMENT '上传用户ID',
    file_name VARCHAR(255) DEFAULT '' COMMENT '原始文件名',
    file_type VARCHAR(20) DEFAULT 'txt' COMMENT '文件类型：txt, pdf, docx, html, md',
    file_size BIGINT DEFAULT 0 COMMENT '文件大小（字节）',
    chunk_count INT DEFAULT 0 COMMENT '分块数量',
    status ENUM('pending', 'processing', 'completed', 'failed') DEFAULT 'pending' COMMENT '向量化状态：pending待处理，processing处理中，completed已完成，failed失败',
    is_published TINYINT DEFAULT 1 COMMENT '是否发布：1是，0否',
    view_count INT DEFAULT 0 COMMENT '浏览次数',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_category (category_id),
    INDEX idx_upload_user (upload_user_id),
    INDEX idx_status (status),
    FOREIGN KEY (upload_user_id) REFERENCES tb_user(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='知识文档表';

-- --------------------------------------------
-- 4. 文档分块表
-- --------------------------------------------
DROP TABLE IF EXISTS tb_document_chunk;
CREATE TABLE tb_document_chunk (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '分块ID',
    document_id INT NOT NULL COMMENT '所属文档ID',
    chunk_index INT NOT NULL COMMENT '分块序号（从0开始）',
    chunk_content TEXT NOT NULL COMMENT '分块文本内容',
    chunk_vector_id VARCHAR(255) DEFAULT '' COMMENT 'Chroma向量库中的向量ID',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_document_id (document_id),
    FOREIGN KEY (document_id) REFERENCES tb_document(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文档分块表';

-- --------------------------------------------
-- 5. 对话历史表
-- --------------------------------------------
DROP TABLE IF EXISTS tb_chat_history;
CREATE TABLE tb_chat_history (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '对话记录ID',
    user_id INT NOT NULL COMMENT '用户ID',
    session_id VARCHAR(100) DEFAULT '' COMMENT '会话ID，用于区分多轮对话',
    question TEXT NOT NULL COMMENT '用户提问',
    answer TEXT NOT NULL COMMENT 'AI回答',
    sources JSON DEFAULT NULL COMMENT '参考文档来源（JSON数组）',
    feedback TINYINT DEFAULT NULL COMMENT '用户反馈：1有用，0无用',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_user_id (user_id),
    INDEX idx_session_id (session_id),
    INDEX idx_created_at (created_at),
    FOREIGN KEY (user_id) REFERENCES tb_user(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话历史表';

-- --------------------------------------------
-- 6. 系统操作日志表
-- --------------------------------------------
DROP TABLE IF EXISTS tb_system_log;
CREATE TABLE tb_system_log (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '日志ID',
    user_id INT DEFAULT NULL COMMENT '操作用户ID',
    action VARCHAR(100) NOT NULL COMMENT '操作类型：login, logout, upload, delete, query等',
    detail VARCHAR(500) DEFAULT '' COMMENT '操作详情',
    ip_address VARCHAR(50) DEFAULT '' COMMENT '操作IP地址',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '操作时间',
    INDEX idx_user_id (user_id),
    INDEX idx_action (action),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统操作日志表';
