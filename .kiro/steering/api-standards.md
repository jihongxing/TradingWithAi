# API设计规范

## URL命名

```
# 格式: /api/v1/{resource}/{resource_id}/{sub_resource}

GET    /api/v1/data/symbols                     # 获取标的列表
GET    /api/v1/data/symbols/{symbol}/ohlcv      # 获取K线数据
POST   /api/v1/models/{model_id}/predict        # 模型预测
POST   /api/v1/strategies/{id}/backtest         # 提交回测
GET    /api/v1/strategies/{id}/backtest/{bt_id} # 获取回测结果
```

## 统一响应格式

```python
# 成功响应 / Success Response
{
    "success": True,
    "code": 200,
    "message": "获取成功",
    "data": {...},
    "timestamp": "2023-10-27T10:30:00Z",
    "request_id": "uuid"
}

# 错误响应 / Error Response
{
    "success": False,
    "code": 400,
    "message": "参数错误",
    "errors": [
        {"field": "symbol", "message": "标的代码不能为空", "code": "REQUIRED"}
    ],
    "timestamp": "2023-10-27T10:30:00Z",
    "request_id": "uuid"
}
```

## 分页响应

```python
{
    "items": [...],
    "total": 100,
    "page": 1,
    "page_size": 20,
    "has_next": True,
    "has_prev": False
}
```

## HTTP状态码

| 状态码 | 使用场景 |
|--------|----------|
| 200 | 请求成功 |
| 201 | 资源创建成功 |
| 202 | 异步任务已接受 |
| 400 | 请求参数错误 |
| 401 | 未认证 |
| 403 | 无权限 |
| 404 | 资源不存在 |
| 422 | 业务逻辑错误 |
| 500 | 服务器内部错误 |

## 请求头

```yaml
Content-Type: application/json
Authorization: Bearer {jwt_token}
X-Request-ID: {uuid}        # 必须
X-Trace-ID: {trace_id}      # 可选，链路追踪
```

## Pydantic Schema示例

```python
from pydantic import BaseModel, Field
from datetime import datetime

class OHLCVBar(BaseModel):
    """
    K线数据 / OHLCV Bar
    """
    symbol: str = Field(..., description="标的代码")
    timestamp: datetime = Field(..., description="时间戳(UTC)")
    open: float = Field(..., ge=0, description="开盘价")
    high: float = Field(..., ge=0, description="最高价")
    low: float = Field(..., ge=0, description="最低价")
    close: float = Field(..., ge=0, description="收盘价")
    volume: float = Field(..., ge=0, description="成交量")
    
    class Config:
        json_schema_extra = {"example": {...}}
```

## 详细规范
参考: #[[file:docs/技术方案文档_API与接口设计.md]]
