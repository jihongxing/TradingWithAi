# 架构模式规范

## 分层架构
```
应用层 (Streamlit/API)
    ↓
服务层 (DataService/ModelService/StrategyService)
    ↓
适配器层 (QlibAdapter/KronosAdapter/BacktraderAdapter)
    ↓
基础设施层 (PostgreSQL/Redis/MLflow)
```

## 适配器模式 (必须遵守)
所有外部库必须通过适配器接入，禁止直接依赖：

```python
# ✅ 正确: 通过适配器
class QlibDataAdapter(DataSourceAdapter):
    async def fetch_market_data(...) -> pd.DataFrame:
        # Qlib特有逻辑封装在这里
        pass

# ❌ 错误: 直接在服务层调用Qlib
from qlib.data import D
df = D.features(...)  # 禁止!
```

## 统一数据契约
模块间传递数据必须使用标准结构：
- `MarketData` - 行情数据
- `Signal` - 交易信号
- `Order` - 订单
- `FeatureVector` - 特征向量

参考: #[[file:docs/技术方案_中间件与数据总线设计.md]]

## 事件驱动
服务间通信优先使用事件总线：
```python
# 发布事件
await event_bus.publish(Event(
    event_type=EventType.SIGNAL_GENERATED,
    payload=signal.to_dict()
))

# 订阅事件
@event_bus.subscribe(EventType.SIGNAL_GENERATED)
async def handle_signal(event: Event):
    ...
```

## 版本绑定
回测/部署必须绑定三个版本：
- `strategy_version`: Git commit hash
- `data_version`: DVC version
- `model_version`: MLflow version
