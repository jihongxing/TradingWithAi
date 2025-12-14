"""
DuckDB数据存储适配器 / DuckDB Data Storage Adapter

提供高性能的本地数据存储和查询能力，支持Parquet格式
Provides high-performance local data storage and query capabilities with Parquet support
"""

import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import duckdb
import numpy as np
import pandas as pd
from pydantic import Field

from src.adapters.data.base import AdapterConfig, DataSourceAdapter
from src.adapters.data.registry import register_adapter


class DuckDBAdapterConfig(AdapterConfig):
    """
    DuckDB适配器配置 / DuckDB Adapter Configuration
    """
    # 数据库文件路径 / Database file path
    database_path: str = Field(
        default=":memory:",
        description="DuckDB数据库路径，:memory:表示内存数据库 / DuckDB database path, :memory: for in-memory"
    )
    
    # Parquet数据目录 / Parquet data directory
    parquet_dir: str = Field(
        default="data/parquet",
        description="Parquet文件存储目录 / Parquet file storage directory"
    )
    
    # 是否启用只读模式 / Enable read-only mode
    read_only: bool = Field(
        default=False,
        description="只读模式 / Read-only mode"
    )
    
    # 线程数 / Number of threads
    threads: int = Field(
        default=4,
        ge=1,
        description="查询线程数 / Number of query threads"
    )


@register_adapter("duckdb")
class DuckDBDataAdapter(DataSourceAdapter):
    """
    DuckDB数据存储适配器 / DuckDB Data Storage Adapter
    
    提供高性能的OLAP查询能力，支持直接查询Parquet文件
    Provides high-performance OLAP query capabilities with direct Parquet file querying
    
    使用示例 / Usage Example:
        config = DuckDBAdapterConfig(parquet_dir="data/parquet")
        adapter = DuckDBDataAdapter(config=config)
        
        async with adapter:
            # 保存数据到Parquet / Save data to Parquet
            await adapter.save_market_data(df, "AAPL", "1d")
            
            # 查询数据 / Query data
            df = await adapter.fetch_market_data("AAPL", start_date, end_date)
    """
    
    name = "duckdb"
    description = "DuckDB高性能数据存储适配器 / DuckDB high-performance data storage adapter"
    
    def __init__(self, config: Optional[DuckDBAdapterConfig] = None):
        """
        初始化DuckDB适配器 / Initialize DuckDB adapter
        
        Args:
            config: 适配器配置 / Adapter configuration
        """
        super().__init__(config or DuckDBAdapterConfig())
        self._conn: Optional[duckdb.DuckDBPyConnection] = None
        self._parquet_dir: Optional[Path] = None

    async def initialize(self) -> None:
        """
        初始化DuckDB连接和目录 / Initialize DuckDB connection and directories
        """
        await super().initialize()
        
        # 创建Parquet目录 / Create Parquet directory
        self._parquet_dir = Path(self.config.parquet_dir)
        self._parquet_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化DuckDB连接 / Initialize DuckDB connection
        def _init_conn():
            conn = duckdb.connect(
                database=self.config.database_path,
                read_only=self.config.read_only
            )
            conn.execute(f"SET threads TO {self.config.threads}")
            # 启用Parquet扩展 / Enable Parquet extension
            conn.execute("INSTALL parquet; LOAD parquet;")
            return conn
        
        loop = asyncio.get_event_loop()
        self._conn = await loop.run_in_executor(None, _init_conn)
    
    async def cleanup(self) -> None:
        """
        清理DuckDB连接 / Cleanup DuckDB connection
        """
        if self._conn:
            self._conn.close()
            self._conn = None
        await super().cleanup()
    
    def _get_parquet_path(self, symbol: str, interval: str = "1d") -> Path:
        """
        获取Parquet文件路径 / Get Parquet file path
        
        Args:
            symbol: 标的代码 / Symbol code
            interval: 数据间隔 / Data interval
        
        Returns:
            Path: Parquet文件路径 / Parquet file path
        """
        # 按间隔分目录存储 / Store by interval directory
        interval_dir = self._parquet_dir / interval
        interval_dir.mkdir(parents=True, exist_ok=True)
        return interval_dir / f"{symbol.replace('.', '_')}.parquet"
    
    async def save_market_data(
        self,
        df: pd.DataFrame,
        symbol: str,
        interval: str = "1d",
        append: bool = True
    ) -> str:
        """
        保存市场数据到Parquet文件 / Save market data to Parquet file
        
        Args:
            df: 数据DataFrame / Data DataFrame
            symbol: 标的代码 / Symbol code
            interval: 数据间隔 / Data interval
            append: 是否追加模式 / Whether to append
        
        Returns:
            str: 保存的文件路径 / Saved file path
        """
        parquet_path = self._get_parquet_path(symbol, interval)
        
        def _save():
            # 确保timestamp列存在且为datetime类型
            # Ensure timestamp column exists and is datetime type
            if "timestamp" not in df.columns:
                raise ValueError("DataFrame必须包含timestamp列 / DataFrame must contain timestamp column")
            
            save_df = df.copy()
            save_df["symbol"] = symbol
            save_df["interval"] = interval
            
            if append and parquet_path.exists():
                # 读取现有数据并合并 / Read existing data and merge
                existing_df = pd.read_parquet(parquet_path)
                combined_df = pd.concat([existing_df, save_df], ignore_index=True)
                # 去重，保留最新数据 / Deduplicate, keep latest data
                combined_df = combined_df.drop_duplicates(
                    subset=["timestamp", "symbol"],
                    keep="last"
                )
                combined_df = combined_df.sort_values("timestamp")
                combined_df.to_parquet(parquet_path, index=False, compression="snappy")
            else:
                save_df.to_parquet(parquet_path, index=False, compression="snappy")
            
            return str(parquet_path)
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _save)
    
    async def fetch_market_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1d"
    ) -> pd.DataFrame:
        """
        获取市场数据 / Fetch market data
        
        Args:
            symbol: 标的代码 / Symbol code
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            interval: 数据间隔 / Data interval
        
        Returns:
            pd.DataFrame: OHLCV数据 / OHLCV data
        """
        if self.config.mock_mode:
            return self._generate_mock_data(symbol, start_date, end_date)
        
        parquet_path = self._get_parquet_path(symbol, interval)
        
        if not parquet_path.exists():
            raise FileNotFoundError(
                f"数据文件不存在 / Data file not found: {parquet_path}"
            )
        
        def _query():
            query = f"""
                SELECT timestamp, open, high, low, close, volume
                FROM read_parquet('{parquet_path}')
                WHERE timestamp >= '{start_date.isoformat()}'
                  AND timestamp <= '{end_date.isoformat()}'
                ORDER BY timestamp
            """
            return self._conn.execute(query).fetchdf()
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _query)
    
    async def query(self, sql: str) -> pd.DataFrame:
        """
        执行SQL查询 / Execute SQL query
        
        Args:
            sql: SQL查询语句 / SQL query statement
        
        Returns:
            pd.DataFrame: 查询结果 / Query result
        """
        def _execute():
            return self._conn.execute(sql).fetchdf()
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _execute)
    
    async def query_parquet_glob(
        self,
        pattern: str,
        sql_template: str
    ) -> pd.DataFrame:
        """
        查询多个Parquet文件 / Query multiple Parquet files
        
        Args:
            pattern: 文件匹配模式 / File glob pattern (e.g., "data/parquet/1d/*.parquet")
            sql_template: SQL模板，使用{files}占位符 / SQL template with {files} placeholder
        
        Returns:
            pd.DataFrame: 查询结果 / Query result
        """
        def _execute():
            sql = sql_template.format(files=pattern)
            return self._conn.execute(sql).fetchdf()
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _execute)

    async def list_symbols(self, interval: str = "1d") -> List[str]:
        """
        列出所有可用标的 / List all available symbols
        
        Args:
            interval: 数据间隔 / Data interval
        
        Returns:
            List[str]: 标的代码列表 / List of symbol codes
        """
        interval_dir = self._parquet_dir / interval
        if not interval_dir.exists():
            return []
        
        symbols = []
        for parquet_file in interval_dir.glob("*.parquet"):
            # 将文件名转换回标的代码 / Convert filename back to symbol code
            symbol = parquet_file.stem.replace("_", ".")
            symbols.append(symbol)
        
        return sorted(symbols)
    
    async def get_data_info(self, symbol: str, interval: str = "1d") -> Dict[str, Any]:
        """
        获取数据信息 / Get data information
        
        Args:
            symbol: 标的代码 / Symbol code
            interval: 数据间隔 / Data interval
        
        Returns:
            Dict: 数据信息 / Data information
        """
        parquet_path = self._get_parquet_path(symbol, interval)
        
        if not parquet_path.exists():
            return {"exists": False, "symbol": symbol, "interval": interval}
        
        def _get_info():
            query = f"""
                SELECT 
                    COUNT(*) as row_count,
                    MIN(timestamp) as start_date,
                    MAX(timestamp) as end_date,
                    MIN(close) as min_price,
                    MAX(close) as max_price
                FROM read_parquet('{parquet_path}')
            """
            result = self._conn.execute(query).fetchone()
            
            return {
                "exists": True,
                "symbol": symbol,
                "interval": interval,
                "row_count": result[0],
                "start_date": result[1],
                "end_date": result[2],
                "min_price": result[3],
                "max_price": result[4],
                "file_path": str(parquet_path),
                "file_size_mb": parquet_path.stat().st_size / (1024 * 1024)
            }
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _get_info)
    
    async def delete_symbol_data(self, symbol: str, interval: str = "1d") -> bool:
        """
        删除标的数据 / Delete symbol data
        
        Args:
            symbol: 标的代码 / Symbol code
            interval: 数据间隔 / Data interval
        
        Returns:
            bool: 是否删除成功 / Whether deletion was successful
        """
        parquet_path = self._get_parquet_path(symbol, interval)
        
        if parquet_path.exists():
            parquet_path.unlink()
            return True
        return False
    
    async def fetch_symbols(
        self,
        market: Optional[str] = None,
        asset_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取可用标的列表 / Fetch available symbols list
        
        Args:
            market: 市场代码 / Market code
            asset_type: 资产类型 / Asset type
        
        Returns:
            List[Dict]: 标的信息列表 / List of symbol information
        """
        symbols = await self.list_symbols()
        
        result = []
        for symbol in symbols:
            info = await self.get_data_info(symbol)
            result.append({
                "symbol": symbol,
                "name": symbol,
                "market": market or "unknown",
                "asset_type": asset_type or "stock",
                "row_count": info.get("row_count", 0),
                "start_date": info.get("start_date"),
                "end_date": info.get("end_date")
            })
        
        return result
    
    async def test_connection(self) -> bool:
        """
        测试连接 / Test connection
        
        Returns:
            bool: 连接是否成功 / Whether connection is successful
        """
        if self.config.mock_mode:
            return True
        
        try:
            result = self._conn.execute("SELECT 1").fetchone()
            return result[0] == 1
        except Exception:
            return False
    
    def _generate_mock_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime
    ) -> pd.DataFrame:
        """
        生成模拟数据 / Generate mock data
        """
        dates = pd.date_range(start=start_date, end=end_date, freq="D")
        dates = dates[dates.dayofweek < 5]
        
        n = len(dates)
        if n == 0:
            return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        
        np.random.seed(hash(symbol) % 2**32)
        base_price = 100.0
        returns = np.random.randn(n) * 0.02
        prices = base_price * np.exp(np.cumsum(returns))
        
        daily_range = np.abs(np.random.randn(n)) * 0.01 + 0.005
        opens = prices * (1 + np.random.randn(n) * 0.005)
        closes = prices
        highs = np.maximum(opens, closes) * (1 + daily_range)
        lows = np.minimum(opens, closes) * (1 - daily_range)
        volumes = np.random.randint(10000000, 100000000, n)
        
        return pd.DataFrame({
            "timestamp": dates,
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes.astype(float),
        })


class DuckDBQueryBuilder:
    """
    DuckDB查询构建器 / DuckDB Query Builder
    
    提供流式API构建复杂查询
    Provides fluent API for building complex queries
    """
    
    def __init__(self, table_or_file: str):
        """
        初始化查询构建器 / Initialize query builder
        
        Args:
            table_or_file: 表名或Parquet文件路径 / Table name or Parquet file path
        """
        self._source = table_or_file
        self._select_cols: List[str] = ["*"]
        self._where_clauses: List[str] = []
        self._order_by: Optional[str] = None
        self._limit: Optional[int] = None
        self._group_by: Optional[str] = None
    
    def select(self, *columns: str) -> "DuckDBQueryBuilder":
        """选择列 / Select columns"""
        self._select_cols = list(columns)
        return self
    
    def where(self, condition: str) -> "DuckDBQueryBuilder":
        """添加WHERE条件 / Add WHERE condition"""
        self._where_clauses.append(condition)
        return self
    
    def order_by(self, column: str, desc: bool = False) -> "DuckDBQueryBuilder":
        """排序 / Order by"""
        self._order_by = f"{column} {'DESC' if desc else 'ASC'}"
        return self
    
    def limit(self, n: int) -> "DuckDBQueryBuilder":
        """限制结果数量 / Limit results"""
        self._limit = n
        return self
    
    def group_by(self, *columns: str) -> "DuckDBQueryBuilder":
        """分组 / Group by"""
        self._group_by = ", ".join(columns)
        return self
    
    def build(self) -> str:
        """
        构建SQL查询 / Build SQL query
        
        Returns:
            str: SQL查询语句 / SQL query statement
        """
        # 判断是文件还是表 / Determine if source is file or table
        if self._source.endswith(".parquet") or "*" in self._source:
            source = f"read_parquet('{self._source}')"
        else:
            source = self._source
        
        sql = f"SELECT {', '.join(self._select_cols)} FROM {source}"
        
        if self._where_clauses:
            sql += f" WHERE {' AND '.join(self._where_clauses)}"
        
        if self._group_by:
            sql += f" GROUP BY {self._group_by}"
        
        if self._order_by:
            sql += f" ORDER BY {self._order_by}"
        
        if self._limit:
            sql += f" LIMIT {self._limit}"
        
        return sql
