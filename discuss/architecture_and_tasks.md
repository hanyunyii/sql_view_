# SQL View 项目架构设计与开发任务

## 启动命令
```sybase
.venv/bin/python -m uvicorn backend.main:app --host  0.0.0.0 --port 8000 --reload
```
## 一、项目概述

**项目名称**: SQL View - SQL 数据库可视化分析工具

**核心功能**: 导入 SQL 脚本，自动分析数据库表结构、字段信息、表关系，并生成可视化的 HTML 报告。

**技术栈建议**:
- 后端: Python + FastAPI
- 前端: Next.js 15.4 + React 19 + Tailwind CSS v4
- 数据库: MySQL 5.7+ (存储用户数据和分析结果)

---

## 二、系统架构图

```
┌─────────────────────────────────────────────────────────┐
│                    前端层 (Next.js)                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐│
│  │ 登录页面 │  │ 上传页面 │  │ 分析列表 │  │ 可视化页 ││
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘│
└─────────────────────────────────────────────────────────┘
                          ↕ HTTP/REST API
┌─────────────────────────────────────────────────────────┐
│                  后端层 (Python/FastAPI)                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐│
│  │ 用户认证 │  │ 文件管理 │  │ SQL解析  │  │ 报告生成 ││
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘│
└─────────────────────────────────────────────────────────┘
                          ↕
┌─────────────────────────────────────────────────────────┐
│                  数据层 (MySQL)                           │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐               │
│  │ 用户表   │  │ 项目表   │  │ 分析结果 │               │
│  └──────────┘  └──────────┘  └──────────┘               │
└─────────────────────────────────────────────────────────┘
                          ↕
┌─────────────────────────────────────────────────────────┐
│                  文件存储层                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐               │
│  │ 原始SQL  │  │ 分析JSON │  │ 生成HTML │               │
│  └──────────┘  └──────────┘  └──────────┘               │
└─────────────────────────────────────────────────────────┘
```

---

## 三、数据库设计

### 3.1 用户表 (users)
```sql
CREATE TABLE `users` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '用户ID',
  `username` VARCHAR(50) NOT NULL COMMENT '用户名',
  `password_hash` VARCHAR(255) NOT NULL COMMENT '密码哈希',
  `email` VARCHAR(100) DEFAULT NULL COMMENT '邮箱',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`),
  KEY `idx_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';
```

### 3.2 项目表 (projects)
```sql
CREATE TABLE `projects` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '项目ID',
  `user_id` INT UNSIGNED NOT NULL COMMENT '用户ID',
  `project_name` VARCHAR(100) NOT NULL COMMENT '项目名称',
  `description` TEXT COMMENT '项目描述',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_user_id` (`user_id`),
  KEY `idx_created_at` (`created_at`),
  CONSTRAINT `fk_projects_user_id` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='项目表';
```

### 3.3 分析记录表 (analyses)
```sql
CREATE TABLE `analyses` (
  `id` INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '分析记录ID',
  `project_id` INT UNSIGNED NOT NULL COMMENT '项目ID',
  `original_sql_filename` VARCHAR(255) NOT NULL COMMENT '原始SQL文件名',
  `original_sql_path` VARCHAR(500) NOT NULL COMMENT '原始SQL文件路径',
  `parsed_json_path` VARCHAR(500) NOT NULL COMMENT '解析后的JSON文件路径',
  `generated_html_path` VARCHAR(500) NOT NULL COMMENT '生成的HTML文件路径',
  `table_count` INT UNSIGNED DEFAULT 0 COMMENT '表数量',
  `field_count` INT UNSIGNED DEFAULT 0 COMMENT '字段数量',
  `relationship_count` INT UNSIGNED DEFAULT 0 COMMENT '关系数量',
  `status` ENUM('pending', 'analyzing', 'completed', 'failed') NOT NULL DEFAULT 'pending' COMMENT '状态',
  `error_message` TEXT COMMENT '错误信息',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `completed_at` TIMESTAMP NULL DEFAULT NULL COMMENT '完成时间',
  PRIMARY KEY (`id`),
  KEY `idx_project_id` (`project_id`),
  KEY `idx_status` (`status`),
  KEY `idx_created_at` (`created_at`),
  CONSTRAINT `fk_analyses_project_id` FOREIGN KEY (`project_id`) REFERENCES `projects` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='分析记录表';
```

**数据库初始化脚本**: 详见 `scripts/init_db.sql`

---

## 四、开发任务清单

### 阶段一：项目初始化与基础架构 (2-3天)

#### 任务 1.1: 创建项目目录结构 ✅
- [x] 创建 Python 后端项目目录 (backend/)
- [x] 创建 Next.js 前端项目目录 (frontend/)
- [x] 创建共享配置目录 (config/)
- [x] 创建文档目录 (docs/)
- [x] 创建脚本目录 (scripts/)
- [x] 创建日志目录 (logs/)
- [x] 创建文件存储目录 (storage/sql, storage/json, storage/html)

#### 任务 1.2: 后端环境搭建 ✅
- [x] 初始化 Python 虚拟环境 (.venv)
- [x] 安装 FastAPI 及相关依赖 (fastapi, uvicorn, sqlalchemy, pydantic)
- [x] 安装 SQL 解析库 (sqlparse, sqlglot)
- [x] 配置 requirements.txt
- [x] 编写 backend/main.py 入口文件
- [x] 配置 CORS 中间件

#### 任务 1.3: 前端环境搭建 ✅
- [x] 初始化 Next.js 15.5 项目 (使用 App Router)
- [x] 安装 Tailwind CSS v4
- [x] 配置 TypeScript (tsconfig.json)
- [x] 配置环境变量 (.env.local)
- [x] 安装 HTTP 客户端库 (axios + zustand)
- [x] 创建 API 客户端封装
- [x] 创建全局状态管理

#### 任务 1.4: 数据库初始化 ✅
- [x] 创建 MySQL 数据库 (sql_view)
- [x] 编写数据库初始化脚本 (scripts/init_db.sql)
- [x] 实现 users 表创建
- [x] 实现 projects 表创建
- [x] 实现 analyses 表创建
- [x] 添加测试数据和统计视图
- [x] 配置 Python 数据库连接 (SQLAlchemy + PyMySQL)
- [x] 创建数据模型 (User, Project, Analysis)

#### 任务 1.5: 日志系统配置 ✅
- [x] 配置 Python logging 模块
- [x] 实现文件日志输出 (logs/ 目录)
- [x] 实现日志轮转策略
- [x] 配置不同级别的日志 (DEBUG, INFO, ERROR)
- [x] 编写后端启动/停止脚本

---

### 阶段二：用户认证模块 (2天) ✅

#### 任务 2.1: 后端认证 API ✅
- [x] 实现用户注册接口 (POST /api/auth/register)
- [x] 实现用户登录接口 (POST /api/auth/login)
- [x] 实现密码哈希加密 (bcrypt)
- [x] 实现 JWT Token 生成
- [x] 实现 Token 验证中间件
- [x] 实现用户信息查询接口 (GET /api/auth/me)
- [x] 创建 Pydantic Schemas (数据验证模型)
- [x] 创建 .env 配置文件
- [ ] 编写认证相关单元测试

#### 任务 2.2: 前端登录页面 ✅
- [x] 创建登录页面组件 (app/login/page.tsx)
- [x] 实现登录表单 (用户名、密码)
- [x] 实现表单验证
- [x] 实现登录 API 调用
- [x] 实现 Token 本地存储 (localStorage)
- [x] 实现登录状态管理 (Zustand)
- [x] 实现登录后跳转逻辑

#### 任务 2.3: 前端注册页面 ✅
- [x] 创建注册页面组件 (app/register/page.tsx)
- [x] 实现注册表单 (用户名、密码、邮箱)
- [x] 实现表单验证 (密码强度、邮箱格式)
- [x] 实现注册 API 调用
- [x] 实现注册成功后自动登录

#### 任务 2.4: 认证路由保护 ✅
- [x] 实现前端路由守卫（在页面组件中）
- [x] 保护需要登录的页面
- [x] 实现未登录时重定向到登录页
- [x] 实现 Token 过期自动登出（axios 拦截器）

---

### 阶段三：SQL 文件上传与管理 (2-3天) ✅

#### 任务 3.1: 后端文件上传 API ✅
- [x] 实现文件上传接口 (POST /api/projects/{project_id}/upload)
- [x] 实现文件类型验证 (.sql 文件)
- [x] 实现文件大小限制 (50MB)
- [x] 实现文件存储到 storage/sql/ 目录
- [x] 生成唯一文件名 (UUID + timestamp)
- [x] 保存上传记录到数据库
- [x] 创建文件处理工具模块
- [ ] 编写文件上传测试

#### 任务 3.2: 项目管理 API ✅
- [x] 实现创建项目接口 (POST /api/projects)
- [x] 实现项目列表查询接口 (GET /api/projects)
- [x] 实现项目详情查询接口 (GET /api/projects/{id})
- [x] 实现项目更新接口 (PUT /api/projects/{id})
- [x] 实现项目删除接口 (DELETE /api/projects/{id})
- [x] 实现按用户过滤项目

#### 任务 3.3: 前端项目列表页面 ✅
- [x] 创建项目列表页面 (app/projects/page.tsx)
- [x] 实现项目卡片展示
- [x] 显示项目名称、创建时间、描述
- [x] 实现项目创建模态框
- [x] 实现项目详情跳转
- [x] 实现空状态提示
- [x] 实现用户退出登录
- [x] 创建前端启动脚本

#### 任务 3.4: 前端上传页面 ✅
- [x] 创建项目详情页面 (app/projects/[id]/page.tsx)
- [x] 实现 SQL 文件拖拽上传组件
- [x] 实现文件选择上传
- [x] 实现上传进度条
- [x] 实现上传成功提示
- [x] 实现项目删除功能
- [x] 实现分析记录列表展示
- [x] 添加获取分析记录 API (GET /api/projects/{id}/analyses)

---

### 阶段四：SQL 解析与分析引擎 (3-4天) ✅

#### 任务 4.1: SQL 解析器实现 ✅
- [x] 创建 SQL 解析核心模块 (backend/parser/sql_parser.py)
- [x] 实现 CREATE TABLE 语句解析
- [x] 提取表名、表注释
- [x] 提取字段名、字段类型、字段注释
- [x] 识别主键约束 (PRIMARY KEY)
- [x] 识别非空约束 (NOT NULL)
- [x] 识别默认值 (DEFAULT)
- [x] 处理多种 SQL 方言 (使用 sqlparse)

#### 任务 4.2: 表关系分析器 ✅
- [x] 创建关系分析模块 (backend/parser/relationship_analyzer.py)
- [x] 识别外键关系 (FOREIGN KEY)
- [x] 基于字段命名推断隐式关系
  - [x] ID 字段匹配 (如 user_id 关联到 users.id)
  - [x] 相同字段名匹配
- [x] 计算关系强度 (强/中/弱)
  - [x] 显式外键: 强关联
  - [x] 命名匹配且类型一致: 中等关联
  - [x] 仅命名相似: 弱关联
- [x] 生成关系图数据结构

#### 任务 4.3: 字段映射生成器 ✅
- [x] 创建字段映射模块 (backend/parser/field_mapper.py)
- [x] 实现中文字段名到英文的映射规则
- [x] 生成字段双语对照数据
- [x] 支持常见字段名自动映射

#### 任务 4.4: 分析结果数据结构设计 ✅
- [x] 设计统一的 JSON 数据格式
- [x] 包含数据库基本信息 (database_name, table_count, field_count)
- [x] 包含表结构信息 (tables 数组)
- [x] 包含字段详情 (fields 数组)
- [x] 包含关系信息 (relationships 数组)
- [x] 包含字段映射 (field_mappings 对象)
- [x] 编写数据结构验证 (Pydantic Schema)

#### 任务 4.5: 分析任务接口 ✅
- [x] 实现分析任务触发接口 (POST /api/projects/{project_id}/analyses/{analysis_id}/analyze)
- [x] 读取上传的 SQL 文件
- [x] 调用 SQL 解析器
- [x] 调用关系分析器
- [x] 调用字段映射生成器
- [x] 保存分析结果为 JSON 文件 (storage/json/)
- [x] 更新数据库中的分析记录
- [x] 返回分析结果摘要
- [x] 使用后台任务异步执行分析

---

### 阶段五：HTML 报告生成器 (2-3天) ✅

#### 任务 5.1: HTML 模板设计 ✅
- [x] 参考现有 ygt_database_enhanced.html 设计新模板
- [x] 简化 CSS 样式 (保留核心可视化功能)
- [x] 实现响应式布局
- [x] 设计表格卡片展示
- [x] 设计搜索和过滤功能

#### 任务 5.2: 报告生成器实现 ✅
- [x] 创建报告生成模块 (backend/generator/html_generator.py)
- [x] 读取 JSON 分析结果
- [x] 使用 Jinja2 模板引擎渲染 HTML
- [x] 注入数据库统计信息
- [x] 注入表结构数据
- [x] 注入关系数据
- [x] 生成完整的 HTML 文件 (storage/html/)

#### 任务 5.3: 报告生成接口 ✅
- [x] 实现报告生成接口 (POST /api/projects/{project_id}/analyses/{analysis_id}/generate-report)
- [x] 读取分析结果 JSON
- [x] 调用 HTML 生成器
- [x] 保存生成的 HTML 文件
- [x] 更新数据库中的分析记录
- [x] 使用后台任务异步生成报告

#### 任务 5.4: 静态文件服务 ✅
- [x] 配置 FastAPI 静态文件挂载
- [x] 提供 HTML 文件访问接口 (GET /storage/html/{filename})
- [x] 自动创建 storage/html 目录

---

### 阶段六：前端可视化页面 (2-3天) ✅

#### 任务 6.1: 项目详情页面 ✅
- [x] 创建项目详情页面 (app/projects/[id]/page.tsx)
- [x] 显示项目基本信息
- [x] 显示所有分析记录列表
- [x] 每条分析记录显示:
  - [x] 原始 SQL 文件名
  - [x] 分析时间
  - [x] 表数量、字段数量、关系数量
  - [x] 操作按钮 (查看数据、生成报告、查看报告)

#### 任务 6.2: 分析触发功能 ✅
- [x] 添加"开始分析"按钮
- [x] 调用分析接口
- [x] 显示分析进度 (加载动画)
- [x] 自动刷新获取分析结果
- [x] 显示分析结果摘要

#### 任务 6.3: 报告生成与查看功能 ✅
- [x] 添加"生成报告"按钮
- [x] 调用报告生成接口
- [x] 添加"查看报告"按钮
- [x] 在新窗口打开 HTML 报告

#### 任务 6.4: 其他功能 ✅
- [x] 实现 HTML 报告下载按钮
- [x] 实现原始 SQL 文件下载
- [x] 实现 JSON 分析结果下载

---

### 阶段七：优化与完善 (2天)

#### 任务 7.1: 错误处理 ✅
- [x] 统一后端错误响应格式 (backend/core/exceptions.py)
- [x] 前端错误提示组件 (Toast) - 已存在
- [x] 注册全局异常处理器
- [ ] 处理文件上传失败
- [ ] 处理 SQL 解析失败
- [ ] 处理网络请求超时

#### 任务 7.2: 性能优化 ✅
- [x] SQL 解析异步处理 (使用后台任务队列) - 已实现
- [x] 智能轮询优化 (防止卡顿)
- [x] 搜索性能优化 (防抖+缓存)
- [x] 前端列表分页加载 (components/Pagination.tsx)
- [ ] 大文件上传分片处理
- [ ] 图片和资源懒加载

#### 任务 7.3: 用户体验优化 ✅
- [x] 添加加载动画 (components/Loading.tsx)
- [x] 添加空状态提示 (components/EmptyState.tsx)
- [x] 添加操作确认对话框 (components/ConfirmDialog.tsx)
- [x] 添加Toast通知组件
- [x] 实时状态显示和已用时间
- [x] 实现暗色模式 (store/theme.ts + components/ThemeToggle.tsx)
- [ ] 优化表单验证提示 

#### 任务 7.4: 测试
- [ ] 编写后端单元测试 (pytest)
- [ ] 编写 API 集成测试
- [ ] 前端组件测试 (Jest + React Testing Library)
- [ ] 端到端测试 (Playwright 或 Cypress)
- [ ] 测试不同 SQL 方言解析

---

### 阶段八：部署与文档 (1天)

#### 任务 8.1: 文档编写
- [ ] 编写 README.md (项目介绍、安装步骤)
- [ ] 编写 API 文档 (使用 FastAPI 自动生成)
- [ ] 编写用户使用手册 (docs/user_guide.md)
- [ ] 编写开发者文档 (docs/developer_guide.md)
- [ ] 编写部署文档 (docs/deployment.md)

#### 任务 8.2: Docker 容器化
- [ ] 编写后端 Dockerfile
- [ ] 编写前端 Dockerfile
- [ ] 编写 docker-compose.yml
- [ ] 测试容器化部署

---

## 五、技术难点与解决方案

### 5.1 SQL 方言兼容性
**难点**: 不同数据库 (Oracle, MySQL, PostgreSQL) 的 SQL 语法差异

**解决方案**:
- 使用 `sqlglot` 库进行跨方言 SQL 解析
- 实现方言检测器自动识别 SQL 类型
- 提供手动指定方言选项

### 5.2 隐式关系推断准确性
**难点**: 基于字段名推断表关系可能不准确

**解决方案**:
- 设置明确的匹配规则优先级
- 提供关系强度评分 (0-100)
- 允许用户手动调整关系

### 5.3 大文件处理性能
**难点**: 大型 SQL 文件 (>10MB) 解析耗时长

**解决方案**:
- 使用流式解析避免全文件加载
- 使用异步任务队列 (Celery 或 FastAPI BackgroundTasks)
- 显示实时进度条

### 5.4 前端大量数据渲染
**难点**: 数百个表和字段的可视化会导致页面卡顿

**解决方案**:
- 实现虚拟滚动 (react-window)
- 表格卡片按需加载
- 搜索过滤减少渲染数量

---

## 六、预期交付物

1. **前端应用** (Next.js)
   - 登录/注册页面
   - 项目管理页面
   - SQL 文件上传页面
   - 可视化报告页面

2. **后端 API** (FastAPI)
   - 用户认证接口
   - 项目管理接口
   - SQL 解析接口
   - 报告生成接口

3. **数据库** (SQLite)
   - 初始化脚本
   - 数据表结构

4. **分析工具**
   - SQL 解析器
   - 关系分析器
   - HTML 报告生成器

5. **文档**
   - 项目 README
   - API 文档
   - 用户手册
   - 开发者文档

6. **脚本**
   - 启动/停止脚本
   - 数据库初始化脚本
   - 测试脚本

---

## 七、时间估算

| 阶段 | 预计时间 | 累计时间 |
|------|---------|---------|
| 阶段一: 项目初始化 | 2-3天 | 3天 |
| 阶段二: 用户认证 | 2天 | 5天 |
| 阶段三: 文件上传 | 2-3天 | 8天 |
| 阶段四: SQL 解析 | 3-4天 | 12天 |
| 阶段五: 报告生成 | 2-3天 | 15天 |
| 阶段六: 前端可视化 | 2-3天 | 18天 |
| 阶段七: 优化完善 | 2天 | 20天 |
| 阶段八: 部署文档 | 1天 | 21天 |

**总计**: 约 3-4 周 (按每天工作 6-8 小时计算)

---

## 八、后续扩展方向

1. **多用户协作**: 支持项目共享和权限管理
2. **版本管理**: 保留每次分析的历史版本
3. **导出格式**: 支持导出为 PDF、Markdown、Excel
4. **AI 辅助**: 使用 LLM 生成表关系描述和优化建议
5. **实时数据库连接**: 直接连接数据库而不是导入 SQL 文件
6. **可视化增强**: 提供 ER 图、流程图等更丰富的图形化展示