# -*- coding: utf-8 -*-
"""
数据服务API客户端
Data service API client

提供数据服务的API调用封装
Provides API call wrapper for data service
"""
from datetime import datetime
from typing import List, Optional

import pandas as pd

from src.ui.streamlit.api.base_client import BaseAPIClient
from src.ui.streamlit.models import DataVersion


class DataAPIClient(BaseAPIClient):
    """
    数据服务API客户端
    Data service API client
    """
    
    async def get_ohlcv(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        data_version: Optional[str] = None
    ) -> pd.DataFrame:
        """
        获取OHLCV数据
        Get OHLCV data
        
        Args:
            symbol: 标的代码 / Symbol code
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            data_version: 数据版本 / Data version
            
        Returns:
            pd.DataFrame: OHLCV数据 / OHLCV data
        """
        params = {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        }
        if data_version:
            params["data_version"] = data_version
        
        response = await self.get(
            f"/api/v1/data/symbols/{symbol}/ohlcv",
            params=params
        )
        
        if response.data:
            return pd.DataFrame(response.data)
        return pd.DataFrame()
    
    async def get_symbols(self) -> List[str]:
        """
        获取可用标的列表
        Get available symbols list
        
        Returns:
            List[str]: 标的代码列表 / Symbol code list
        """
        response = await self.get("/api/v1/data/symbols")
        
        # API返回分页响应，需要从items中提取symbol
        # API returns paginated response, need to extract symbol from items
        if response.data and isinstance(response.data, dict):
            items = response.data.get("items", [])
            return [item.get("symbol", "") for item in items if item.get("symbol")]
        
        return []
    
    async def get_data_versions(self) -> List[DataVersion]:
        """
        获取数据版本列表
        Get data version list
        
        Returns:
            List[DataVersion]: 数据版本列表 / Data version list
        """
        response = await self.get("/api/v1/data/versions")
        if response.data:
            return [DataVersion(**v) for v in response.data]
        return []
