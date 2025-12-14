# -*- coding: utf-8 -*-
"""
模型服务API客户端
Model service API client

提供模型服务的API调用封装
Provides API call wrapper for model service
"""
from typing import List

from src.ui.streamlit.api.base_client import BaseAPIClient
from src.ui.streamlit.models import (
    ComparisonResult,
    Experiment,
    ExperimentDetail,
)


class ModelAPIClient(BaseAPIClient):
    """
    模型服务API客户端
    Model service API client
    """
    
    async def get_experiments(
        self,
        page: int = 1,
        page_size: int = 20
    ) -> List[Experiment]:
        """
        获取实验列表
        Get experiment list
        
        Args:
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            
        Returns:
            List[Experiment]: 实验列表 / Experiment list
        """
        response = await self.get(
            "/api/v1/models/experiments",
            params={"page": page, "page_size": page_size}
        )
        if response.data and "items" in response.data:
            return [Experiment(**item) for item in response.data["items"]]
        return []
    
    async def get_experiment_detail(self, experiment_id: str) -> ExperimentDetail:
        """
        获取实验详情
        Get experiment detail
        
        Args:
            experiment_id: 实验ID / Experiment ID
            
        Returns:
            ExperimentDetail: 实验详情 / Experiment detail
        """
        response = await self.get(f"/api/v1/models/experiments/{experiment_id}")
        return ExperimentDetail(**response.data)
    
    async def compare_experiments(
        self,
        experiment_ids: List[str]
    ) -> ComparisonResult:
        """
        对比多个实验
        Compare multiple experiments
        
        Args:
            experiment_ids: 实验ID列表 / Experiment ID list
            
        Returns:
            ComparisonResult: 对比结果 / Comparison result
        """
        response = await self.post(
            "/api/v1/models/experiments/compare",
            data={"experiment_ids": experiment_ids}
        )
        return ComparisonResult(**response.data)
