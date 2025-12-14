"""
回测重放引擎 / Backtest Replay Engine

实现历史信号通过智能体链的重放。
Implements replay of historical signals through agent chain.
"""

import logging
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
import uuid

from src.services.agent_framework.models import (
    AgentMessage,
    DecisionChain,
    DecisionState,
)

logger = logging.getLogger(__name__)


class BacktestReplayEngine:
    """
    回测重放引擎 / Backtest Replay Engine
    
    将历史信号按时间顺序重放通过智能体链。
    Replay historical signals through agent chain in chronological order.
    
    Attributes:
        agent_manager: 智能体管理器 / Agent manager
        decision_tracker: 决策追踪器 / Decision tracker
    """
    
    def __init__(
        self,
        agent_manager: Any = None,
        decision_tracker: Any = None,
        on_decision_complete: Optional[Callable[[DecisionChain], Any]] = None
    ):
        """
        初始化重放引擎 / Initialize replay engine
        
        Args:
            agent_manager: 智能体管理器实例 / Agent manager instance
            decision_tracker: 决策追踪器实例 / Decision tracker instance
            on_decision_complete: 决策完成回调 / Decision complete callback
        """
        self._agent_manager = agent_manager
        self._decision_tracker = decision_tracker
        self._on_decision_complete = on_decision_complete
        self._current_time: Optional[datetime] = None
        self._results: List[Dict[str, Any]] = []
    
    async def replay(
        self,
        signals: List[Dict[str, Any]],
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        重放信号 / Replay signals
        
        将历史信号按时间顺序重放。
        Replay historical signals in chronological order.
        
        Args:
            signals: 历史信号列表 / List of historical signals
            start_time: 开始时间(可选) / Start time (optional)
            end_time: 结束时间(可选) / End time (optional)
            
        Returns:
            重放结果 / Replay results
        """
        # 过滤和排序信号 / Filter and sort signals
        filtered_signals = self._filter_signals(signals, start_time, end_time)
        sorted_signals = self._sort_by_timestamp(filtered_signals)
        
        logger.info(f"Starting backtest replay with {len(sorted_signals)} signals")
        
        self._results = []
        processed = 0
        passed = 0
        rejected = 0
        failed = 0
        
        for signal in sorted_signals:
            try:
                # 更新当前时间 / Update current time
                signal_time = self._parse_timestamp(signal.get("timestamp"))
                self._current_time = signal_time
                
                # 检查数据泄露 / Check for data leakage
                if not self._validate_no_future_data(signal):
                    logger.warning(f"Potential data leakage detected for signal at {signal_time}")
                    continue
                
                # 处理信号 / Process signal
                result = await self._process_signal(signal)
                self._results.append(result)
                
                processed += 1
                if result.get("state") == DecisionState.EXECUTED.value:
                    passed += 1
                elif result.get("state") == DecisionState.REJECTED.value:
                    rejected += 1
                else:
                    failed += 1
                    
            except Exception as e:
                logger.error(f"Error processing signal: {e}")
                failed += 1
        
        # 生成报告 / Generate report
        report = {
            "total_signals": len(sorted_signals),
            "processed": processed,
            "passed": passed,
            "rejected": rejected,
            "failed": failed,
            "pass_rate": passed / processed if processed > 0 else 0,
            "results": self._results,
            "metrics": self._calculate_metrics(),
        }
        
        logger.info(
            f"Backtest replay completed: {processed} processed, "
            f"{passed} passed, {rejected} rejected, {failed} failed"
        )
        
        return report
    
    async def _process_signal(self, signal: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理单个信号 / Process single signal
        
        Args:
            signal: 信号数据 / Signal data
            
        Returns:
            处理结果 / Processing result
        """
        chain_id = str(uuid.uuid4())
        
        # 创建消息 / Create message
        message = AgentMessage(
            message_id=str(uuid.uuid4()),
            source_agent="backtest_engine",
            target_agent="signal_agent",
            message_type="signal",
            payload=signal,
            correlation_id=chain_id,
            timestamp=self._current_time or datetime.utcnow(),
        )
        
        # 开始决策链 / Start decision chain
        if self._decision_tracker:
            await self._decision_tracker.start_chain(signal)
        
        result = {
            "chain_id": chain_id,
            "signal": signal,
            "state": DecisionState.PENDING.value,
            "decisions": [],
            "order": None,
        }
        
        try:
            # 通过智能体链处理 / Process through agent chain
            if self._agent_manager:
                # 获取信号智能体 / Get signal agent
                signal_agent = await self._agent_manager.get_agent("signal_agent")
                if signal_agent:
                    output = await signal_agent.process(message)
                    result["decisions"].append({
                        "agent": "signal_agent",
                        "output": output.payload,
                    })
                    
                    # 获取风控智能体 / Get risk agent
                    risk_agent = await self._agent_manager.get_agent("risk_agent")
                    if risk_agent:
                        output.target_agent = "risk_agent"
                        risk_output = await risk_agent.process(output)
                        result["decisions"].append({
                            "agent": "risk_agent",
                            "output": risk_output.payload,
                        })
                        
                        if risk_output.payload.get("passed", False):
                            # 获取执行智能体 / Get execution agent
                            exec_agent = await self._agent_manager.get_agent("execution_agent")
                            if exec_agent:
                                risk_output.target_agent = "execution_agent"
                                exec_output = await exec_agent.process(risk_output)
                                result["decisions"].append({
                                    "agent": "execution_agent",
                                    "output": exec_output.payload,
                                })
                                result["order"] = exec_output.payload.get("order")
                                result["state"] = DecisionState.EXECUTED.value
                        else:
                            result["state"] = DecisionState.REJECTED.value
            
            # 完成决策链 / Complete decision chain
            if self._decision_tracker:
                await self._decision_tracker.complete_chain(
                    chain_id,
                    DecisionState(result["state"]),
                    result.get("order")
                )
            
            # 回调 / Callback
            if self._on_decision_complete:
                chain = await self._decision_tracker.get_chain(chain_id) if self._decision_tracker else None
                if chain:
                    await self._on_decision_complete(chain)
                    
        except Exception as e:
            result["state"] = DecisionState.FAILED.value
            result["error"] = str(e)
            logger.error(f"Signal processing failed: {e}")
        
        return result
    
    def _filter_signals(
        self,
        signals: List[Dict[str, Any]],
        start_time: Optional[datetime],
        end_time: Optional[datetime]
    ) -> List[Dict[str, Any]]:
        """
        过滤信号 / Filter signals
        
        Args:
            signals: 信号列表 / List of signals
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            
        Returns:
            过滤后的信号 / Filtered signals
        """
        filtered = []
        for signal in signals:
            signal_time = self._parse_timestamp(signal.get("timestamp"))
            if signal_time is None:
                continue
            if start_time and signal_time < start_time:
                continue
            if end_time and signal_time > end_time:
                continue
            filtered.append(signal)
        return filtered
    
    def _sort_by_timestamp(self, signals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        按时间戳排序 / Sort by timestamp
        
        Args:
            signals: 信号列表 / List of signals
            
        Returns:
            排序后的信号 / Sorted signals
        """
        return sorted(
            signals,
            key=lambda x: self._parse_timestamp(x.get("timestamp")) or datetime.min
        )
    
    def _parse_timestamp(self, timestamp: Any) -> Optional[datetime]:
        """
        解析时间戳 / Parse timestamp
        
        Args:
            timestamp: 时间戳 / Timestamp
            
        Returns:
            datetime对象或None / datetime object or None
        """
        if isinstance(timestamp, datetime):
            return timestamp
        if isinstance(timestamp, str):
            try:
                return datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None
    
    def _validate_no_future_data(self, signal: Dict[str, Any]) -> bool:
        """
        验证无未来数据 / Validate no future data
        
        确保信号不包含未来数据。
        Ensure signal does not contain future data.
        
        Args:
            signal: 信号数据 / Signal data
            
        Returns:
            是否有效 / Whether valid
        """
        if not self._current_time:
            return True
        
        # 检查特征时间戳 / Check feature timestamps
        features = signal.get("features", {})
        for key, value in features.items():
            if isinstance(value, dict) and "timestamp" in value:
                feature_time = self._parse_timestamp(value["timestamp"])
                if feature_time and feature_time > self._current_time:
                    return False
        
        return True
    
    def _calculate_metrics(self) -> Dict[str, Any]:
        """
        计算指标 / Calculate metrics
        
        计算回测性能指标。
        Calculate backtest performance metrics.
        
        Returns:
            指标字典 / Metrics dictionary
        """
        if not self._results:
            return {}
        
        # 按智能体统计 / Statistics by agent
        agent_metrics: Dict[str, Dict[str, int]] = {}
        
        for result in self._results:
            for decision in result.get("decisions", []):
                agent = decision.get("agent", "unknown")
                if agent not in agent_metrics:
                    agent_metrics[agent] = {"processed": 0, "passed": 0}
                agent_metrics[agent]["processed"] += 1
                
                output = decision.get("output", {})
                if output.get("passed", True):
                    agent_metrics[agent]["passed"] += 1
        
        return {
            "agent_metrics": agent_metrics,
            "total_orders": sum(1 for r in self._results if r.get("order")),
        }
