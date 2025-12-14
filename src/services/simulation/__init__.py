"""
模拟交易服务 / Simulation Trading Service

提供模拟交易、影子交易和数据录制功能
Provides simulation trading, shadow trading and data recording

Modules:
    - simulation_engine: 模拟引擎 / Simulation engine
    - shadow_engine: 影子交易引擎 / Shadow trading engine
    - recording_service: 数据录制服务 / Data recording service
"""

from src.services.simulation.simulation_engine import (
    SimulationService,
    VirtualAccountManager,
    CostModelEngine,
    MarketReplayService,
    SimulatedOrderExecutor,
)
from src.services.simulation.shadow_engine import (
    ShadowService,
    ModeSwitchValidator,
)
from src.services.simulation.recording_service import (
    RecordingService,
)

__all__ = [
    # Simulation Engine
    "SimulationService",
    "VirtualAccountManager",
    "CostModelEngine",
    "MarketReplayService",
    "SimulatedOrderExecutor",
    # Shadow Engine
    "ShadowService",
    "ModeSwitchValidator",
    # Recording Service
    "RecordingService",
]
