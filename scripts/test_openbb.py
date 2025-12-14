"""
数据源适配器测试脚本 / Data Source Adapter Test Script

测试Yahoo Finance和OpenBB数据获取
Test fetching data from Yahoo Finance and OpenBB
"""

import asyncio
from datetime import datetime, timedelta


async def test_yfinance_adapter():
    """测试YFinance适配器 / Test YFinance adapter"""
    from src.adapters.data.yfinance_adapter import YFinanceDataAdapter, YFinanceAdapterConfig
    
    print("=" * 60)
    print("Yahoo Finance 数据源适配器测试 / Yahoo Finance Adapter Test")
    print("=" * 60)
    
    # 创建配置
    config = YFinanceAdapterConfig(
        mock_mode=False,  # 使用真实数据 / Use real data
        max_retries=3,
        timeout=30.0
    )
    
    adapter = YFinanceDataAdapter(config=config)
    
    async with adapter:
        # 测试连接 / Test connection
        print("\n1. 测试连接 / Testing connection...")
        connected = await adapter.test_connection()
        print(f"   连接状态 / Connection status: {'✓ 成功' if connected else '✗ 失败'}")
        
        if not connected:
            print("   连接失败，请检查网络 / Connection failed, please check network")
            return
        
        # 测试获取美股数据 / Test fetching US stock data
        print("\n2. 获取美股数据 / Fetching US stock data...")
        symbols = ["AAPL", "MSFT", "GOOGL"]
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        for symbol in symbols:
            try:
                print(f"\n   获取 {symbol} 数据...")
                df = await adapter.fetch_market_data(
                    symbol=symbol,
                    start_date=start_date,
                    end_date=end_date,
                    interval="1d"
                )
                
                print(f"   ✓ {symbol}: {len(df)} 条记录")
                print(f"     日期范围: {df['timestamp'].min()} ~ {df['timestamp'].max()}")
                print(f"     最新收盘价: ${df['close'].iloc[-1]:.2f}")
                print(f"     数据列: {list(df.columns)}")
                
            except Exception as e:
                print(f"   ✗ {symbol} 获取失败: {e}")
        
        # 测试获取ETF数据 / Test fetching ETF data
        print("\n3. 获取ETF数据 / Fetching ETF data...")
        etf_symbols = ["SPY", "QQQ"]
        
        for symbol in etf_symbols:
            try:
                df = await adapter.fetch_market_data(
                    symbol=symbol,
                    start_date=start_date,
                    end_date=end_date,
                    interval="1d"
                )
                print(f"   ✓ {symbol}: {len(df)} 条记录, 最新价: ${df['close'].iloc[-1]:.2f}")
            except Exception as e:
                print(f"   ✗ {symbol} 获取失败: {e}")
        
        # 测试搜索功能 / Test search functionality
        print("\n4. 搜索标的 / Searching symbols...")
        try:
            results = await adapter.search_symbols("apple")
            print(f"   搜索 'apple' 结果: {len(results)} 条")
            for r in results[:3]:
                print(f"     - {r['symbol']}: {r['name']}")
        except Exception as e:
            print(f"   搜索失败: {e}")
        
        # 测试数据验证 / Test data validation
        print("\n5. 数据验证 / Data validation...")
        try:
            df = await adapter.fetch_market_data(
                symbol="AAPL",
                start_date=start_date,
                end_date=end_date
            )
            is_valid = adapter.validate_data(df)
            print(f"   数据验证: {'✓ 通过' if is_valid else '✗ 失败'}")
        except Exception as e:
            print(f"   数据验证失败: {e}")
    
    print("\n" + "=" * 60)
    print("测试完成 / Test completed")
    print("=" * 60)


async def test_direct_yahoo():
    """直接测试Yahoo Finance API / Direct test of Yahoo Finance API"""
    print("\n" + "=" * 60)
    print("直接测试 Yahoo Finance API / Direct Yahoo Finance API Test")
    print("=" * 60)
    
    import httpx
    
    try:
        async with httpx.AsyncClient() as client:
            url = "https://query1.finance.yahoo.com/v8/finance/chart/AAPL?interval=1d&range=5d"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            
            print("\n1. 发送请求...")
            response = await client.get(url, headers=headers)
            print(f"   状态码: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                chart = data.get("chart", {}).get("result", [{}])[0]
                timestamps = chart.get("timestamp", [])
                quote = chart.get("indicators", {}).get("quote", [{}])[0]
                
                print(f"\n2. 解析数据...")
                print(f"   数据点数: {len(timestamps)}")
                print(f"   最新收盘价: ${quote.get('close', [])[-1]:.2f}")
                print(f"   ✓ Yahoo Finance API 访问正常")
            else:
                print(f"   ✗ 请求失败: {response.text}")
                
    except Exception as e:
        print(f"   ✗ 错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    # 先直接测试Yahoo Finance API
    asyncio.run(test_direct_yahoo())
    
    # 再测试YFinance适配器
    asyncio.run(test_yfinance_adapter())
