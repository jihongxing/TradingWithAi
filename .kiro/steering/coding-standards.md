# 代码开发规范

## 必须遵守的规则

### 1. 代码注释
- **所有代码必须包含中英双语注释**
- 注释说明: 做什么、怎么用、参数、返回值
- 复杂逻辑需要步骤说明

### 2. 命名规范
- 文件名: snake_case (如 `data_service.py`)
- 类名: PascalCase (如 `DataService`)
- 函数/变量: snake_case (如 `get_market_data`)
- 常量: UPPER_SNAKE_CASE (如 `MAX_RETRY_COUNT`)

### 3. 类型注解
- 所有函数必须有类型注解
- 使用 Pydantic 进行数据验证
```python
async def get_ohlcv(
    symbol: str,
    start_date: datetime,
    end_date: datetime
) -> List[OHLCVBar]:
```

### 4. 异步优先
- IO操作使用 async/await
- 数据库查询使用异步驱动
- HTTP请求使用 httpx

### 5. 错误处理
- 使用自定义异常类
- 统一错误响应格式
- 记录结构化日志

### 6. 测试要求
- 核心模块单元测试覆盖率 > 70%
- 使用 pytest + pytest-asyncio

## 详细规范
参考: #[[file:docs/代码开发规范.md]]
