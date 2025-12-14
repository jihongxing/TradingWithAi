"""
决策追踪器服务实现 / Decision Tracker Service Implementation

负责记录和追踪决策链路。
Responsible for recording and tracking decision chains.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from src.services.agent_framework.interfaces import DecisionTrackerInterface
from src.services.agent_framework.models import (
    DecisionChain,
    DecisionRecord,
    DecisionState,
)

logger = logging.getLogger(__name__)


class DecisionTracker(DecisionTrackerInterface):
    """
    决策追踪器 / Decision Tracker
    
    追踪和记录完整的决策链路。
    Track and record complete decision chains.
    
    Attributes:
        repository: 数据存储库 / Data repository
        chains: 内存中的决策链 / In-memory decision chains
    """
    
    def __init__(self, repository: Any = None):
        """
        初始化决策追踪器 / Initialize decision tracker
        
        Args:
            repository: 数据存储库实例 / Data repository instance
        """
        self._repository = repository
        self._chains: Dict[str, DecisionChain] = {}
        self._max_memory_chains = 1000
    
    async def start_chain(self, signal: Dict[str, Any]) -> str:
        """
        开始决策链 / Start decision chain
        
        创建新的决策链。
        Create a new decision chain.
        
        Args:
            signal: 初始信号数据 / Initial signal data
            
        Returns:
            决策链ID / Decision chain ID
        """
        chain_id = str(uuid.uuid4())
        
        chain = DecisionChain(
            chain_id=chain_id,
            state=DecisionState.PENDING,
            initial_signal=signal,
            started_at=datetime.utcnow(),
        )
        
        self._chains[chain_id] = chain
        
        # 持久化 / Persist
        if self._repository:
            await self._repository.save_chain(chain)
        
        # 清理旧链 / Clean up old chains
        await self._cleanup_old_chains()
        
        logger.debug(f"Started decision chain: {chain_id}")
        return chain_id
    
    async def record_decision(self, record: DecisionRecord) -> bool:
        """
        记录决策 / Record decision
        
        记录单个决策到决策链。
        Record a single decision to the decision chain.
        
        Args:
            record: 决策记录 / Decision record
            
        Returns:
            是否成功记录 / Whether recording was successful
        """
        chain_id = record.correlation_id
        
        if chain_id not in self._chains:
            # 尝试从存储库加载 / Try to load from repository
            if self._repository:
                chain = await self._repository.get_chain(chain_id)
                if chain:
                    self._chains[chain_id] = chain
                else:
                    logger.warning(f"Decision chain not found: {chain_id}")
                    return False
            else:
                logger.warning(f"Decision chain not found: {chain_id}")
                return False
        
        chain = self._chains[chain_id]
        chain.decisions.append(record)
        
        # 更新链状态 / Update chain state
        if record.state == DecisionState.FAILED:
            chain.state = DecisionState.FAILED
        elif record.state == DecisionState.REJECTED:
            chain.state = DecisionState.REJECTED
        elif record.state in (DecisionState.PASSED, DecisionState.EXECUTED):
            chain.state = DecisionState.PROCESSING
        
        # 持久化 / Persist
        if self._repository:
            await self._repository.save_decision(record)
            await self._repository.update_chain(chain)
        
        logger.debug(
            f"Recorded decision {record.decision_id} to chain {chain_id}: "
            f"agent={record.agent_id}, state={record.state.value}"
        )
        return True
    
    async def complete_chain(
        self,
        chain_id: str,
        state: DecisionState,
        order: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        完成决策链 / Complete decision chain
        
        标记决策链为完成状态。
        Mark decision chain as completed.
        
        Args:
            chain_id: 决策链ID / Decision chain ID
            state: 最终状态 / Final state
            order: 最终订单(可选) / Final order (optional)
            
        Returns:
            是否成功完成 / Whether completion was successful
        """
        if chain_id not in self._chains:
            if self._repository:
                chain = await self._repository.get_chain(chain_id)
                if chain:
                    self._chains[chain_id] = chain
                else:
                    return False
            else:
                return False
        
        chain = self._chains[chain_id]
        chain.state = state
        chain.final_order = order
        chain.completed_at = datetime.utcnow()
        chain.total_duration_ms = (
            chain.completed_at - chain.started_at
        ).total_seconds() * 1000
        
        # 持久化 / Persist
        if self._repository:
            await self._repository.update_chain(chain)
        
        logger.info(
            f"Completed decision chain {chain_id}: state={state.value}, "
            f"duration={chain.total_duration_ms:.2f}ms"
        )
        return True
    
    async def get_chain(self, chain_id: str) -> Optional[DecisionChain]:
        """
        获取决策链 / Get decision chain
        
        Args:
            chain_id: 决策链ID / Decision chain ID
            
        Returns:
            决策链或None / Decision chain or None
        """
        if chain_id in self._chains:
            return self._chains[chain_id]
        
        if self._repository:
            return await self._repository.get_chain(chain_id)
        
        return None
    
    async def query_chains(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        state: Optional[DecisionState] = None
    ) -> List[DecisionChain]:
        """
        查询决策链 / Query decision chains
        
        根据条件查询决策链。
        Query decision chains based on conditions.
        
        Args:
            agent_id: 智能体ID(可选) / Agent ID (optional)
            start_time: 开始时间(可选) / Start time (optional)
            end_time: 结束时间(可选) / End time (optional)
            state: 决策状态(可选) / Decision state (optional)
            
        Returns:
            决策链列表 / List of decision chains
        """
        if self._repository:
            return await self._repository.query_chains(
                agent_id=agent_id,
                start_time=start_time,
                end_time=end_time,
                state=state
            )
        
        # 内存查询 / In-memory query
        results = []
        for chain in self._chains.values():
            # 过滤状态 / Filter by state
            if state and chain.state != state:
                continue
            
            # 过滤时间 / Filter by time
            if start_time and chain.started_at < start_time:
                continue
            if end_time and chain.started_at > end_time:
                continue
            
            # 过滤智能体 / Filter by agent
            if agent_id:
                has_agent = any(
                    d.agent_id == agent_id for d in chain.decisions
                )
                if not has_agent:
                    continue
            
            results.append(chain)
        
        return results
    
    async def get_chain_trace(self, chain_id: str) -> Dict[str, Any]:
        """
        获取决策链追踪 / Get decision chain trace
        
        获取决策链的完整追踪信息。
        Get complete trace information for decision chain.
        
        Args:
            chain_id: 决策链ID / Decision chain ID
            
        Returns:
            追踪信息 / Trace information
        """
        chain = await self.get_chain(chain_id)
        if not chain:
            return {"error": "Chain not found"}
        
        return {
            "chain_id": chain.chain_id,
            "state": chain.state.value,
            "initial_signal": chain.initial_signal,
            "final_order": chain.final_order,
            "started_at": chain.started_at.isoformat(),
            "completed_at": chain.completed_at.isoformat() if chain.completed_at else None,
            "total_duration_ms": chain.total_duration_ms,
            "decisions": [
                {
                    "decision_id": d.decision_id,
                    "agent_id": d.agent_id,
                    "agent_type": d.agent_type.value,
                    "state": d.state.value,
                    "confidence": d.confidence,
                    "applied_rules": d.applied_rules,
                    "reason": d.reason,
                    "duration_ms": d.duration_ms,
                    "started_at": d.started_at.isoformat(),
                    "completed_at": d.completed_at.isoformat() if d.completed_at else None,
                }
                for d in chain.decisions
            ],
        }
    
    async def _cleanup_old_chains(self) -> None:
        """
        清理旧决策链 / Clean up old decision chains
        
        当内存中的决策链数量超过限制时清理旧链。
        Clean up old chains when memory limit is exceeded.
        """
        if len(self._chains) <= self._max_memory_chains:
            return
        
        # 按时间排序，删除最旧的 / Sort by time, delete oldest
        sorted_chains = sorted(
            self._chains.items(),
            key=lambda x: x[1].started_at
        )
        
        to_remove = len(self._chains) - self._max_memory_chains
        for chain_id, _ in sorted_chains[:to_remove]:
            del self._chains[chain_id]
        
        logger.debug(f"Cleaned up {to_remove} old decision chains")
