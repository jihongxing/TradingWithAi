"""
数据更新DAG / Data Update DAG

每日收盘后自动更新市场数据
Automatically update market data after daily close
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
from airflow.utils.dates import days_ago


# DAG默认参数 / DAG default arguments
DEFAULT_ARGS = {
    "owner": "quant_platform",
    "depends_on_past": False,
    "email_on_failure": True,
    "email_on_retry": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "execution_timeout": timedelta(hours=2),
}

# 数据源配置 / Data source configuration
DATA_SOURCES = {
    "us_stock": {
        "adapter": "yfinance",
        "symbols": ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "META", "NVDA"],
        "interval": "1d",
    },
    "cn_stock": {
        "adapter": "akshare",
        "symbols": ["000001.SZ", "600000.SH", "000002.SZ"],
        "interval": "1d",
    },
    "etf": {
        "adapter": "yfinance",
        "symbols": ["SPY", "QQQ", "IWM", "DIA"],
        "interval": "1d",
    },
}


def fetch_market_data(
    source_name: str,
    source_config: Dict[str, Any],
    **context
) -> Dict[str, Any]:
    """
    获取市场数据 / Fetch market data
    
    Args:
        source_name: 数据源名称 / Data source name
        source_config: 数据源配置 / Data source configuration
        **context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 执行结果 / Execution result
    """
    import asyncio
    import sys
    sys.path.insert(0, "/opt/airflow/dags/src")
    
    from src.adapters.data import adapter_registry
    
    async def _fetch():
        adapter_name = source_config["adapter"]
        symbols = source_config["symbols"]
        interval = source_config["interval"]
        
        # 获取适配器 / Get adapter
        adapter = adapter_registry.get_adapter(adapter_name)
        
        results = []
        async with adapter:
            # 计算日期范围 / Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=7)  # 获取最近7天数据 / Get last 7 days
            
            for symbol in symbols:
                try:
                    df = await adapter.fetch_market_data(
                        symbol=symbol,
                        start_date=start_date,
                        end_date=end_date,
                        interval=interval
                    )
                    results.append({
                        "symbol": symbol,
                        "rows": len(df),
                        "status": "success"
                    })
                except Exception as e:
                    results.append({
                        "symbol": symbol,
                        "rows": 0,
                        "status": "failed",
                        "error": str(e)
                    })
        
        return {
            "source": source_name,
            "results": results,
            "timestamp": datetime.now().isoformat()
        }
    
    return asyncio.run(_fetch())


def save_to_parquet(
    source_name: str,
    source_config: Dict[str, Any],
    **context
) -> Dict[str, Any]:
    """
    保存数据到Parquet / Save data to Parquet
    
    Args:
        source_name: 数据源名称 / Data source name
        source_config: 数据源配置 / Data source configuration
        **context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 执行结果 / Execution result
    """
    import asyncio
    import sys
    sys.path.insert(0, "/opt/airflow/dags/src")
    
    from src.adapters.data import adapter_registry
    from src.adapters.data.duckdb_adapter import DuckDBDataAdapter, DuckDBAdapterConfig
    
    async def _save():
        adapter_name = source_config["adapter"]
        symbols = source_config["symbols"]
        interval = source_config["interval"]
        
        # 获取数据适配器 / Get data adapter
        data_adapter = adapter_registry.get_adapter(adapter_name)
        
        # 获取存储适配器 / Get storage adapter
        storage_config = DuckDBAdapterConfig(parquet_dir="data/parquet")
        storage_adapter = DuckDBDataAdapter(config=storage_config)
        
        results = []
        
        async with data_adapter, storage_adapter:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=7)
            
            for symbol in symbols:
                try:
                    # 获取数据 / Fetch data
                    df = await data_adapter.fetch_market_data(
                        symbol=symbol,
                        start_date=start_date,
                        end_date=end_date,
                        interval=interval
                    )
                    
                    # 保存到Parquet / Save to Parquet
                    file_path = await storage_adapter.save_market_data(
                        df=df,
                        symbol=symbol,
                        interval=interval,
                        append=True
                    )
                    
                    results.append({
                        "symbol": symbol,
                        "rows": len(df),
                        "file": file_path,
                        "status": "success"
                    })
                except Exception as e:
                    results.append({
                        "symbol": symbol,
                        "status": "failed",
                        "error": str(e)
                    })
        
        return {
            "source": source_name,
            "results": results,
            "timestamp": datetime.now().isoformat()
        }
    
    return asyncio.run(_save())


def create_dvc_snapshot(**context) -> Dict[str, Any]:
    """
    创建DVC数据快照 / Create DVC data snapshot
    
    Args:
        **context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 执行结果 / Execution result
    """
    import asyncio
    import sys
    sys.path.insert(0, "/opt/airflow/dags/src")
    
    from src.services.data_service.dvc_manager import DVCManager, DVCConfig
    
    async def _snapshot():
        config = DVCConfig(data_dir="data", auto_commit=True)
        manager = DVCManager(config=config)
        
        execution_date = context.get("execution_date", datetime.now())
        description = f"Daily data update - {execution_date.strftime('%Y-%m-%d')}"
        
        version = await manager.create_snapshot(
            description=description,
            metadata={
                "dag_id": context.get("dag").dag_id if context.get("dag") else "unknown",
                "run_id": context.get("run_id", "unknown"),
                "execution_date": execution_date.isoformat()
            }
        )
        
        return {
            "version_id": version.version_id,
            "commit_hash": version.commit_hash,
            "file_count": version.file_count,
            "total_size_mb": version.total_size_mb,
            "timestamp": datetime.now().isoformat()
        }
    
    return asyncio.run(_snapshot())


def validate_data_quality(**context) -> Dict[str, Any]:
    """
    验证数据质量 / Validate data quality
    
    Args:
        **context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 验证结果 / Validation result
    """
    import asyncio
    import sys
    sys.path.insert(0, "/opt/airflow/dags/src")
    
    from src.adapters.data.duckdb_adapter import DuckDBDataAdapter, DuckDBAdapterConfig
    
    async def _validate():
        config = DuckDBAdapterConfig(parquet_dir="data/parquet")
        adapter = DuckDBDataAdapter(config=config)
        
        issues = []
        
        async with adapter:
            symbols = await adapter.list_symbols()
            
            for symbol in symbols:
                info = await adapter.get_data_info(symbol)
                
                # 检查数据新鲜度 / Check data freshness
                if info.get("end_date"):
                    end_date = info["end_date"]
                    if isinstance(end_date, str):
                        end_date = datetime.fromisoformat(end_date)
                    
                    days_old = (datetime.now() - end_date).days
                    if days_old > 3:
                        issues.append({
                            "symbol": symbol,
                            "issue": "stale_data",
                            "days_old": days_old
                        })
                
                # 检查数据量 / Check data volume
                if info.get("row_count", 0) < 10:
                    issues.append({
                        "symbol": symbol,
                        "issue": "insufficient_data",
                        "row_count": info.get("row_count", 0)
                    })
        
        return {
            "total_symbols": len(symbols),
            "issues_count": len(issues),
            "issues": issues,
            "timestamp": datetime.now().isoformat()
        }
    
    return asyncio.run(_validate())


# 创建DAG / Create DAG
with DAG(
    dag_id="daily_data_update",
    default_args=DEFAULT_ARGS,
    description="每日市场数据更新 / Daily market data update",
    schedule_interval="0 22 * * 1-5",  # 周一至周五22:00 / Mon-Fri 22:00
    start_date=days_ago(1),
    catchup=False,
    tags=["data", "daily", "market"],
) as dag:
    
    # 开始任务 / Start task
    start = DummyOperator(task_id="start")
    
    # 数据获取任务 / Data fetch tasks
    fetch_tasks = []
    save_tasks = []
    
    for source_name, source_config in DATA_SOURCES.items():
        # 获取数据 / Fetch data
        fetch_task = PythonOperator(
            task_id=f"fetch_{source_name}",
            python_callable=fetch_market_data,
            op_kwargs={
                "source_name": source_name,
                "source_config": source_config,
            },
        )
        fetch_tasks.append(fetch_task)
        
        # 保存数据 / Save data
        save_task = PythonOperator(
            task_id=f"save_{source_name}",
            python_callable=save_to_parquet,
            op_kwargs={
                "source_name": source_name,
                "source_config": source_config,
            },
        )
        save_tasks.append(save_task)
        
        # 设置依赖 / Set dependencies
        start >> fetch_task >> save_task
    
    # 数据质量验证 / Data quality validation
    validate_task = PythonOperator(
        task_id="validate_data_quality",
        python_callable=validate_data_quality,
    )
    
    # DVC快照 / DVC snapshot
    snapshot_task = PythonOperator(
        task_id="create_dvc_snapshot",
        python_callable=create_dvc_snapshot,
    )
    
    # 结束任务 / End task
    end = DummyOperator(task_id="end")
    
    # 设置依赖关系 / Set dependencies
    for save_task in save_tasks:
        save_task >> validate_task
    
    validate_task >> snapshot_task >> end
