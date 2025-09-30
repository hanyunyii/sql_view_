# SQL View Docker 部署指南

本文档介绍如何在 Linux 服务器上使用 Docker 部署 SQL View 应用。

## 目录

- [环境准备](#环境准备)
- [配置说明](#配置说明)
- [部署步骤](#部署步骤)
- [服务管理](#服务管理)
- [故障排除](#故障排除)
- [维护运维](#维护运维)

---

## 环境准备

### 1. 系统要求

- 操作系统：Linux（推荐 Ubuntu 20.04+ 或 CentOS 7+）
- 内存：最少 2GB RAM
- 磁盘：最少 10GB 可用空间
- 网络：稳定的网络连接（访问外网）

### 2. 安装 Docker 和 Docker Compose

#### Ubuntu/Debian

```bash
# 更新软件包索引
sudo apt-get update

# 安装依赖包
sudo apt-get install -y ca-certificates curl gnupg lsb-release

# 添加 Docker 官方 GPG 密钥
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# 添加 Docker 软件源
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 安装 Docker Engine
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 验证安装
docker --version
docker compose version
```

#### CentOS/RHEL

```bash
# 卸载旧版本
sudo yum remove docker docker-client docker-client-latest docker-common docker-latest docker-latest-logrotate docker-logrotate docker-engine

# 安装 yum-utils
sudo yum install -y yum-utils

# 添加 Docker 软件源
sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo

# 安装 Docker Engine
sudo yum install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 启动 Docker 服务
sudo systemctl start docker
sudo systemctl enable docker

# 验证安装
docker --version
docker compose version
```

### 3. 配置 Docker 用户权限

```bash
# 将当前用户添加到 docker 用户组（避免每次使用 sudo）
sudo usermod -aG docker $USER

# 重新登录或运行以下命令使权限生效
newgrp docker
```

---

## 配置说明

### 1. 获取项目代码

将项目代码上传到 Linux 服务器，可以通过以下方式：

#### 方法 1：使用 Git（推荐）

```bash
# 克隆项目
git clone <your-repository-url>
cd sql_view
```

#### 方法 2：使用 SCP 上传

```bash
# 从本地机器上传
scp -r /path/to/sql_view user@server:/path/to/destination
```

#### 方法 3：使用 SFTP 工具

使用 FileZilla、WinSCP 等工具上传项目目录。

### 2. 创建环境配置文件

在项目根目录创建 `.env` 文件：

```bash
cd sql_view
nano .env
```

配置以下环境变量（根据实际情况修改）：

```env
# 数据库配置
DB_HOST=8.138.227.16
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_database_password
DB_NAME=sql_view

# JWT 密钥（生产环境请使用安全的随机字符串）
SECRET_KEY=your-very-secure-secret-key-at-least-32-characters-long

# CORS 配置（根据实际域名和端口配置）
BACKEND_CORS_ORIGINS=http://your-server-ip:3000,http://your-domain.com
```

**重要提示：**
- `DB_PASSWORD`：请设置正确的数据库密码
- `SECRET_KEY`：生产环境请使用安全密钥（可以使用以下命令生成）：
  ```bash
  openssl rand -hex 32
  ```
- `BACKEND_CORS_ORIGINS`：配置允许访问的前端域名和端口

### 3. 创建必要的目录

```bash
mkdir -p storage/sql storage/json storage/html logs
```

---

## 部署步骤

### 1. 构建和启动服务

```bash
# 构建镜像并启动服务（首次部署）
docker compose up -d --build

# 或分步执行
docker compose build    # 构建镜像
docker compose up -d    # 启动服务
```

### 2. 检查服务状态

```bash
# 查看所有容器状态
docker compose ps

# 正常情况下应该看到：
# NAME                  IMAGE                      STATUS
# sql-view-backend      sql_view-backend          Up (healthy)
# sql-view-frontend     sql_view-frontend         Up
```

### 3. 查看日志

```bash
# 查看所有服务日志
docker compose logs

# 查看特定服务日志
docker compose logs backend
docker compose logs frontend

# 实时查看日志
docker compose logs -f
```

### 4. 验证部署

#### 检查后端服务

```bash
# 健康检查
curl http://localhost:8000/health

# 应该返回：{"status":"ok"}

# API 测试
curl http://localhost:8000/

# 应该返回 API 文档
```

#### 检查前端服务

在浏览器中访问：`http://your-server-ip:3000`

---

## 服务管理

### 启动服务

```bash
docker compose up -d
```

### 停止服务

```bash
docker compose stop
```

### 重启服务

```bash
# 重启所有服务
docker compose restart

# 重启特定服务
docker compose restart backend
docker compose restart frontend
```

### 停止并删除服务

```bash
docker compose down

# 同时删除数据卷（谨慎操作）
docker compose down -v
```

### 查看资源使用

```bash
# 查看容器资源使用情况
docker stats

# 查看容器详细信息
docker compose ps -a
```

---

## 故障排除

### 1. 容器启动失败

```bash
# 查看详细日志
docker compose logs backend
docker compose logs frontend

# 查看容器状态
docker compose ps -a

# 进入容器调试
docker compose exec backend bash
docker compose exec frontend sh
```

### 2. 端口冲突

如果默认端口 3000 或 8000 被占用：

```bash
# 查看端口占用
sudo netstat -tlnp | grep :3000
sudo netstat -tlnp | grep :8000

# 修改 docker-compose.yml 中的端口映射
# 例如：将 "3000:3000" 改为 "3001:3000"
```

### 3. 数据库连接问题

```bash
# 测试数据库连接
docker compose exec backend python -c "
import pymysql
try:
    conn = pymysql.connect(
        host='8.138.227.16',
        port=3306,
        user='root',
        password='your_password',
        database='sql_view'
    )
    print('数据库连接成功')
    conn.close()
except Exception as e:
    print(f'数据库连接失败: {e}')
"
```

### 4. 前端无法访问后端

- 检查 `.env` 文件中的 `BACKEND_CORS_ORIGINS` 配置
- 确保防火墙允许 8000 端口
- 检查后端服务健康状态：`docker compose ps`

### 5. 查看容器内部文件

```bash
# 查看容器内部文件
docker compose exec backend ls -la /app

# 查看配置文件
docker compose exec backend cat /app/backend/core/config.py
```

---

## 维护运维

### 1. 更新应用

```bash
# 获取最新代码（使用 Git）
git pull origin main

# 重新构建并启动
docker compose up -d --build
```

### 2. 备份数据

```bash
# 备份存储目录
tar -czf backup-storage-$(date +%Y%m%d).tar.gz storage

# 备份日志
tar -czf backup-logs-$(date +%Y%m%d).tar.gz logs

# 备份数据库（如果数据库在服务器上）
mysqldump -h 8.138.227.16 -u root -p sql_view > backup-db-$(date +%Y%m%d).sql
```

### 3. 清理无用资源

```bash
# 清理无用镜像
docker image prune -a

# 清理无用容器
docker container prune

# 清理所有无用资源（包括数据卷）
docker system prune -a
```

### 4. 查看镜像版本

```bash
docker images | grep sql_view
```

### 5. 单独重启服务

```bash
# 重新构建后端
docker compose up -d --build backend

# 重新构建前端
docker compose up -d --build frontend
```

---

## 生产环境最佳实践

### 1. 使用 Nginx 代理

建议在生产环境使用 Nginx 作为反向代理：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 前端
    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }

    # 后端 API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 2. 配置 SSL 证书（HTTPS）

```bash
# 安装 Certbot
sudo apt-get install certbot python3-certbot-nginx

# 获取证书
sudo certbot --nginx -d your-domain.com

# 自动续期
sudo certbot renew --dry-run
```

### 3. 配置防火墙

```bash
# UFW（Ubuntu）
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# FirewallD（CentOS）
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

### 4. 配置自动启动

```bash
# Docker 服务自动启动
sudo systemctl enable docker

# 容器自动重启（在 docker-compose.yml 中配置）
# restart: unless-stopped
```

### 5. 日志轮转管理

```bash
# 配置日志轮转
sudo nano /etc/logrotate.d/sql-view

# 添加以下内容：
/path/to/sql_view/logs/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
}
```

---

## 常见 FAQ

### Q1: 如何修改服务端口？

修改 `docker-compose.yml` 中的端口映射：

```yaml
services:
  backend:
    ports:
      - "8080:8000"  # 将外部端口改为 8080
  frontend:
    ports:
      - "3001:3000"  # 将外部端口改为 3001
```

### Q2: 如何查看实时日志？

```bash
docker compose logs -f --tail=100
```

### Q3: 如何进入容器调试？

```bash
# 后端容器
docker compose exec backend bash

# 前端容器
docker compose exec frontend sh
```

### Q4: 如何修改环境变量？

1. 编辑 `.env` 文件
2. 重启服务：`docker compose up -d`

### Q5: 数据会丢失吗？

不会。`storage` 和 `logs` 目录已经映射到宿主机，重启容器不会影响数据。

---

## 技术支持

如遇到其他问题，请联系：

1. Docker 和 Docker Compose 官方文档
2. 项目仓库 Issues 页面
3. 防火墙和网络配置检查
4. 查看系统资源是否充足

---

**文档版本：** 1.0
**最后更新：** 2025-09-30