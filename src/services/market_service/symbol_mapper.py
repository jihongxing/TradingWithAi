"""
标的映射服务 / Symbol Mapper Service

提供内部标的代码与外部数据源代码的映射功能
Provides mapping between internal and external symbol codes

Requirements: 7.1, 7.2, 7.3, 7.4
"""

import logging
from difflib import SequenceMatcher
from typing import List, Optional, Tuple

from src.adapters.markets.interfaces import SymbolMapperInterface
from src.adapters.markets.models import MarketType, SymbolInfo
from src.services.market_service.repository import SymbolMappingRepository

logger = logging.getLogger(__name__)


class SymbolMapperService(SymbolMapperInterface):
    """
    标的映射服务实现 / Symbol Mapper Service Implementation
    
    处理不同数据源之间的标的代码映射
    Handles symbol code mapping between different data sources
    
    Requirements: 7.1, 7.2, 7.3, 7.4
    """
    
    # 内置映射规则 / Built-in mapping rules
    BUILTIN_MAPPINGS = {
        # A股代码转换规则 / CN Stock code conversion rules
        "cn_stock": {
            "tushare": lambda s: s,  # 000001.SZ
            "qlib": lambda s: f"{s.split('.')[1]}{s.split('.')[0]}" if "." in s else s,  # SZ000001
            "wind": lambda s: s,  # 000001.SZ
        },
        # 美股代码转换规则 / US Stock code conversion rules
        "us_stock": {
            "yahoo": lambda s: s,  # AAPL
            "alpha_vantage": lambda s: s,  # AAPL
        },
        # 加密货币代码转换规则 / Crypto code conversion rules
        "crypto": {
            "binance": lambda s: s.replace("/", ""),  # BTCUSDT
            "ccxt": lambda s: s,  # BTC/USDT
        },
    }
    
    def __init__(self, repository: Optional[SymbolMappingRepository] = None):
        """
        初始化映射服务 / Initialize mapper service
        
        Args:
            repository: 映射数据仓储 / Mapping repository
        """
        self._repository = repository
        self._cache = {}  # 简单缓存 / Simple cache
    
    async def register_mapping(
        self,
        internal_symbol: str,
        external_symbol: str,
        source: str,
        market_type: MarketType,
    ) -> bool:
        """
        注册标的映射 / Register symbol mapping
        
        Args:
            internal_symbol: 内部标的代码 / Internal symbol code
            external_symbol: 外部标的代码 / External symbol code
            source: 数据源 / Data source
            market_type: 市场类型 / Market type
            
        Returns:
            bool: 是否成功 / Whether successful
            
        Requirements: 7.1
        """
        try:
            if self._repository:
                await self._repository.create(
                    internal_symbol=internal_symbol,
                    external_symbol=external_symbol,
                    source=source,
                    market_type=market_type,
                )
            
            # 更新缓存 / Update cache
            cache_key = (internal_symbol, source, market_type.value)
            self._cache[cache_key] = external_symbol
            
            logger.debug(f"Registered mapping: {internal_symbol} -> {external_symbol} ({source})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to register mapping: {e}")
            return False
    
    async def to_external(
        self,
        internal_symbol: str,
        source: str,
        market_type: Optional[MarketType] = None,
    ) -> Optional[str]:
        """
        转换为外部代码 / Convert to external symbol
        
        Args:
            internal_symbol: 内部标的代码 / Internal symbol code
            source: 数据源 / Data source
            market_type: 市场类型 / Market type
            
        Returns:
            Optional[str]: 外部标的代码 / External symbol code
            
        Requirements: 7.1
        """
        # 1. 检查缓存 / Check cache
        cache_key = (internal_symbol, source, market_type.value if market_type else None)
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # 2. 查询数据库 / Query database
        if self._repository:
            external = await self._repository.get_external(internal_symbol, source, market_type)
            if external:
                self._cache[cache_key] = external
                return external
        
        # 3. 使用内置规则 / Use built-in rules
        if market_type:
            rules = self.BUILTIN_MAPPINGS.get(market_type.value, {})
            converter = rules.get(source)
            if converter:
                return converter(internal_symbol)
        
        # 4. 默认返回原代码 / Default return original
        return internal_symbol
    
    async def to_internal(
        self,
        external_symbol: str,
        source: str,
        market_type: Optional[MarketType] = None,
    ) -> Optional[str]:
        """
        转换为内部代码 / Convert to internal symbol
        
        Args:
            external_symbol: 外部标的代码 / External symbol code
            source: 数据源 / Data source
            market_type: 市场类型 / Market type
            
        Returns:
            Optional[str]: 内部标的代码 / Internal symbol code
            
        Requirements: 7.1
        """
        # 查询数据库 / Query database
        if self._repository:
            internal = await self._repository.get_internal(external_symbol, source, market_type)
            if internal:
                return internal
        
        # 默认返回原代码 / Default return original
        return external_symbol
    
    async def fuzzy_match(
        self,
        query: str,
        market_type: Optional[MarketType] = None,
        limit: int = 10,
    ) -> List[Tuple[str, float]]:
        """
        模糊匹配 / Fuzzy match
        
        使用字符串相似度算法进行模糊匹配
        Uses string similarity algorithm for fuzzy matching
        
        Args:
            query: 查询字符串 / Query string
            market_type: 市场类型 / Market type
            limit: 返回数量限制 / Result limit
            
        Returns:
            List[Tuple[str, float]]: 匹配结果 [(标的代码, 置信度)] / Match results
            
        Requirements: 7.3
        """
        # 如果有仓储，使用数据库模糊搜索 / Use database fuzzy search if available
        if self._repository:
            return await self._repository.fuzzy_search(query, market_type, limit)
        
        # 否则使用缓存进行本地匹配 / Otherwise use local cache matching
        results = []
        query_lower = query.lower()
        
        for (symbol, source, mtype), external in self._cache.items():
            if market_type and mtype != market_type.value:
                continue
            
            # 计算相似度 / Calculate similarity
            similarity = SequenceMatcher(None, query_lower, symbol.lower()).ratio()
            
            if similarity > 0.3:  # 最低阈值 / Minimum threshold
                results.append((symbol, similarity))
        
        # 按相似度排序 / Sort by similarity
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]
    
    async def disambiguate(
        self,
        symbol: str,
        exchange: Optional[str] = None,
        market_type: Optional[MarketType] = None,
    ) -> List[SymbolInfo]:
        """
        消歧义 / Disambiguate
        
        处理多上市标的的消歧义
        Handles disambiguation for multi-listed symbols
        
        Args:
            symbol: 标的代码 / Symbol code
            exchange: 交易所 / Exchange
            market_type: 市场类型 / Market type
            
        Returns:
            List[SymbolInfo]: 可能的标的列表 / List of possible symbols
            
        Requirements: 7.2
        """
        results = []
        
        # 常见的多上市情况 / Common multi-listing cases
        # 例如: 同一公司在A股和港股上市 / e.g., same company listed in A-share and HK
        
        if market_type == MarketType.CN_STOCK or market_type is None:
            # 检查上交所和深交所 / Check SSE and SZSE
            for ex in ["SH", "SZ"]:
                if exchange and exchange != ex:
                    continue
                
                full_symbol = f"{symbol}.{ex}" if "." not in symbol else symbol
                results.append(SymbolInfo(
                    symbol=full_symbol,
                    name=symbol,
                    market_type=MarketType.CN_STOCK,
                    exchange=ex,
                    currency="CNY",
                ))
        
        if market_type == MarketType.HK_STOCK or market_type is None:
            # 港股 / HK Stock
            results.append(SymbolInfo(
                symbol=f"{symbol}.HK" if "." not in symbol else symbol,
                name=symbol,
                market_type=MarketType.HK_STOCK,
                exchange="HKEX",
                currency="HKD",
            ))
        
        # 如果指定了交易所，过滤结果 / Filter by exchange if specified
        if exchange:
            results = [r for r in results if r.exchange == exchange]
        
        return results
    
    async def get_all_mappings(
        self,
        internal_symbol: str,
    ) -> dict:
        """
        获取标的的所有映射 / Get all mappings for a symbol
        
        Args:
            internal_symbol: 内部标的代码 / Internal symbol code
            
        Returns:
            dict: 各数据源的映射 {source: external_symbol} / Mappings by source
        """
        mappings = {}
        
        # 从缓存获取 / Get from cache
        for (symbol, source, mtype), external in self._cache.items():
            if symbol == internal_symbol:
                mappings[source] = external
        
        return mappings
