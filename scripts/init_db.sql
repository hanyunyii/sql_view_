-- SQL View 数据库初始化脚本
-- 数据库类型: MySQL 5.7+
-- 字符集: utf8mb4
-- 排序规则: utf8mb4_unicode_ci

-- ============================================
-- 1. 创建数据库
-- ============================================
CREATE DATABASE IF NOT EXISTS `sql_view`
DEFAULT CHARACTER SET utf8mb4
DEFAULT COLLATE utf8mb4_unicode_ci;

USE `sql_view`;

-- ============================================
-- 2. 用户表 (users)
-- ============================================
DROP TABLE IF EXISTS `users`;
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

-- ============================================
-- 3. 项目表 (projects)
-- ============================================
DROP TABLE IF EXISTS `projects`;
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

-- ============================================
-- 4. 分析记录表 (analyses)
-- ============================================
DROP TABLE IF EXISTS `analyses`;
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

-- ============================================
-- 5. 插入测试数据 (可选)
-- ============================================
-- 插入测试用户 (密码: admin123, 已使用bcrypt加密)
INSERT INTO `users` (`username`, `password_hash`, `email`) VALUES
('admin', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5yCpJN.KZhkp2', 'admin@example.com'),
('test_user', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5yCpJN.KZhkp2', 'test@example.com');

-- 插入测试项目
INSERT INTO `projects` (`user_id`, `project_name`, `description`) VALUES
(1, 'YGT医共体数据库', '医院管理系统数据库结构分析'),
(1, '测试项目', '用于测试的示例项目');

-- ============================================
-- 6. 创建视图 (可选)
-- ============================================
-- 项目统计视图
DROP VIEW IF EXISTS `v_project_stats`;
CREATE VIEW `v_project_stats` AS
SELECT
  p.id AS project_id,
  p.project_name,
  p.user_id,
  u.username,
  COUNT(a.id) AS analysis_count,
  SUM(CASE WHEN a.status = 'completed' THEN 1 ELSE 0 END) AS completed_count,
  SUM(CASE WHEN a.status = 'failed' THEN 1 ELSE 0 END) AS failed_count,
  MAX(a.created_at) AS last_analysis_time,
  p.created_at,
  p.updated_at
FROM `projects` p
LEFT JOIN `analyses` a ON p.id = a.project_id
LEFT JOIN `users` u ON p.user_id = u.id
GROUP BY p.id, p.project_name, p.user_id, u.username, p.created_at, p.updated_at;

-- 用户统计视图
DROP VIEW IF EXISTS `v_user_stats`;
CREATE VIEW `v_user_stats` AS
SELECT
  u.id AS user_id,
  u.username,
  u.email,
  COUNT(DISTINCT p.id) AS project_count,
  COUNT(a.id) AS analysis_count,
  u.created_at,
  u.updated_at
FROM `users` u
LEFT JOIN `projects` p ON u.id = p.user_id
LEFT JOIN `analyses` a ON p.id = a.project_id
GROUP BY u.id, u.username, u.email, u.created_at, u.updated_at;

-- ============================================
-- 7. 创建存储过程 (可选)
-- ============================================
DELIMITER //

-- 清理过期的失败分析记录 (保留最近30天)
DROP PROCEDURE IF EXISTS `sp_cleanup_old_failed_analyses`//
CREATE PROCEDURE `sp_cleanup_old_failed_analyses`()
BEGIN
  DECLARE deleted_count INT DEFAULT 0;

  DELETE FROM `analyses`
  WHERE `status` = 'failed'
    AND `created_at` < DATE_SUB(NOW(), INTERVAL 30 DAY);

  SET deleted_count = ROW_COUNT();
  SELECT deleted_count AS deleted_records;
END//

DELIMITER ;

-- ============================================
-- 8. 数据库信息查询
-- ============================================
-- 查看所有表
SHOW TABLES;

-- 查看表结构
DESC `users`;
DESC `projects`;
DESC `analyses`;

-- 查看索引
SHOW INDEX FROM `users`;
SHOW INDEX FROM `projects`;
SHOW INDEX FROM `analyses`;