# 项目结构规范

## 目录结构

```
project-root/
├── .kiro/                      # Kiro配置
│   ├── steering/               # Steering规则
│   └── specs/                  # Spec文档
├── docs/                       # 项目文档
├── src/                        # 源代码
│   ├── core/                   # 核心模块
│   │   ├── contracts/          # 数据契约 (MarketData/Signal/Order)
│   │   ├── events/             # 事件总线
│   │   ├── config/             # 配置管理
│   │   └── exceptions/         # 自定义异常
│   ├── adapters/               # 适配器层
│   │   ├── data/               # 数据源适配器 (Qlib/OpenBB)
│   │   ├── models/             # 模型适配器 (Kronos/MLflow)
│   │   ├── backtest/           # 回测适配器 (Backtrader)
│   │   └── brokers/            # 券商适配器
│   ├── services/               # 服务层
│   │   ├── data_service/       # 数据服务
│   │   ├── model_service/      # 模型服务
│   │   ├── strategy_service/   # 策略服务
│   │   ├── backtest_service/   # 回测服务
│   │   ├── risk_service/       # 风控服务
│   │   └── trading_service/    # 交易服务
│   ├── api/                    # API层
│   │   ├── routes/             # 路由定义
│   │   ├── schemas/            # Pydantic模型
│   │   ├── dependencies/       # 依赖注入
│   │   └── middleware/         # 中间件
│   ├── ui/                     # 前端
│   │   └── streamlit/          # Streamlit应用
│   └── pipelines/              # 数据管道
│       └── airflow/            # Airflow DAGs
├── tests/                      # 测试
│   ├── unit/                   # 单元测试
│   ├── integration/            # 集成测试
│   └── fixtures/               # 测试数据
├── scripts/                    # 脚本
├── docker/                     # Docker配置
├── alembic/                    # 数据库迁移
├── pyproject.toml              # 项目配置
├── requirements.txt            # 依赖
└── docker-compose.yml          # 本地开发环境
```

## 模块文件结构

每个服务模块应包含：
```
services/data_service/
├── __init__.py
├── service.py          # 服务实现
├── interfaces.py       # 抽象接口
├── models.py           # 内部模型
├── repository.py       # 数据访问
└── exceptions.py       # 模块异常
```

## 导入规范

```python
# 标准库
import os
from datetime import datetime

# 第三方库
import pandas as pd
from fastapi import APIRouter

# 项目内部 (使用绝对导入)
from src.core.contracts import MarketData
from src.adapters.data import QlibDataAdapter
from src.services.data_service import DataService
```
