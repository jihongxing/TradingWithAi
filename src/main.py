"""
FastAPI 应用入口 / FastAPI Application Entry Point

AI量化投资决策平台主应用
AI Quantitative Investment Decision Platform Main Application

使用方法 / Usage:
    开发模式: uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
    生产模式: uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from src.core.config import get_settings

# 配置日志 / Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理 / Application lifecycle management
    
    启动时初始化资源，关闭时清理资源
    Initialize resources on startup, cleanup on shutdown
    """
    # 启动时 / On startup
    logger.info(f"Starting {settings.app_name}...")
    logger.info(f"Database: {settings.database.host}:{settings.database.port}")
    logger.info(f"Redis: {settings.redis.host}:{settings.redis.port}")
    logger.info(f"MLflow: {settings.mlflow.tracking_uri}")
    
    yield
    
    # 关闭时 / On shutdown
    logger.info(f"Shutting down {settings.app_name}...")


# 创建FastAPI应用 / Create FastAPI application
app = FastAPI(
    title="AI量化投资决策平台 / AI Quant Investment Platform",
    description="模块化AI量化投资平台API / Modular AI Quantitative Investment Platform API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS中间件 / CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制 / Should be restricted in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# 路由注册 / Route Registration
# =============================================================================
from src.api.routes.health import router as health_router
from src.api.routes.data import router as data_router
from src.api.routes.auth import auth_router, users_router, audit_router as auth_audit_router
from src.api.routes.backtest import router as backtest_router
from src.api.routes.models import router as models_router
from src.api.routes.trading import router as trading_router
from src.api.routes.orders import router as orders_router
from src.api.routes.signals import router as signals_router
from src.api.routes.risk import router as risk_router
from src.api.routes.metrics import router as metrics_router
from src.api.routes.monitoring import router as monitoring_router
from src.api.routes.agents import router as agents_router
from src.api.routes.markets import router as markets_router
from src.api.routes.training import router as training_router
from src.api.routes.model_toolchain import router as model_toolchain_router
from src.api.routes.collaboration import (
    teams_router, workspaces_router, permissions_router, 
    shares_router, approvals_router
)
from src.api.routes.compliance import (
    compliance_audit_router, lineage_router, 
    compliance_report_router, retention_router
)
from src.api.routes.simulation import router as simulation_router
from src.api.routes.shadow import router as shadow_router
from src.api.routes.recording import router as recording_router
from src.api.routes.trading_ws import router as trading_ws_router

# 健康检查 / Health check
app.include_router(health_router, prefix="/api/v1")
# 数据服务 / Data service
app.include_router(data_router, prefix="/api/v1/data", tags=["data"])
# 认证服务 / Auth service
app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users_router, prefix="/api/v1/users", tags=["users"])
app.include_router(auth_audit_router, prefix="/api/v1/auth/audit", tags=["auth-audit"])
# 回测服务 / Backtest service
app.include_router(backtest_router, prefix="/api/v1/backtests", tags=["backtests"])
# 模型服务 / Model service
app.include_router(models_router, prefix="/api/v1/models", tags=["models"])
# 交易服务 / Trading service
app.include_router(trading_router, prefix="/api/v1/trading", tags=["trading"])
app.include_router(orders_router, prefix="/api/v1/orders", tags=["orders"])
app.include_router(signals_router, prefix="/api/v1/signals", tags=["signals"])
# 风控服务 / Risk service
app.include_router(risk_router, prefix="/api/v1/risk", tags=["risk"])
# 监控服务 / Monitoring service
app.include_router(metrics_router, prefix="/api/v1/metrics", tags=["metrics"])
app.include_router(monitoring_router, prefix="/api/v1/monitoring", tags=["monitoring"])
# 智能体服务 / Agent service
app.include_router(agents_router, prefix="/api/v1/agents", tags=["agents"])
# 市场数据 / Market data
app.include_router(markets_router, prefix="/api/v1/markets", tags=["markets"])
# 训练服务 / Training service
app.include_router(training_router, prefix="/api/v1/training", tags=["training"])
# 模型工具链 / Model toolchain
app.include_router(model_toolchain_router, prefix="/api/v1/model-toolchain", tags=["model-toolchain"])
# 协作服务 / Collaboration service
app.include_router(teams_router, tags=["teams"])
app.include_router(workspaces_router, tags=["workspaces"])
app.include_router(permissions_router, tags=["permissions"])
app.include_router(shares_router, tags=["shares"])
app.include_router(approvals_router, tags=["approvals"])
# 合规服务 / Compliance service
app.include_router(compliance_audit_router, tags=["compliance-audit"])
app.include_router(lineage_router, tags=["lineage"])
app.include_router(compliance_report_router, tags=["compliance-report"])
app.include_router(retention_router, tags=["retention"])
# 模拟交易 / Simulation trading
app.include_router(simulation_router, prefix="/api/v1/simulation", tags=["simulation"])
app.include_router(shadow_router, prefix="/api/v1/shadow", tags=["shadow"])
app.include_router(recording_router, prefix="/api/v1/recording", tags=["recording"])
# WebSocket / WebSocket实时通信
app.include_router(trading_ws_router, tags=["websocket"])

# 根路径 / Root path
@app.get("/")
async def root():
    """
    根路径 / Root path
    
    Returns:
        dict: 欢迎信息 / Welcome message
    """
    return {
        "message": "AI量化投资决策平台 / AI Quant Investment Platform",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health"
    }


# =============================================================================
# 主入口 / Main Entry
# =============================================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
