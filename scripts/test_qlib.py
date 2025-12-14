"""
Qlib 数据测试脚本 / Qlib Data Test Script
"""
import qlib
from qlib.data import D

# 初始化 Qlib / Initialize Qlib
qlib.init(provider_uri=r'E:\qlib_data\cn_data')

# 获取 CSI300 成分股 / Get CSI300 constituents
instruments = D.instruments(market='csi300')
stock_list = D.list_instruments(instruments)
print(f'CSI300 成分股数量: {len(stock_list)}')

# 获取浦发银行数据 / Get SPDB data
df = D.features(['SH600000'], ['$close', '$volume'], start_time='2020-01-01', end_time='2023-12-31')
print(f'\n浦发银行(600000) 数据:')
print(f'记录数: {len(df)}')
if len(df) > 0:
    print(f'起始: {df.index.get_level_values(1).min()}')
    print(f'结束: {df.index.get_level_values(1).max()}')
    print(f'\n最新数据样本:')
    print(df.tail())
