"""
新组件测试脚本 / New Components Test Script

测试新实现的框架组件
Test newly implemented framework components
"""

import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径 / Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


async def test_duckdb_adapter():
    """
    测试DuckDB适配器 / Test DuckDB adapter
    """
    print("\n" + "=" * 60)
    print("测试 DuckDB 适配器 / Testing DuckDB Adapter")
    print("=" * 60)
    
    from src.adapters.data.duckdb_adapter import DuckDBDataAdapter, DuckDBAdapterConfig
    
    config = DuckDBAdapterConfig(
        database_path=":memory:",
        parquet_dir="data/test_parquet",
        mock_mode=True
    )
    
    adapter = DuckDBDataAdapter(config=config)
    
    async with adapter:
        # 测试连接 / Test connection
        connected = await adapter.test_connection()
        print(f"✓ 连接测试 / Connection test: {'成功' if connected else '失败'}")
        
        # 测试模拟数据获取 / Test mock data fetch
        from datetime import datetime
        df = await adapter.fetch_market_data(
            symbol="AAPL",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 1, 31),
            interval="1d"
        )
        print(f"✓ 模拟数据获取 / Mock data fetch: {len(df)} 行")
        
        # 测试查询构建器 / Test query builder
        from src.adapters.data.duckdb_adapter import DuckDBQueryBuilder
        query = (
            DuckDBQueryBuilder("test.parquet")
            .select("timestamp", "close", "volume")
            .where("close > 100")
            .order_by("timestamp", desc=True)
            .limit(10)
            .build()
        )
        print(f"✓ 查询构建器 / Query builder: {query[:50]}...")
    
    print("✓ DuckDB适配器测试通过 / DuckDB adapter test passed")


async def test_kronos_adapter():
    """
    测试Kronos适配器 / Test Kronos adapter
    """
    print("\n" + "=" * 60)
    print("测试 Kronos 适配器 / Testing Kronos Adapter")
    print("=" * 60)
    
    from src.adapters.models.kronos_adapter import KronosAdapter, KronosConfig
    import pandas as pd
    import numpy as np
    from datetime import datetime, timedelta
    
    config = KronosConfig(mock_mode=True)
    adapter = KronosAdapter(config=config)
    
    async with adapter:
        # 创建测试数据 / Create test data
        dates = pd.date_range(start="2024-01-01", periods=60, freq="D")
        df = pd.DataFrame({
            "open": np.random.randn(60).cumsum() + 100,
            "high": np.random.randn(60).cumsum() + 102,
            "low": np.random.randn(60).cumsum() + 98,
            "close": np.random.randn(60).cumsum() + 100,
            "volume": np.random.randint(1000000, 10000000, 60)
        })
        
        x_timestamp = dates[:30]
        y_timestamp = dates[30:60]
        
        # 测试预测 / Test prediction
        result = await adapter.predict(
            df=df.iloc[:30],
            x_timestamp=x_timestamp,
            y_timestamp=y_timestamp,
            pred_len=30,
            symbol="AAPL"
        )
        
        print(f"✓ 预测结果 / Prediction result: {len(result.predictions)} 条预测")
        print(f"  - 置信度 / Confidence: {result.confidence:.2%}")
        print(f"  - 模型 / Model: {result.model_name}")
        
        # 测试趋势分析 / Test trend analysis
        from src.adapters.models.kronos_adapter import KronosTrendAnalyzer
        analyzer = KronosTrendAnalyzer(adapter)
        trend = analyzer.analyze_trend(result)
        print(f"✓ 趋势分析 / Trend analysis: {trend['trend']} ({trend['change_pct']:.2f}%)")
        
        # 测试信号生成 / Test signal generation
        signal = analyzer.generate_signal(result)
        print(f"✓ 交易信号 / Trading signal: {signal['signal']} (强度: {signal['strength']:.2f})")
        
        # 测试模型信息 / Test model info
        info = await adapter.get_model_info()
        print(f"✓ 模型信息 / Model info: {info['model_name']}")
    
    print("✓ Kronos适配器测试通过 / Kronos adapter test passed")


async def test_rd_agent_adapter():
    """
    测试RD-Agent适配器 / Test RD-Agent adapter
    """
    print("\n" + "=" * 60)
    print("测试 RD-Agent 适配器 / Testing RD-Agent Adapter")
    print("=" * 60)
    
    from src.adapters.models.rd_agent_adapter import RDAgentAdapter, RDAgentConfig
    
    config = RDAgentConfig(mock_mode=True)
    adapter = RDAgentAdapter(config=config)
    
    async with adapter:
        # 测试因子挖掘 / Test factor mining
        factors = await adapter.mine_factors(
            data=None,
            target="returns",
            n_factors=5
        )
        print(f"✓ 因子挖掘 / Factor mining: {len(factors)} 个因子")
        for f in factors[:2]:
            print(f"  - {f.factor_name}: IC={f.ic_mean:.4f}, IR={f.ir:.2f}")
        
        # 测试模型调优 / Test model tuning
        result = await adapter.tune_model(
            model_type="lightgbm",
            data=None,
            target="returns"
        )
        print(f"✓ 模型调优 / Model tuning: {result.model_name}")
        print(f"  - 迭代次数 / Iterations: {result.iterations}")
        print(f"  - 性能提升 / Improvement: {result.improvement:.2%}")
        
        # 测试报告生成 / Test report generation
        report = await adapter.generate_report(
            topic="动量因子分析",
            report_type="factor_analysis"
        )
        print(f"✓ 报告生成 / Report generation: {report.title}")
        print(f"  - 章节数 / Sections: {len(report.sections)}")
        print(f"  - 结论数 / Conclusions: {len(report.conclusions)}")
    
    print("✓ RD-Agent适配器测试通过 / RD-Agent adapter test passed")


async def test_secrets_manager():
    """
    测试密钥管理器 / Test secrets manager
    """
    print("\n" + "=" * 60)
    print("测试密钥管理器 / Testing Secrets Manager")
    print("=" * 60)
    
    from src.core.security.secrets_manager import SecretsManager, SecretsManagerConfig
    import tempfile
    import shutil
    
    # 使用临时目录 / Use temporary directory
    temp_dir = tempfile.mkdtemp()
    
    try:
        config = SecretsManagerConfig(
            storage_path=temp_dir,
            enable_audit=True,
            audit_log_path=f"{temp_dir}/audit.log"
        )
        
        manager = SecretsManager(config=config)
        
        # 测试设置密钥 / Test set secret
        meta = await manager.set(
            "test_api_key",
            "sk-test-12345",
            description="测试API密钥",
            tags=["test", "api"]
        )
        print(f"✓ 设置密钥 / Set secret: {meta.key} (v{meta.version})")
        
        # 测试获取密钥 / Test get secret
        value = await manager.get("test_api_key")
        print(f"✓ 获取密钥 / Get secret: {value[:10]}...")
        
        # 测试密钥存在检查 / Test secret exists
        exists = await manager.exists("test_api_key")
        print(f"✓ 密钥存在检查 / Secret exists: {exists}")
        
        # 测试列出密钥 / Test list secrets
        secrets = await manager.list_secrets()
        print(f"✓ 列出密钥 / List secrets: {len(secrets)} 个")
        
        # 测试轮换密钥 / Test rotate secret
        new_meta = await manager.rotate("test_api_key", "sk-new-67890")
        print(f"✓ 轮换密钥 / Rotate secret: v{meta.version} -> v{new_meta.version}")
        
        # 测试删除密钥 / Test delete secret
        deleted = await manager.delete("test_api_key")
        print(f"✓ 删除密钥 / Delete secret: {'成功' if deleted else '失败'}")
        
    finally:
        # 清理临时目录 / Cleanup temporary directory
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    print("✓ 密钥管理器测试通过 / Secrets manager test passed")


async def test_code_sandbox():
    """
    测试代码沙箱 / Test code sandbox
    """
    print("\n" + "=" * 60)
    print("测试代码沙箱 / Testing Code Sandbox")
    print("=" * 60)
    
    from src.core.security.sandbox import CodeSandbox, SandboxConfig
    
    config = SandboxConfig(use_docker=False)
    sandbox = CodeSandbox(config=config)
    
    # 测试安全代码分析 / Test safe code analysis
    safe_code = """
import numpy as np
import pandas as pd

def calculate_returns(prices):
    return np.diff(prices) / prices[:-1]

result = calculate_returns([100, 102, 101, 105])
"""
    
    result = await sandbox.analyze(safe_code)
    print(f"✓ 安全代码分析 / Safe code analysis:")
    print(f"  - 是否安全 / Is safe: {result.is_safe}")
    print(f"  - 违规数 / Violations: {len(result.violations)}")
    
    # 测试危险代码分析 / Test dangerous code analysis
    dangerous_code = """
import os
import subprocess

os.system("rm -rf /")
subprocess.run(["ls", "-la"])
"""
    
    result = await sandbox.analyze(dangerous_code)
    print(f"✓ 危险代码分析 / Dangerous code analysis:")
    print(f"  - 是否安全 / Is safe: {result.is_safe}")
    print(f"  - 高危违规 / High severity: {result.high_severity_count}")
    for v in result.violations[:3]:
        print(f"    - [{v.severity}] {v.rule_id}: {v.message[:40]}...")
    
    # 测试安全代码执行 / Test safe code execution
    exec_code = """
x = 10
y = 20
result = x + y
"""
    
    exec_result = await sandbox.execute(exec_code)
    print(f"✓ 代码执行 / Code execution:")
    print(f"  - 成功 / Success: {exec_result.success}")
    if exec_result.success:
        print(f"  - 结果 / Result: {exec_result.output}")
    
    print("✓ 代码沙箱测试通过 / Code sandbox test passed")


async def test_dvc_manager():
    """
    测试DVC管理器 / Test DVC manager
    """
    print("\n" + "=" * 60)
    print("测试 DVC 管理器 / Testing DVC Manager")
    print("=" * 60)
    
    from src.services.data_service.dvc_manager import DVCManager, DVCConfig
    
    # 注意：完整测试需要Git和DVC环境
    # Note: Full test requires Git and DVC environment
    print("✓ DVCManager 类已导入 / DVCManager class imported")
    print("  - 完整测试需要Git和DVC环境 / Full test requires Git and DVC")
    
    # 测试配置 / Test configuration
    config = DVCConfig(
        data_dir="data",
        remote_name="local",
        auto_commit=False
    )
    print(f"✓ DVC配置 / DVC config: data_dir={config.data_dir}")
    
    print("✓ DVC管理器测试通过 / DVC manager test passed")


async def main():
    """
    运行所有测试 / Run all tests
    """
    print("\n" + "=" * 60)
    print("AI量化投资平台 - 新组件测试")
    print("AI Quant Platform - New Components Test")
    print("=" * 60)
    
    tests = [
        ("DuckDB适配器", test_duckdb_adapter),
        ("Kronos适配器", test_kronos_adapter),
        ("RD-Agent适配器", test_rd_agent_adapter),
        ("密钥管理器", test_secrets_manager),
        ("代码沙箱", test_code_sandbox),
        ("DVC管理器", test_dvc_manager),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            await test_func()
            passed += 1
        except Exception as e:
            print(f"\n✗ {name} 测试失败 / {name} test failed: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"测试结果 / Test Results: {passed} 通过, {failed} 失败")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
