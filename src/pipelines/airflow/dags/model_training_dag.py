"""
模型训练DAG / Model Training DAG

定期触发模型再训练和评估
Periodically trigger model retraining and evaluation
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.dummy import DummyOperator
from airflow.utils.dates import days_ago


# DAG默认参数 / DAG default arguments
DEFAULT_ARGS = {
    "owner": "quant_platform",
    "depends_on_past": False,
    "email_on_failure": True,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=10),
    "execution_timeout": timedelta(hours=6),
}

# 模型配置 / Model configuration
MODEL_CONFIGS = {
    "kronos_small": {
        "model_name": "NeoQuasar/Kronos-small",
        "tokenizer_name": "NeoQuasar/Kronos-Tokenizer-base",
        "symbols": ["AAPL", "MSFT", "GOOGL"],
        "lookback": 400,
        "pred_len": 30,
    },
}


def check_data_availability(**context) -> str:
    """
    检查数据可用性 / Check data availability
    
    决定是否继续训练流程
    Decide whether to continue training process
    
    Returns:
        str: 下一个任务ID / Next task ID
    """
    import asyncio
    import sys
    sys.path.insert(0, "/opt/airflow/dags/src")
    
    from src.adapters.data.duckdb_adapter import DuckDBDataAdapter, DuckDBAdapterConfig
    
    async def _check():
        config = DuckDBAdapterConfig(parquet_dir="data/parquet")
        adapter = DuckDBDataAdapter(config=config)
        
        async with adapter:
            symbols = await adapter.list_symbols()
            
            if len(symbols) < 3:
                return "skip_training"
            
            # 检查数据新鲜度 / Check data freshness
            for symbol in symbols[:3]:
                info = await adapter.get_data_info(symbol)
                if info.get("row_count", 0) < 100:
                    return "skip_training"
            
            return "prepare_training_data"
    
    return asyncio.run(_check())


def prepare_training_data(model_name: str, model_config: Dict[str, Any], **context) -> Dict[str, Any]:
    """
    准备训练数据 / Prepare training data
    
    Args:
        model_name: 模型名称 / Model name
        model_config: 模型配置 / Model configuration
        **context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 数据准备结果 / Data preparation result
    """
    import asyncio
    import sys
    sys.path.insert(0, "/opt/airflow/dags/src")
    
    from src.adapters.data.duckdb_adapter import DuckDBDataAdapter, DuckDBAdapterConfig
    import pandas as pd
    
    async def _prepare():
        config = DuckDBAdapterConfig(parquet_dir="data/parquet")
        adapter = DuckDBDataAdapter(config=config)
        
        symbols = model_config["symbols"]
        lookback = model_config["lookback"]
        
        training_data = []
        
        async with adapter:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=lookback * 2)
            
            for symbol in symbols:
                try:
                    df = await adapter.fetch_market_data(
                        symbol=symbol,
                        start_date=start_date,
                        end_date=end_date,
                        interval="1d"
                    )
                    
                    if len(df) >= lookback:
                        training_data.append({
                            "symbol": symbol,
                            "rows": len(df),
                            "start_date": df["timestamp"].min().isoformat(),
                            "end_date": df["timestamp"].max().isoformat()
                        })
                except Exception as e:
                    training_data.append({
                        "symbol": symbol,
                        "error": str(e)
                    })
        
        return {
            "model_name": model_name,
            "training_data": training_data,
            "total_symbols": len(training_data),
            "timestamp": datetime.now().isoformat()
        }
    
    return asyncio.run(_prepare())


def run_model_inference(model_name: str, model_config: Dict[str, Any], **context) -> Dict[str, Any]:
    """
    运行模型推理 / Run model inference
    
    Args:
        model_name: 模型名称 / Model name
        model_config: 模型配置 / Model configuration
        **context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 推理结果 / Inference result
    """
    import asyncio
    import sys
    sys.path.insert(0, "/opt/airflow/dags/src")
    
    from src.adapters.models.kronos_adapter import KronosAdapter, KronosConfig
    from src.adapters.data.duckdb_adapter import DuckDBDataAdapter, DuckDBAdapterConfig
    import pandas as pd
    
    async def _inference():
        # 配置Kronos适配器 / Configure Kronos adapter
        kronos_config = KronosConfig(
            model_name=model_config["model_name"],
            tokenizer_name=model_config["tokenizer_name"],
            mock_mode=True  # 使用mock模式进行测试 / Use mock mode for testing
        )
        kronos_adapter = KronosAdapter(config=kronos_config)
        
        # 配置数据适配器 / Configure data adapter
        data_config = DuckDBAdapterConfig(parquet_dir="data/parquet")
        data_adapter = DuckDBDataAdapter(config=data_config)
        
        results = []
        
        async with kronos_adapter, data_adapter:
            symbols = model_config["symbols"]
            lookback = model_config["lookback"]
            pred_len = model_config["pred_len"]
            
            for symbol in symbols:
                try:
                    # 获取历史数据 / Get historical data
                    end_date = datetime.now()
                    start_date = end_date - timedelta(days=lookback * 2)
                    
                    df = await data_adapter.fetch_market_data(
                        symbol=symbol,
                        start_date=start_date,
                        end_date=end_date,
                        interval="1d"
                    )
                    
                    if len(df) < lookback:
                        results.append({
                            "symbol": symbol,
                            "status": "skipped",
                            "reason": "insufficient_data"
                        })
                        continue
                    
                    # 准备时间戳 / Prepare timestamps
                    x_df = df.tail(lookback)
                    x_timestamp = pd.DatetimeIndex(x_df["timestamp"])
                    
                    # 生成预测时间戳 / Generate prediction timestamps
                    last_date = x_timestamp[-1]
                    y_timestamp = pd.date_range(
                        start=last_date + timedelta(days=1),
                        periods=pred_len,
                        freq="D"
                    )
                    
                    # 执行预测 / Execute prediction
                    prediction = await kronos_adapter.predict(
                        df=x_df[["open", "high", "low", "close", "volume"]],
                        x_timestamp=x_timestamp,
                        y_timestamp=y_timestamp,
                        pred_len=pred_len,
                        symbol=symbol
                    )
                    
                    results.append({
                        "symbol": symbol,
                        "status": "success",
                        "pred_len": prediction.pred_len,
                        "confidence": prediction.confidence,
                        "first_pred_close": prediction.predictions[0]["close"] if prediction.predictions else None,
                        "last_pred_close": prediction.predictions[-1]["close"] if prediction.predictions else None
                    })
                    
                except Exception as e:
                    results.append({
                        "symbol": symbol,
                        "status": "failed",
                        "error": str(e)
                    })
        
        return {
            "model_name": model_name,
            "results": results,
            "success_count": len([r for r in results if r.get("status") == "success"]),
            "timestamp": datetime.now().isoformat()
        }
    
    return asyncio.run(_inference())


def evaluate_model_performance(model_name: str, **context) -> Dict[str, Any]:
    """
    评估模型性能 / Evaluate model performance
    
    Args:
        model_name: 模型名称 / Model name
        **context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 评估结果 / Evaluation result
    """
    # 从XCom获取推理结果 / Get inference results from XCom
    ti = context["ti"]
    inference_result = ti.xcom_pull(task_ids=f"inference_{model_name}")
    
    if not inference_result:
        return {
            "model_name": model_name,
            "status": "no_data",
            "timestamp": datetime.now().isoformat()
        }
    
    results = inference_result.get("results", [])
    success_results = [r for r in results if r.get("status") == "success"]
    
    if not success_results:
        return {
            "model_name": model_name,
            "status": "no_successful_predictions",
            "timestamp": datetime.now().isoformat()
        }
    
    # 计算平均置信度 / Calculate average confidence
    avg_confidence = sum(r.get("confidence", 0) for r in success_results) / len(success_results)
    
    return {
        "model_name": model_name,
        "status": "evaluated",
        "total_predictions": len(results),
        "successful_predictions": len(success_results),
        "average_confidence": avg_confidence,
        "timestamp": datetime.now().isoformat()
    }


def register_model_version(model_name: str, **context) -> Dict[str, Any]:
    """
    注册模型版本到MLflow / Register model version to MLflow
    
    Args:
        model_name: 模型名称 / Model name
        **context: Airflow上下文 / Airflow context
    
    Returns:
        Dict: 注册结果 / Registration result
    """
    import asyncio
    import sys
    sys.path.insert(0, "/opt/airflow/dags/src")
    
    # 获取评估结果 / Get evaluation result
    ti = context["ti"]
    eval_result = ti.xcom_pull(task_ids=f"evaluate_{model_name}")
    
    if not eval_result or eval_result.get("status") != "evaluated":
        return {
            "model_name": model_name,
            "status": "skipped",
            "reason": "evaluation_failed",
            "timestamp": datetime.now().isoformat()
        }
    
    # TODO: 实际的MLflow注册逻辑 / TODO: Actual MLflow registration logic
    # 这里使用模拟实现 / Using mock implementation here
    
    return {
        "model_name": model_name,
        "status": "registered",
        "version": f"v_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "metrics": {
            "average_confidence": eval_result.get("average_confidence", 0),
            "successful_predictions": eval_result.get("successful_predictions", 0)
        },
        "timestamp": datetime.now().isoformat()
    }


def skip_training(**context) -> Dict[str, Any]:
    """
    跳过训练 / Skip training
    """
    return {
        "status": "skipped",
        "reason": "data_not_available",
        "timestamp": datetime.now().isoformat()
    }


# 创建DAG / Create DAG
with DAG(
    dag_id="weekly_model_training",
    default_args=DEFAULT_ARGS,
    description="每周模型训练和评估 / Weekly model training and evaluation",
    schedule_interval="0 2 * * 0",  # 每周日02:00 / Every Sunday 02:00
    start_date=days_ago(1),
    catchup=False,
    tags=["model", "training", "weekly"],
) as dag:
    
    # 开始任务 / Start task
    start = DummyOperator(task_id="start")
    
    # 检查数据可用性 / Check data availability
    check_data = BranchPythonOperator(
        task_id="check_data_availability",
        python_callable=check_data_availability,
    )
    
    # 跳过训练 / Skip training
    skip = PythonOperator(
        task_id="skip_training",
        python_callable=skip_training,
    )
    
    # 准备训练数据 / Prepare training data
    prepare_data = DummyOperator(task_id="prepare_training_data")
    
    # 为每个模型创建任务 / Create tasks for each model
    inference_tasks = []
    evaluate_tasks = []
    register_tasks = []
    
    for model_name, model_config in MODEL_CONFIGS.items():
        # 推理任务 / Inference task
        inference_task = PythonOperator(
            task_id=f"inference_{model_name}",
            python_callable=run_model_inference,
            op_kwargs={
                "model_name": model_name,
                "model_config": model_config,
            },
        )
        inference_tasks.append(inference_task)
        
        # 评估任务 / Evaluation task
        evaluate_task = PythonOperator(
            task_id=f"evaluate_{model_name}",
            python_callable=evaluate_model_performance,
            op_kwargs={"model_name": model_name},
        )
        evaluate_tasks.append(evaluate_task)
        
        # 注册任务 / Registration task
        register_task = PythonOperator(
            task_id=f"register_{model_name}",
            python_callable=register_model_version,
            op_kwargs={"model_name": model_name},
        )
        register_tasks.append(register_task)
        
        # 设置依赖 / Set dependencies
        prepare_data >> inference_task >> evaluate_task >> register_task
    
    # 结束任务 / End task
    end = DummyOperator(task_id="end", trigger_rule="none_failed_min_one_success")
    
    # 设置依赖关系 / Set dependencies
    start >> check_data
    check_data >> skip >> end
    check_data >> prepare_data
    
    for register_task in register_tasks:
        register_task >> end
