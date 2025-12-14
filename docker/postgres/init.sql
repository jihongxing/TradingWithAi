-- =============================================================================
-- AI量化投资决策平台 数据库初始化脚本
-- AI Quantitative Investment Decision Platform Database Initialization Script
-- =============================================================================

-- 创建扩展 / Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- 设置时区 / Set timezone
SET timezone = 'UTC';

-- 创建用户(如果不存在) / Create user (if not exists)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'quant') THEN
        CREATE ROLE quant WITH LOGIN PASSWORD 'quant123';
    END IF;
END
$$;

-- 授予权限 / Grant privileges
GRANT ALL PRIVILEGES ON DATABASE quant_platform TO quant;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO quant;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO quant;

-- 设置默认权限 / Set default privileges
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO quant;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO quant;

-- 输出初始化完成信息 / Output initialization complete message
DO $$
BEGIN
    RAISE NOTICE 'Database initialization completed successfully!';
END
$$;
