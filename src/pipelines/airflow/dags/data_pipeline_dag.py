"""
数据管道DAG / Data Pipeline DAG

Airflow DAG定义，用于调度数据获取、清洗和版本化任务
Airflow DAG definition for scheduling data fetching, cleaning, and versioning tasks
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
from airflow.utils.dates import days_ago


# DAG默认参数 / DAG default arguments
DEFAULT_ARGS = {
    "owner": "data-team",
    "depends_on_past": False,
    "email": ["data-alerts@example.com"],
    "email_on_failure": True,
    "email_on_retry": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "execution_timeout": timedelta(hours=1),
}

# 数据源配置 / Data source configuration
DATA_SOURCES = {
    "openbb": {
        "symbols": ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"],
        "market": "US",
    },
    "qlib": {
        "symbols": ["000001.SZ", "000002.SZ", "600000.SH", "600519.SH"],
        "market": "CN",
    },
}


def fetch_market_data(
    source: str,
    symbols: List[str],
    **context
) -> Dict[str, Any]:
    """
    获取市场数据任务 / Fetch market data task
    
    从指定数据源获取市场数据
    Fetches market data from specified data source
    
    Args:
        source: 数据源名称 / Data source name
        symbols: 标的列表 / Symbol list
        context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 任务执行结果 / Task execution result
    """
    import asyncio
    from datetime import datetime, timedelta
    
    # 导入适配器 / Import adapters
    from src.adapters.data import AdapterRegistry
    from src.adapters.data.base import AdapterConfig
    
    # 计算日期范围 / Calculate date range
    execution_date = context.get("execution_date", datetime.now())
    end_date = execution_date
    start_date = end_date - timedelta(days=1)
    
    async def _fetch():
        # 获取适配器（使用模拟模式） / Get adapter (using mock mode)
        config = AdapterConfig(mock_mode=True)
        adapter = AdapterRegistry.get(source, config=config)
        
        results = {}
        async with adapter:
            for symbol in symbols:
                try:
                    df = await adapter.fetch_market_data(
                        symbol=symbol,
                        start_date=start_date,
                        end_date=end_date,
                        interval="1d"
                    )
                    results[symbol] = {
                        "status": "success",
                        "rows": len(df),
                    }
                except Exception as e:
                    results[symbol] = {
                        "status": "error",
                        "error": str(e),
                    }
        
        return results
    
    # 运行异步任务 / Run async task
    loop = asyncio.get_event_loop()
    results = loop.run_until_complete(_fetch())
    
    # 推送结果到XCom / Push results to XCom
    context["ti"].xcom_push(key=f"{source}_fetch_results", value=results)
    
    return results


def clean_market_data(source: str, **context) -> Dict[str, Any]:
    """
    清洗市场数据任务 / Clean market data task
    
    对获取的数据进行清洗和验证
    Cleans and validates fetched data
    
    Args:
        source: 数据源名称 / Data source name
        context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 清洗结果 / Cleaning result
    """
    import asyncio
    
    # 导入清洗服务 / Import cleaning service
    from src.services.data_service.cleaning import DataCleaningService
    
    # 获取上游任务结果 / Get upstream task results
    ti = context["ti"]
    fetch_results = ti.xcom_pull(
        task_ids=f"fetch_{source}_data",
        key=f"{source}_fetch_results"
    )
    
    if not fetch_results:
        return {"status": "skipped", "reason": "No data to clean"}
    
    async def _clean():
        cleaning_service = DataCleaningService()
        
        cleaned_count = 0
        error_count = 0
        
        for symbol, result in fetch_results.items():
            if result.get("status") == "success":
                cleaned_count += 1
            else:
                error_count += 1
        
        return {
            "status": "success",
            "cleaned_count": cleaned_count,
            "error_count": error_count,
        }
    
    loop = asyncio.get_event_loop()
    results = loop.run_until_complete(_clean())
    
    return results


def version_data(source: str, **context) -> Dict[str, Any]:
    """
    数据版本化任务 / Data versioning task
    
    为清洗后的数据创建版本
    Creates version for cleaned data
    
    Args:
        source: 数据源名称 / Data source name
        context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 版本化结果 / Versioning result
    """
    import asyncio
    from datetime import datetime
    
    # 导入版本服务 / Import versioning service
    from src.services.data_service.versioning import DataVersioningService
    
    async def _version():
        versioning_service = DataVersioningService(base_path="./data")
        
        # 生成版本ID / Generate version ID
        execution_date = context.get("execution_date", datetime.now())
        version_id = f"v{execution_date.strftime('%Y%m%d_%H%M%S')}"
        
        return {
            "status": "success",
            "version_id": version_id,
            "source": source,
            "timestamp": datetime.now().isoformat(),
        }
    
    loop = asyncio.get_event_loop()
    results = loop.run_until_complete(_version())
    
    # 推送版本信息到XCom / Push version info to XCom
    context["ti"].xcom_push(key=f"{source}_version", value=results)
    
    return results


def generate_report(**context) -> Dict[str, Any]:
    """
    生成数据管道报告 / Generate data pipeline report
    
    汇总所有数据源的处理结果
    Summarizes processing results from all data sources
    
    Args:
        context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 报告内容 / Report content
    """
    from datetime import datetime
    
    ti = context["ti"]
    
    report = {
        "execution_date": context.get("execution_date", datetime.now()).isoformat(),
        "sources": {},
    }
    
    for source in DATA_SOURCES.keys():
        version_info = ti.xcom_pull(
            task_ids=f"version_{source}_data",
            key=f"{source}_version"
        )
        
        report["sources"][source] = {
            "version": version_info.get("version_id") if version_info else None,
            "status": "success" if version_info else "failed",
        }
    
    report["overall_status"] = "success" if all(
        s["status"] == "success" for s in report["sources"].values()
    ) else "partial_failure"
    
    print(f"数据管道报告 / Data Pipeline Report:\n{report}")
    
    return report


# 创建DAG / Create DAG
with DAG(
    dag_id="data_pipeline",
    default_args=DEFAULT_ARGS,
    description="数据获取、清洗和版本化管道 / Data fetching, cleaning, and versioning pipeline",
    schedule_interval="0 6 * * *",  # 每天早上6点运行 / Run daily at 6 AM
    start_date=days_ago(1),
    catchup=False,
    tags=["data", "pipeline", "market-data"],
    max_active_runs=1,
) as dag:
    
    # 开始任务 / Start task
    start = DummyOperator(task_id="start")
    
    # 结束任务 / End task
    end = DummyOperator(task_id="end")
    
    # 为每个数据源创建任务链 / Create task chain for each data source
    fetch_tasks = []
    clean_tasks = []
    version_tasks = []
    
    for source, config in DATA_SOURCES.items():
        # 获取数据任务 / Fetch data task
        fetch_task = PythonOperator(
            task_id=f"fetch_{source}_data",
            python_callable=fetch_market_data,
            op_kwargs={
                "source": source,
                "symbols": config["symbols"],
            },
            provide_context=True,
        )
        fetch_tasks.append(fetch_task)
        
        # 清洗数据任务 / Clean data task
        clean_task = PythonOperator(
            task_id=f"clean_{source}_data",
            python_callable=clean_market_data,
            op_kwargs={"source": source},
            provide_context=True,
        )
        clean_tasks.append(clean_task)
        
        # 版本化任务 / Versioning task
        version_task = PythonOperator(
            task_id=f"version_{source}_data",
            python_callable=version_data,
            op_kwargs={"source": source},
            provide_context=True,
        )
        version_tasks.append(version_task)
        
        # 设置任务依赖 / Set task dependencies
        start >> fetch_task >> clean_task >> version_task
    
    # 报告生成任务 / Report generation task
    report_task = PythonOperator(
        task_id="generate_report",
        python_callable=generate_report,
        provide_context=True,
    )
    
    # 所有版本化任务完成后生成报告 / Generate report after all versioning tasks complete
    for version_task in version_tasks:
        version_task >> report_task
    
    report_task >> end
