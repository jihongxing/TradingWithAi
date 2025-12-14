# AI量化投资决策平台 - 项目概述

## 项目愿景
打造一个研究环境与交易环境分离的模块化AI量化投资平台。

## 核心设计原则
1. **研究/交易分离** - 研究环境高延迟容忍，交易环境低延迟要求
2. **模块化松耦合** - 各层独立演进，通过适配器模式接入外部库
3. **版本化一切** - 代码(Git) + 数据(DVC) + 模型(MLflow)
4. **可复现性** - 回测结果必须可精确复现
5. **安全第一** - RBAC权限、代码沙箱、审计日志

## 技术栈 (Phase 1)
- **后端**: Python 3.11+, FastAPI, Pydantic
- **数据**: PostgreSQL, Redis, DuckDB, Parquet
- **任务调度**: Airflow
- **模型管理**: MLflow
- **回测**: Backtrader
- **前端**: Streamlit
- **监控**: Prometheus + Grafana

## 核心文档
- 需求文档: #[[file:docs/Agent A_完整需求整合文档.md]]
- 代码规范: #[[file:docs/代码开发规范.md]]
- 系统架构: #[[file:docs/技术方案_系统架构设计.md]]
- API设计: #[[file:docs/技术方案文档_API与接口设计.md]]
- 中间件设计: #[[file:docs/技术方案_中间件与数据总线设计.md]]
- 数据库设计: #[[file:docs/技术方案_数据库设计.md]]
