-- =============================================================
-- 停车场管理系统 — MySQL 数据库初始化脚本
-- 版本: v1.0
-- 日期: 2026-06-24
-- 字符集: utf8mb4
-- =============================================================

-- 创建数据库
CREATE DATABASE IF NOT EXISTS parking_system
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

USE parking_system;

-- =============================================================
-- 1. owners — 业主车辆表
-- =============================================================
CREATE TABLE IF NOT EXISTS owners (
    id          INT           AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    plate_number VARCHAR(20)  NOT NULL UNIQUE              COMMENT '车牌号',
    owner_name  VARCHAR(50)   NOT NULL                     COMMENT '车主姓名',
    phone       VARCHAR(20)   DEFAULT NULL                 COMMENT '联系电话',
    created_at  DATETIME      DEFAULT CURRENT_TIMESTAMP    COMMENT '创建时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='业主车辆表';

-- =============================================================
-- 2. parking_records — 停车记录表
-- =============================================================
CREATE TABLE IF NOT EXISTS parking_records (
    id               INT           AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    plate_number     VARCHAR(20)   NOT NULL                    COMMENT '车牌号',
    enter_image_path VARCHAR(500)  DEFAULT NULL                COMMENT '入场图片存储路径',
    exit_image_path  VARCHAR(500)  DEFAULT NULL                COMMENT '出场图片存储路径',
    is_owner         TINYINT(1)    DEFAULT 0                   COMMENT '是否业主 (0=临停, 1=业主)',
    enter_time       DATETIME      DEFAULT CURRENT_TIMESTAMP   COMMENT '入场时间',
    exit_time        DATETIME      DEFAULT NULL                COMMENT '出场时间',
    duration_minutes INT           DEFAULT NULL                COMMENT '停车时长(分钟)',
    fee              DECIMAL(10,2) DEFAULT 0.00                COMMENT '停车费用(元)',
    status           ENUM('parking','paid','completed')
                                   NOT NULL DEFAULT 'parking'  COMMENT '状态(parking=在停/paid=已缴费/completed=已出场)',

    INDEX idx_plate_number (plate_number),
    INDEX idx_status        (status),
    INDEX idx_enter_time    (enter_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='停车记录表';

-- =============================================================
-- 3. payment_records — 缴费记录表
-- =============================================================
CREATE TABLE IF NOT EXISTS payment_records (
    id           INT           AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    record_id    INT           NOT NULL                    COMMENT '关联 parking_records.id',
    plate_number VARCHAR(20)   NOT NULL                    COMMENT '车牌号',
    amount       DECIMAL(10,2) NOT NULL                    COMMENT '实缴金额(元)',
    pay_time     DATETIME      DEFAULT CURRENT_TIMESTAMP   COMMENT '缴费时间',

    INDEX idx_record_id    (record_id),
    INDEX idx_plate_number (plate_number),

    CONSTRAINT fk_payment_record
        FOREIGN KEY (record_id) REFERENCES parking_records(id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='缴费记录表';

-- =============================================================
-- 4. chat_history — 语音播报对话记录表
-- =============================================================
CREATE TABLE IF NOT EXISTS chat_history (
    id           INT           AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    plate_number VARCHAR(20)   DEFAULT NULL                COMMENT '关联车牌号',
    role         VARCHAR(20)   NOT NULL                    COMMENT '角色 (user/assistant)',
    content      TEXT          NOT NULL                    COMMENT '消息内容',
    created_at   DATETIME      DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',

    INDEX idx_plate_number (plate_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='语音播报记录表';

-- =============================================================
-- 5. accounts — 系统账号表（管理员 / 业主登录）
-- =============================================================
CREATE TABLE IF NOT EXISTS accounts (
    id           INT           AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    username     VARCHAR(50)   NOT NULL UNIQUE              COMMENT '登录名',
    password     VARCHAR(64)   NOT NULL                    COMMENT '密码(SHA256)',
    role         VARCHAR(20)   NOT NULL                    COMMENT '角色(admin/owner)',
    display_name VARCHAR(50)   DEFAULT ''                  COMMENT '显示名称',
    plate_number VARCHAR(20)   DEFAULT NULL                COMMENT '关联车牌号',
    created_at   DATETIME      DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='系统账号表';

-- =============================================================
-- 6. billing_rules — 计费规则配置表（单行）
-- =============================================================
CREATE TABLE IF NOT EXISTS billing_rules (
    id           INT  PRIMARY KEY DEFAULT 1                COMMENT '固定为1',
    free_minutes INT  NOT NULL DEFAULT 15                  COMMENT '免费分钟数',
    day_rate     INT  NOT NULL DEFAULT 5                   COMMENT '白天费率(元/时)',
    night_rate   INT  NOT NULL DEFAULT 3                   COMMENT '夜间费率(元/时)',
    day_start    INT  NOT NULL DEFAULT 6                   COMMENT '白天开始时刻',
    day_end      INT  NOT NULL DEFAULT 22                  COMMENT '白天结束时刻',
    CHECK (id = 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='计费规则表';

INSERT INTO billing_rules (id, free_minutes, day_rate, night_rate, day_start, day_end) VALUES
    (1, 15, 5, 3, 6, 22)
ON DUPLICATE KEY UPDATE free_minutes=free_minutes;

-- =============================================================
-- 7. blacklist — 黑名单表
-- =============================================================
CREATE TABLE IF NOT EXISTS blacklist (
    id           INT           AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    plate_number VARCHAR(20)   NOT NULL UNIQUE              COMMENT '车牌号',
    reason       VARCHAR(200)  DEFAULT NULL                COMMENT '拉黑原因',
    created_at   DATETIME      DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',

    INDEX idx_plate (plate_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='黑名单表';

-- =============================================================
-- 8. email_verifications — 邮箱验证表（注册流程）
-- =============================================================
CREATE TABLE IF NOT EXISTS email_verifications (
    id               INT           AUTO_INCREMENT PRIMARY KEY  COMMENT '主键',
    email            VARCHAR(100)  NOT NULL                    COMMENT '邮箱地址',
    username         VARCHAR(50)   NOT NULL                    COMMENT '申请账号名',
    password         VARCHAR(64)   NOT NULL                    COMMENT '密码(SHA256)',
    role             VARCHAR(20)   NOT NULL DEFAULT 'owner'   COMMENT '角色(owner/visitor/admin)',
    display_name     VARCHAR(50)   DEFAULT ''                  COMMENT '显示名称',
    plate_number     VARCHAR(20)   DEFAULT NULL                COMMENT '车牌号',
    verification_code VARCHAR(6)   NOT NULL                    COMMENT '6位验证码',
    expires_at       DATETIME      NOT NULL                    COMMENT '过期时间',
    verified         TINYINT(1)    DEFAULT 0                   COMMENT '是否已验证',
    created_at       DATETIME      DEFAULT CURRENT_TIMESTAMP   COMMENT '创建时间',

    INDEX idx_email (email),
    INDEX idx_code  (verification_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
  COMMENT='邮箱验证表';

-- =============================================================
-- 9. 初始数据 — 预置业主车辆
-- =============================================================
INSERT INTO owners (plate_number, owner_name, phone) VALUES
    ('豫B60P70', '张先生', '13800001111'),
    ('豫AH6X21', '李女士', '13800002222'),
    ('京A88888', '王先生', '13800003333'),
    ('沪B12345', '赵女士', '13800004444');

-- =============================================================
-- 10. 初始数据 — 预置系统账号
-- 密码均为 SHA256 加密：
--   admin123  -> admin 管理员
--   owner123  -> zhang 张先生 / li 李女士
-- =============================================================
INSERT INTO accounts (username, password, role, display_name, plate_number) VALUES
    ('admin',  SHA2('admin123', 256), 'admin', '系统管理员', NULL),
    ('zhang',  SHA2('owner123', 256), 'owner', '张先生', '豫B60P70'),
    ('li',     SHA2('owner123', 256), 'owner', '李女士', '豫AH6X21')
ON DUPLICATE KEY UPDATE username=username;
