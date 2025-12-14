# 数据库设计规范

## 命名规范

| 类型 | 规范 | 示例 |
|------|------|------|
| 表名 | snake_case，复数 | `users`, `strategies`, `backtest_trades` |
| 字段名 | snake_case | `created_at`, `user_id`, `order_type` |
| 主键 | `id` | `id UUID PRIMARY KEY` |
| 外键 | `{table}_id` | `user_id`, `strategy_id` |
| 索引 | `idx_{table}_{columns}` | `idx_orders_account_status` |
| 约束 | `chk_{table}_{field}` | `chk_orders_status` |

## 必须字段

每个表必须包含：
```sql
id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
```

业务表还需要：
```sql
created_by      UUID REFERENCES users(id),  -- 创建人
deleted_at      TIMESTAMPTZ,                -- 软删除
version         INTEGER DEFAULT 1,          -- 乐观锁
```

## 主键策略

- 使用 UUID 或 ULID，禁止自增ID
- 原因：分布式友好，不暴露业务量

```sql
id UUID PRIMARY KEY DEFAULT gen_random_uuid()
```

## 时间字段

- 统一使用 UTC 时区
- 使用 TIMESTAMPTZ 类型

```sql
timestamp       TIMESTAMPTZ NOT NULL,
created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
```

## 软删除

- 使用 `deleted_at` 字段
- 查询时过滤: `WHERE deleted_at IS NULL`
- 索引添加条件: `WHERE deleted_at IS NULL`

```sql
CREATE INDEX idx_users_email ON users(email) 
WHERE deleted_at IS NULL;
```

## JSON字段

复杂配置使用 JSONB：
```sql
parameters      JSONB NOT NULL DEFAULT '{}',
risk_config     JSONB NOT NULL,
metrics         JSONB,
```

## 枚举值

使用 VARCHAR + CHECK 约束：
```sql
status VARCHAR(20) NOT NULL DEFAULT 'pending',
CONSTRAINT chk_order_status CHECK (
    status IN ('pending', 'submitted', 'filled', 'cancelled', 'rejected')
)
```

## 索引策略

```sql
-- 外键必须建索引
CREATE INDEX idx_orders_account ON orders(account_id);

-- 常用查询条件
CREATE INDEX idx_orders_status ON orders(status);

-- 复合索引 (高选择性字段在前)
CREATE INDEX idx_orders_account_status_time 
ON orders(account_id, status, created_at DESC);

-- 部分索引 (只索引活跃数据)
CREATE INDEX idx_strategies_active 
ON strategies(user_id) 
WHERE status = 'active' AND deleted_at IS NULL;
```

## 详细规范
参考: #[[file:docs/技术方案_数据库设计.md]]
