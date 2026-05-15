# 📚 企业内部知识库问答 Agent 系统

基于 RAG（检索增强生成）架构的企业内部知识库智能问答系统，支持多格式文档上传、向量化检索、大模型流式问答、用户管理和数据统计等功能。

## 🏗️ 技术架构

| 层级 | 技术栈 |
|------|--------|
| **前端** | Vue 3 + Vite + Element Plus + Pinia + Vue Router + ECharts |
| **后端** | Python Flask + LangChain + JWT |
| **向量数据库** | ChromaDB（文档嵌入存储与检索） |
| **大模型** | 阿里千问（DashScope API） |
| **关系数据库** | MySQL 8.0 |
| **文档解析** | python-docx（Word）、PyPDF2（PDF） |

## ✨ 核心功能

### 🔐 用户认证
- 用户注册 / 登录
- JWT Token 鉴权
- 角色权限控制（普通用户 / 管理员）
- 密码修改

### 📄 知识库管理
- 文档上传（支持 `.txt`、`.md`、`.docx`、`.pdf` 格式）
- 分类管理（树形结构）
- 文档自动分块与向量化
- 文档检索、浏览、删除
- 重新向量化

### 💬 智能问答
- 基于 RAG 的精准问答
- SSE 流式输出（逐字生成）
- 引用知识库来源
- 对话历史记录
- 回答反馈（有用 / 无用）

### 📊 管理后台
- 仪表盘数据统计（用户数、文档数、问答量）
- 用户管理（角色分配、启用/禁用）
- 操作日志审计
- 文档统计（按分类、状态）
- 问答量趋势图表

## 📁 项目结构

```
wiki/
├── client/                          # 前端项目（Vue 3）
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── main.js                  # 入口文件
│       ├── App.vue                  # 根组件
│       ├── api/index.js             # API 请求封装
│       ├── router/index.js          # 路由配置
│       ├── store/user.js            # Pinia 用户状态管理
│       ├── styles/global.css        # 全局样式
│       ├── components/              # 公共组件
│       │   └── AdminSidebar.vue     # 管理后台侧边栏
│       └── views/                   # 页面视图
│           ├── Login.vue            # 登录页
│           ├── Register.vue         # 注册页
│           ├── KnowledgeList.vue    # 知识库列表
│           ├── QAChat.vue           # 智能问答对话
│           ├── AdminDashboard.vue   # 管理仪表盘
│           ├── AdminUsers.vue       # 用户管理
│           └── AdminLogs.vue        # 操作日志
│
├── server/                          # 后端项目（Flask）
│   ├── app.py                       # 主入口
│   ├── config.py                    # 配置文件
│   ├── requirements.txt             # Python 依赖
│   ├── models/                      # 数据模型层
│   │   ├── __init__.py
│   │   ├── db_connection.py         # 数据库连接池
│   │   ├── user.py                  # 用户模型
│   │   ├── document.py              # 文档 & 分块模型
│   │   └── chat_history.py          # 对话历史 & 日志模型
│   ├── routes/                      # API 路由层
│   │   ├── __init__.py
│   │   ├── auth.py                  # 认证接口
│   │   ├── knowledge.py             # 知识库接口
│   │   ├── qa.py                    # 问答接口
│   │   └── admin.py                 # 管理后台接口
│   ├── services/                    # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── auth_service.py          # 认证服务
│   │   └── rag_service.py           # RAG 检索增强服务
│   ├── sql/                         # 数据库脚本
│   │   ├── init.sql                 # 建表脚本
│   │   └── seed.sql                 # 初始数据
│   ├── files/                       # 示例文档
│   └── chroma_db/                   # Chroma 向量持久化目录
│
└── README.md
```

## 🚀 快速开始

### 环境要求

- **Python** ≥ 3.10
- **Node.js** ≥ 20
- **MySQL** ≥ 8.0
- **npm** / **pnpm**

### 1. 数据库初始化

```bash
# 创建数据库
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS db_wiki DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 导入表结构
mysql -u root -p db_wiki < server/sql/init.sql

# 导入初始数据（可选，含默认管理员账号）
mysql -u root -p db_wiki < server/sql/seed.sql
```

### 2. 后端启动

```bash
cd server

# 安装 Python 依赖
pip install -r requirements.txt

# 启动 Flask 服务（默认 5000 端口）
python app.py
```

### 3. 前端启动

```bash
cd client

# 安装依赖
npm install

# 启动开发服务器（默认 5173 端口）
npm run dev
```

### 4. 访问系统

- 前端地址：`http://localhost:5173`
- 后端 API 地址：`http://localhost:5000`
- 默认管理员账号：`admin` / `123456`

## ⚙️ 环境配置

后端配置通过环境变量管理，核心配置项位于 `server/config.py`：

| 环境变量 | 说明 | 默认值 |
|---------|------|--------|
| `MYSQL_HOST` | 数据库地址 | `127.0.0.1` |
| `MYSQL_PORT` | 数据库端口 | `3306` |
| `MYSQL_USER` | 数据库用户 | `root` |
| `MYSQL_PASSWORD` | 数据库密码 | `123456` |
| `MYSQL_DATABASE` | 数据库名 | `db_wiki` |
| `DASHSCOPE_API_KEY` | 阿里千问 API Key | （需自行配置） |
| `LLM_MODEL_NAME` | 大模型名称 | `qwen-plus` |
| `EMBEDDING_MODEL_NAME` | 嵌入模型名称 | `text-embedding-v2` |
| `SECRET_KEY` | JWT 签名密钥 | （默认值用于开发） |
| `PORT` | Flask 服务端口 | `5000` |

> ⚠️ 生产环境请务必修改 `SECRET_KEY` 和 `DASHSCOPE_API_KEY`。

## 📡 API 接口概览

### 认证模块 `/api/auth`

| 方法 | 路径 | 说明 | 鉴权 |
|------|------|------|------|
| POST | `/api/auth/login` | 用户登录 | 否 |
| POST | `/api/auth/register` | 用户注册 | 否 |
| GET | `/api/auth/userinfo` | 获取当前用户信息 | JWT |
| POST | `/api/auth/change-password` | 修改密码 | JWT |

### 知识库模块 `/api/knowledge`

| 方法 | 路径 | 说明 | 鉴权 |
|------|------|------|------|
| GET | `/api/knowledge/categories` | 获取分类列表 | JWT |
| POST | `/api/knowledge/categories` | 创建分类 | 管理员 |
| DELETE | `/api/knowledge/categories/:id` | 删除分类 | 管理员 |
| GET | `/api/knowledge/documents` | 文档列表（分页/搜索） | JWT |
| GET | `/api/knowledge/documents/:id` | 文档详情 | JWT |
| POST | `/api/knowledge/documents/upload` | 上传文档 | 管理员 |
| DELETE | `/api/knowledge/documents/:id` | 删除文档 | 管理员 |
| POST | `/api/knowledge/documents/:id/re-vectorize` | 重新向量化 | 管理员 |

### 问答模块 `/api/qa`

| 方法 | 路径 | 说明 | 鉴权 |
|------|------|------|------|
| POST | `/api/qa/ask` | RAG 问答（SSE 流式） | JWT |
| GET | `/api/qa/history` | 我的对话历史 | JWT |
| POST | `/api/qa/feedback` | 回答反馈 | JWT |
| GET | `/api/qa/vector-stats` | 向量库统计 | JWT |

### 管理后台 `/api/admin`

| 方法 | 路径 | 说明 | 鉴权 |
|------|------|------|------|
| GET | `/api/admin/dashboard` | 仪表盘统计 | 管理员 |
| GET | `/api/admin/users` | 用户列表 | 管理员 |
| PUT | `/api/admin/users/:id` | 更新用户 | 管理员 |
| DELETE | `/api/admin/users/:id` | 删除用户 | 管理员 |
| GET | `/api/admin/history` | 全平台对话历史 | 管理员 |
| GET | `/api/admin/logs` | 操作日志 | 管理员 |

## 🧠 RAG 工作流程

```
用户提问 → 问题向量化 → ChromaDB 相似度检索 → 召回 Top-K 文档块
    → 构建 Prompt（系统提示 + 上下文 + 用户问题）
    → 千问大模型流式生成 → SSE 推送回答 → 存储对话记录
```

- **文档分块大小**：500 字符（可配置 `CHUNK_SIZE`）
- **分块重叠**：50 字符（可配置 `CHUNK_OVERLAP`）
- **检索数量**：Top-3（可配置 `RETRIEVAL_TOP_K`）

## 🛠️ 开发相关

```bash
# 前端构建
cd client && npm run build

# 前端代码检查（如有 ESLint 配置）
cd client && npm run lint
```

## 📄 License

MIT License
