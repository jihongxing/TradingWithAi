# -*- coding: utf-8 -*-
"""
回测服务API客户端
Backtest service API client

提供回测服务的API调用封装
Provides API call wrapper for backtest service
"""
from typing import List

from src.ui.streamlit.api.base_client import BaseAPIClient
from src.ui.streamlit.models import (
    BacktestConfig,
    BacktestResult,
    BacktestStatus,
    BacktestSummary,
)


class BacktestAPIClient(BaseAPIClient):
    """
    回测服务API客户端
    Backtest service API client
    """
    
    async def submit_backtest(
        self,
        strategy_id: str,
        config: BacktestConfig
    ) -> str:
        """
        提交回测任务
        Submit backtest task
        
        Args:
            strategy_id: 策略ID / Strategy ID
            config: 回测配置 / Backtest config
            
        Returns:
            str: 回测ID / Backtest ID
        """
        response = await self.post(
            f"/api/v1/strategies/{strategy_id}/backtest",
            data=config.model_dump(mode="json")
        )
        return response.data.get("backtest_id", "")
    
    async def get_backtest_status(self, backtest_id: str) -> BacktestStatus:
        """
        获取回测状态
        Get backtest status
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            BacktestStatus: 回测状态 / Backtest status
        """
        response = await self.get(f"/api/v1/backtests/{backtest_id}/status")
        return BacktestStatus(response.data.get("status", "pending"))
    
    async def get_backtest_result(self, backtest_id: str) -> BacktestResult:
        """
        获取回测结果
        Get backtest result
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            BacktestResult: 回测结果 / Backtest result
        """
        response = await self.get(f"/api/v1/backtests/{backtest_id}")
        return BacktestResult(**response.data)
    
    async def cancel_backtest(self, backtest_id: str) -> bool:
        """
        取消回测任务
        Cancel backtest task
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        response = await self.post(f"/api/v1/backtests/{backtest_id}/cancel")
        return response.success
    
    async def get_backtest_history(
        self,
        strategy_id: str = None,
        page: int = 1,
        page_size: int = 20
    ) -> List[BacktestSummary]:
        """
        获取历史回测列表
        Get backtest history list
        
        Args:
            strategy_id: 策略ID(可选) / Strategy ID (optional)
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            
        Returns:
            List[BacktestSummary]: 回测摘要列表 / Backtest summary list
        """
        params = {"page": page, "page_size": page_size}
        if strategy_id:
            params["strategy_id"] = strategy_id
        
        response = await self.get("/api/v1/backtests", params=params)
        if response.data and "items" in response.data:
            return [BacktestSummary(**item) for item in response.data["items"]]
        return []
