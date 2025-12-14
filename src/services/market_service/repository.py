"""
市场服务数据访问层 / Market Service Repository Layer

提供市场适配器、标的映射、市场日历等数据的CRUD操作
Provides CRUD operations for market adapters, symbol mappings, calendars, etc.

Requirements: 5.1, 7.1, 9.2
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.adapters.markets.models import MarketType


# ============================================================================
# 市场适配器仓储 / Market Adapter Repository
# ============================================================================

class MarketAdapterRepository:
    """
    市场适配器数据访问 / Market Adapter Data Access
    
    管理市场数据适配器的配置信息
    Manages market data adapter configuration
    
    Requirements: 5.1
    """
    
    def __init__(self, session: AsyncSession):
        """
        初始化仓储 / Initialize repository
        
        Args:
            session: 数据库会话 / Database session
        """
        self._session = session
    
    async def create(
        self,
        name: str,
        market_type: MarketType,
        adapter_class: str,
        config: Dict[str, Any],
        credentials_key: Optional[str] = None,
        is_primary: bool = False,
        priority: int = 0,
        rate_limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        创建适配器配置 / Create adapter configuration
        
        Args:
            name: 适配器名称 / Adapter name
            market_type: 市场类型 / Market type
            adapter_class: 适配器类路径 / Adapter class path
            config: 配置信息 / Configuration
            credentials_key: 凭证密钥名 / Credentials key name
            is_primary: 是否主数据源 / Whether primary
            priority: 优先级 / Priority
            rate_limit: 速率限制 / Rate limit
            
        Returns:
            Dict[str, Any]: 创建的记录 / Created record
        """
        query = """
            INSERT INTO market_adapters 
            (name, market_type, adapter_class, config, credentials_key, 
             is_primary, priority, rate_limit)
            VALUES (:name, :market_type, :adapter_class, :config, :credentials_key,
                    :is_primary, :priority, :rate_limit)
            RETURNING *
        """
        result = await self._session.execute(
            query,
            {
                "name": name,
                "market_type": market_type.value,
                "adapter_class": adapter_class,
                "config": config,
                "credentials_key": credentials_key,
                "is_primary": is_primary,
                "priority": priority,
                "rate_limit": rate_limit,
            }
        )
        row = result.fetchone()
        return dict(row._mapping) if row else {}
    
    async def get_by_id(self, adapter_id: UUID) -> Optional[Dict[str, Any]]:
        """
        根据ID获取适配器 / Get adapter by ID
        
        Args:
            adapter_id: 适配器ID / Adapter ID
            
        Returns:
            Optional[Dict[str, Any]]: 适配器记录 / Adapter record
        """
        query = "SELECT * FROM market_adapters WHERE id = :id"
        result = await self._session.execute(query, {"id": adapter_id})
        row = result.fetchone()
        return dict(row._mapping) if row else None
    
    async def get_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """
        根据名称获取适配器 / Get adapter by name
        
        Args:
            name: 适配器名称 / Adapter name
            
        Returns:
            Optional[Dict[str, Any]]: 适配器记录 / Adapter record
        """
        query = "SELECT * FROM market_adapters WHERE name = :name"
        result = await self._session.execute(query, {"name": name})
        row = result.fetchone()
        return dict(row._mapping) if row else None
    
    async def list_by_market(
        self,
        market_type: MarketType,
        enabled_only: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        列出市场的所有适配器 / List all adapters for market
        
        Args:
            market_type: 市场类型 / Market type
            enabled_only: 仅启用的 / Only enabled
            
        Returns:
            List[Dict[str, Any]]: 适配器列表 / Adapter list
        """
        query = """
            SELECT * FROM market_adapters 
            WHERE market_type = :market_type
        """
        if enabled_only:
            query += " AND is_enabled = true"
        query += " ORDER BY priority DESC, is_primary DESC"
        
        result = await self._session.execute(
            query, {"market_type": market_type.value}
        )
        return [dict(row._mapping) for row in result.fetchall()]
    
    async def get_primary(self, market_type: MarketType) -> Optional[Dict[str, Any]]:
        """
        获取主适配器 / Get primary adapter
        
        Args:
            market_type: 市场类型 / Market type
            
        Returns:
            Optional[Dict[str, Any]]: 主适配器 / Primary adapter
        """
        query = """
            SELECT * FROM market_adapters 
            WHERE market_type = :market_type 
              AND is_primary = true 
              AND is_enabled = true
            LIMIT 1
        """
        result = await self._session.execute(
            query, {"market_type": market_type.value}
        )
        row = result.fetchone()
        return dict(row._mapping) if row else None

    
    async def update_health_status(
        self,
        adapter_id: UUID,
        status: str,
    ) -> bool:
        """
        更新健康状态 / Update health status
        
        Args:
            adapter_id: 适配器ID / Adapter ID
            status: 健康状态 / Health status
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        query = """
            UPDATE market_adapters 
            SET health_status = :status, 
                last_health_check = NOW(),
                updated_at = NOW()
            WHERE id = :id
        """
        result = await self._session.execute(
            query, {"id": adapter_id, "status": status}
        )
        return result.rowcount > 0
    
    async def set_enabled(self, adapter_id: UUID, enabled: bool) -> bool:
        """
        设置启用状态 / Set enabled status
        
        Args:
            adapter_id: 适配器ID / Adapter ID
            enabled: 是否启用 / Whether enabled
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        query = """
            UPDATE market_adapters 
            SET is_enabled = :enabled, updated_at = NOW()
            WHERE id = :id
        """
        result = await self._session.execute(
            query, {"id": adapter_id, "enabled": enabled}
        )
        return result.rowcount > 0


# ============================================================================
# 标的映射仓储 / Symbol Mapping Repository
# ============================================================================

class SymbolMappingRepository:
    """
    标的映射数据访问 / Symbol Mapping Data Access
    
    管理内部标的代码与外部数据源代码的映射关系
    Manages mapping between internal and external symbol codes
    
    Requirements: 7.1
    """
    
    def __init__(self, session: AsyncSession):
        """
        初始化仓储 / Initialize repository
        
        Args:
            session: 数据库会话 / Database session
        """
        self._session = session
    
    async def create(
        self,
        internal_symbol: str,
        external_symbol: str,
        source: str,
        market_type: MarketType,
        exchange: Optional[str] = None,
        symbol_name: Optional[str] = None,
        confidence: float = 1.0,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        创建标的映射 / Create symbol mapping
        
        Args:
            internal_symbol: 内部代码 / Internal symbol
            external_symbol: 外部代码 / External symbol
            source: 数据源 / Data source
            market_type: 市场类型 / Market type
            exchange: 交易所 / Exchange
            symbol_name: 标的名称 / Symbol name
            confidence: 置信度 / Confidence
            metadata: 元数据 / Metadata
            
        Returns:
            Dict[str, Any]: 创建的记录 / Created record
        """
        query = """
            INSERT INTO symbol_mappings 
            (internal_symbol, external_symbol, source, market_type, 
             exchange, symbol_name, confidence, metadata)
            VALUES (:internal_symbol, :external_symbol, :source, :market_type,
                    :exchange, :symbol_name, :confidence, :metadata)
            ON CONFLICT (internal_symbol, source, market_type) 
            DO UPDATE SET 
                external_symbol = EXCLUDED.external_symbol,
                exchange = EXCLUDED.exchange,
                symbol_name = EXCLUDED.symbol_name,
                confidence = EXCLUDED.confidence,
                metadata = EXCLUDED.metadata,
                updated_at = NOW()
            RETURNING *
        """
        result = await self._session.execute(
            query,
            {
                "internal_symbol": internal_symbol,
                "external_symbol": external_symbol,
                "source": source,
                "market_type": market_type.value,
                "exchange": exchange,
                "symbol_name": symbol_name,
                "confidence": confidence,
                "metadata": metadata or {},
            }
        )
        row = result.fetchone()
        return dict(row._mapping) if row else {}
    
    async def get_external(
        self,
        internal_symbol: str,
        source: str,
        market_type: Optional[MarketType] = None,
    ) -> Optional[str]:
        """
        获取外部代码 / Get external symbol
        
        Args:
            internal_symbol: 内部代码 / Internal symbol
            source: 数据源 / Data source
            market_type: 市场类型 / Market type
            
        Returns:
            Optional[str]: 外部代码 / External symbol
        """
        query = """
            SELECT external_symbol FROM symbol_mappings 
            WHERE internal_symbol = :internal_symbol 
              AND source = :source 
              AND is_active = true
        """
        params = {"internal_symbol": internal_symbol, "source": source}
        
        if market_type:
            query += " AND market_type = :market_type"
            params["market_type"] = market_type.value
        
        result = await self._session.execute(query, params)
        row = result.fetchone()
        return row[0] if row else None
    
    async def get_internal(
        self,
        external_symbol: str,
        source: str,
        market_type: Optional[MarketType] = None,
    ) -> Optional[str]:
        """
        获取内部代码 / Get internal symbol
        
        Args:
            external_symbol: 外部代码 / External symbol
            source: 数据源 / Data source
            market_type: 市场类型 / Market type
            
        Returns:
            Optional[str]: 内部代码 / Internal symbol
        """
        query = """
            SELECT internal_symbol FROM symbol_mappings 
            WHERE external_symbol = :external_symbol 
              AND source = :source 
              AND is_active = true
        """
        params = {"external_symbol": external_symbol, "source": source}
        
        if market_type:
            query += " AND market_type = :market_type"
            params["market_type"] = market_type.value
        
        result = await self._session.execute(query, params)
        row = result.fetchone()
        return row[0] if row else None
    
    async def fuzzy_search(
        self,
        query_str: str,
        market_type: Optional[MarketType] = None,
        limit: int = 10,
    ) -> List[Tuple[str, float]]:
        """
        模糊搜索 / Fuzzy search
        
        Args:
            query_str: 查询字符串 / Query string
            market_type: 市场类型 / Market type
            limit: 返回数量 / Result limit
            
        Returns:
            List[Tuple[str, float]]: 匹配结果 [(代码, 置信度)] / Match results
        """
        # 使用LIKE进行简单模糊匹配 / Simple fuzzy match using LIKE
        query = """
            SELECT internal_symbol, confidence,
                   CASE 
                       WHEN internal_symbol ILIKE :exact THEN 1.0
                       WHEN internal_symbol ILIKE :prefix THEN 0.9
                       WHEN symbol_name ILIKE :contains THEN 0.7
                       ELSE 0.5
                   END as match_score
            FROM symbol_mappings 
            WHERE is_active = true
              AND (internal_symbol ILIKE :contains 
                   OR external_symbol ILIKE :contains
                   OR symbol_name ILIKE :contains)
        """
        params = {
            "exact": query_str,
            "prefix": f"{query_str}%",
            "contains": f"%{query_str}%",
        }
        
        if market_type:
            query += " AND market_type = :market_type"
            params["market_type"] = market_type.value
        
        query += " ORDER BY match_score DESC, confidence DESC LIMIT :limit"
        params["limit"] = limit
        
        result = await self._session.execute(query, params)
        return [(row[0], row[2] * row[1]) for row in result.fetchall()]
    
    async def list_by_source(
        self,
        source: str,
        market_type: Optional[MarketType] = None,
        page: int = 1,
        page_size: int = 100,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        按数据源列出映射 / List mappings by source
        
        Args:
            source: 数据源 / Data source
            market_type: 市场类型 / Market type
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            
        Returns:
            Tuple[List[Dict], int]: (映射列表, 总数) / (Mapping list, total)
        """
        base_query = "FROM symbol_mappings WHERE source = :source AND is_active = true"
        params = {"source": source}
        
        if market_type:
            base_query += " AND market_type = :market_type"
            params["market_type"] = market_type.value
        
        # 获取总数 / Get total count
        count_result = await self._session.execute(
            f"SELECT COUNT(*) {base_query}", params
        )
        total = count_result.scalar() or 0
        
        # 获取分页数据 / Get paginated data
        offset = (page - 1) * page_size
        query = f"SELECT * {base_query} ORDER BY internal_symbol LIMIT :limit OFFSET :offset"
        params["limit"] = page_size
        params["offset"] = offset
        
        result = await self._session.execute(query, params)
        items = [dict(row._mapping) for row in result.fetchall()]
        
        return items, total



# ============================================================================
# 成本模型仓储 / Cost Model Repository
# ============================================================================

class CostModelRepository:
    """
    成本模型数据访问 / Cost Model Data Access
    
    管理交易成本模型配置的CRUD操作
    Manages CRUD operations for trading cost model configurations
    
    Requirements: 9.2
    """
    
    def __init__(self, session: AsyncSession):
        """
        初始化仓储 / Initialize repository
        
        Args:
            session: 数据库会话 / Database session
        """
        self._session = session
    
    async def create(
        self,
        name: str,
        market_type: MarketType,
        commission: Dict[str, Any],
        stamp_duty: Optional[Dict[str, Any]] = None,
        transfer_fee: Optional[Dict[str, Any]] = None,
        slippage_model: str = "linear",
        slippage_params: Optional[Dict[str, float]] = None,
        impact_model: str = "sqrt",
        impact_params: Optional[Dict[str, float]] = None,
        is_default: bool = False,
        created_by: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """
        创建成本模型 / Create cost model
        
        Args:
            name: 模型名称 / Model name
            market_type: 市场类型 / Market type
            commission: 佣金结构 / Commission structure
            stamp_duty: 印花税结构 / Stamp duty structure
            transfer_fee: 过户费结构 / Transfer fee structure
            slippage_model: 滑点模型 / Slippage model
            slippage_params: 滑点参数 / Slippage parameters
            impact_model: 冲击模型 / Impact model
            impact_params: 冲击参数 / Impact parameters
            is_default: 是否默认 / Whether default
            created_by: 创建人 / Created by
            
        Returns:
            Dict[str, Any]: 创建的记录 / Created record
        """
        query = """
            INSERT INTO cost_model_configs 
            (name, market_type, commission, stamp_duty, transfer_fee,
             slippage_model, slippage_params, impact_model, impact_params,
             is_default, created_by)
            VALUES (:name, :market_type, :commission, :stamp_duty, :transfer_fee,
                    :slippage_model, :slippage_params, :impact_model, :impact_params,
                    :is_default, :created_by)
            RETURNING *
        """
        result = await self._session.execute(
            query,
            {
                "name": name,
                "market_type": market_type.value,
                "commission": commission,
                "stamp_duty": stamp_duty,
                "transfer_fee": transfer_fee,
                "slippage_model": slippage_model,
                "slippage_params": slippage_params or {},
                "impact_model": impact_model,
                "impact_params": impact_params or {},
                "is_default": is_default,
                "created_by": created_by,
            }
        )
        row = result.fetchone()
        return dict(row._mapping) if row else {}
    
    async def get_by_id(self, model_id: UUID) -> Optional[Dict[str, Any]]:
        """
        根据ID获取成本模型 / Get cost model by ID
        
        Args:
            model_id: 模型ID / Model ID
            
        Returns:
            Optional[Dict[str, Any]]: 成本模型 / Cost model
        """
        query = """
            SELECT * FROM cost_model_configs 
            WHERE id = :id AND deleted_at IS NULL
        """
        result = await self._session.execute(query, {"id": model_id})
        row = result.fetchone()
        return dict(row._mapping) if row else None
    
    async def get_default(self, market_type: MarketType) -> Optional[Dict[str, Any]]:
        """
        获取默认成本模型 / Get default cost model
        
        Args:
            market_type: 市场类型 / Market type
            
        Returns:
            Optional[Dict[str, Any]]: 默认成本模型 / Default cost model
        """
        query = """
            SELECT * FROM cost_model_configs 
            WHERE market_type = :market_type 
              AND is_default = true 
              AND is_active = true
              AND deleted_at IS NULL
            ORDER BY version DESC
            LIMIT 1
        """
        result = await self._session.execute(
            query, {"market_type": market_type.value}
        )
        row = result.fetchone()
        return dict(row._mapping) if row else None
    
    async def list_by_market(
        self,
        market_type: MarketType,
        include_inactive: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        列出市场的成本模型 / List cost models for market
        
        Args:
            market_type: 市场类型 / Market type
            include_inactive: 包含非活跃 / Include inactive
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            
        Returns:
            Tuple[List[Dict], int]: (模型列表, 总数) / (Model list, total)
        """
        base_query = """
            FROM cost_model_configs 
            WHERE market_type = :market_type AND deleted_at IS NULL
        """
        params = {"market_type": market_type.value}
        
        if not include_inactive:
            base_query += " AND is_active = true"
        
        # 获取总数 / Get total count
        count_result = await self._session.execute(
            f"SELECT COUNT(*) {base_query}", params
        )
        total = count_result.scalar() or 0
        
        # 获取分页数据 / Get paginated data
        offset = (page - 1) * page_size
        query = f"""
            SELECT * {base_query} 
            ORDER BY is_default DESC, updated_at DESC 
            LIMIT :limit OFFSET :offset
        """
        params["limit"] = page_size
        params["offset"] = offset
        
        result = await self._session.execute(query, params)
        items = [dict(row._mapping) for row in result.fetchall()]
        
        return items, total
    
    async def update(
        self,
        model_id: UUID,
        **updates: Any,
    ) -> Optional[Dict[str, Any]]:
        """
        更新成本模型(自动增加版本号) / Update cost model (auto-increment version)
        
        Args:
            model_id: 模型ID / Model ID
            **updates: 更新字段 / Update fields
            
        Returns:
            Optional[Dict[str, Any]]: 更新后的记录 / Updated record
        """
        # 构建更新字段 / Build update fields
        allowed_fields = {
            "name", "commission", "stamp_duty", "transfer_fee",
            "slippage_model", "slippage_params", "impact_model", "impact_params",
            "is_default", "is_active"
        }
        
        set_clauses = ["version = version + 1", "updated_at = NOW()"]
        params = {"id": model_id}
        
        for key, value in updates.items():
            if key in allowed_fields:
                set_clauses.append(f"{key} = :{key}")
                params[key] = value
        
        query = f"""
            UPDATE cost_model_configs 
            SET {', '.join(set_clauses)}
            WHERE id = :id AND deleted_at IS NULL
            RETURNING *
        """
        result = await self._session.execute(query, params)
        row = result.fetchone()
        return dict(row._mapping) if row else None
    
    async def soft_delete(self, model_id: UUID) -> bool:
        """
        软删除成本模型 / Soft delete cost model
        
        Args:
            model_id: 模型ID / Model ID
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        query = """
            UPDATE cost_model_configs 
            SET deleted_at = NOW(), updated_at = NOW()
            WHERE id = :id AND deleted_at IS NULL
        """
        result = await self._session.execute(query, {"id": model_id})
        return result.rowcount > 0
    
    async def get_version_history(
        self,
        name: str,
        market_type: MarketType,
    ) -> List[Dict[str, Any]]:
        """
        获取版本历史 / Get version history
        
        Args:
            name: 模型名称 / Model name
            market_type: 市场类型 / Market type
            
        Returns:
            List[Dict[str, Any]]: 版本历史 / Version history
        """
        query = """
            SELECT * FROM cost_model_configs 
            WHERE name = :name AND market_type = :market_type
            ORDER BY version DESC
        """
        result = await self._session.execute(
            query, {"name": name, "market_type": market_type.value}
        )
        return [dict(row._mapping) for row in result.fetchall()]



# ============================================================================
# 市场日历仓储 / Market Calendar Repository
# ============================================================================

class MarketCalendarRepository:
    """
    市场日历数据访问 / Market Calendar Data Access
    
    管理市场交易日历数据
    Manages market trading calendar data
    
    Requirements: 6.1
    """
    
    def __init__(self, session: AsyncSession):
        """
        初始化仓储 / Initialize repository
        
        Args:
            session: 数据库会话 / Database session
        """
        self._session = session
    
    async def upsert(
        self,
        market_type: MarketType,
        calendar_date: date,
        is_trading_day: bool = True,
        is_early_close: bool = False,
        holiday_name: Optional[str] = None,
        sessions: Optional[List[Dict[str, Any]]] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        插入或更新日历记录 / Upsert calendar record
        
        Args:
            market_type: 市场类型 / Market type
            calendar_date: 日期 / Date
            is_trading_day: 是否交易日 / Whether trading day
            is_early_close: 是否提前收盘 / Whether early close
            holiday_name: 节假日名称 / Holiday name
            sessions: 交易时段 / Trading sessions
            notes: 备注 / Notes
            
        Returns:
            Dict[str, Any]: 记录 / Record
        """
        query = """
            INSERT INTO market_calendars 
            (market_type, date, is_trading_day, is_early_close, 
             holiday_name, sessions, notes)
            VALUES (:market_type, :date, :is_trading_day, :is_early_close,
                    :holiday_name, :sessions, :notes)
            ON CONFLICT (market_type, date) 
            DO UPDATE SET 
                is_trading_day = EXCLUDED.is_trading_day,
                is_early_close = EXCLUDED.is_early_close,
                holiday_name = EXCLUDED.holiday_name,
                sessions = EXCLUDED.sessions,
                notes = EXCLUDED.notes,
                updated_at = NOW()
            RETURNING *
        """
        result = await self._session.execute(
            query,
            {
                "market_type": market_type.value,
                "date": calendar_date,
                "is_trading_day": is_trading_day,
                "is_early_close": is_early_close,
                "holiday_name": holiday_name,
                "sessions": sessions or [],
                "notes": notes,
            }
        )
        row = result.fetchone()
        return dict(row._mapping) if row else {}
    
    async def is_trading_day(
        self,
        market_type: MarketType,
        check_date: date,
    ) -> bool:
        """
        检查是否为交易日 / Check if trading day
        
        Args:
            market_type: 市场类型 / Market type
            check_date: 检查日期 / Date to check
            
        Returns:
            bool: 是否交易日 / Whether trading day
        """
        query = """
            SELECT is_trading_day FROM market_calendars 
            WHERE market_type = :market_type AND date = :date
        """
        result = await self._session.execute(
            query, {"market_type": market_type.value, "date": check_date}
        )
        row = result.fetchone()
        
        # 如果没有记录，根据星期判断(周末非交易日) / If no record, check weekday
        if row is None:
            return check_date.weekday() < 5  # 周一到周五 / Monday to Friday
        
        return row[0]
    
    async def get_trading_days(
        self,
        market_type: MarketType,
        start_date: date,
        end_date: date,
    ) -> List[date]:
        """
        获取交易日列表 / Get trading days list
        
        Args:
            market_type: 市场类型 / Market type
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[date]: 交易日列表 / Trading days list
        """
        query = """
            SELECT date FROM market_calendars 
            WHERE market_type = :market_type 
              AND date BETWEEN :start_date AND :end_date
              AND is_trading_day = true
            ORDER BY date
        """
        result = await self._session.execute(
            query,
            {
                "market_type": market_type.value,
                "start_date": start_date,
                "end_date": end_date,
            }
        )
        return [row[0] for row in result.fetchall()]
    
    async def get_holidays(
        self,
        market_type: MarketType,
        year: int,
    ) -> List[Tuple[date, str]]:
        """
        获取节假日列表 / Get holidays list
        
        Args:
            market_type: 市场类型 / Market type
            year: 年份 / Year
            
        Returns:
            List[Tuple[date, str]]: 节假日列表 / Holidays list
        """
        query = """
            SELECT date, holiday_name FROM market_calendars 
            WHERE market_type = :market_type 
              AND EXTRACT(YEAR FROM date) = :year
              AND is_trading_day = false
              AND holiday_name IS NOT NULL
            ORDER BY date
        """
        result = await self._session.execute(
            query, {"market_type": market_type.value, "year": year}
        )
        return [(row[0], row[1]) for row in result.fetchall()]
    
    async def get_sessions(
        self,
        market_type: MarketType,
        check_date: date,
    ) -> List[Dict[str, Any]]:
        """
        获取交易时段 / Get trading sessions
        
        Args:
            market_type: 市场类型 / Market type
            check_date: 检查日期 / Date to check
            
        Returns:
            List[Dict[str, Any]]: 交易时段列表 / Trading sessions list
        """
        query = """
            SELECT sessions FROM market_calendars 
            WHERE market_type = :market_type AND date = :date
        """
        result = await self._session.execute(
            query, {"market_type": market_type.value, "date": check_date}
        )
        row = result.fetchone()
        return row[0] if row else []
    
    async def bulk_upsert(
        self,
        records: List[Dict[str, Any]],
    ) -> int:
        """
        批量插入或更新 / Bulk upsert
        
        Args:
            records: 记录列表 / Record list
            
        Returns:
            int: 影响行数 / Affected rows
        """
        if not records:
            return 0
        
        count = 0
        for record in records:
            await self.upsert(
                market_type=MarketType(record["market_type"]),
                calendar_date=record["date"],
                is_trading_day=record.get("is_trading_day", True),
                is_early_close=record.get("is_early_close", False),
                holiday_name=record.get("holiday_name"),
                sessions=record.get("sessions"),
                notes=record.get("notes"),
            )
            count += 1
        
        return count


# ============================================================================
# 数据质量仓储 / Data Quality Repository
# ============================================================================

class DataQualityRepository:
    """
    数据质量记录数据访问 / Data Quality Record Data Access
    
    管理数据质量检查记录
    Manages data quality check records
    
    Requirements: 8.1, 8.4
    """
    
    def __init__(self, session: AsyncSession):
        """
        初始化仓储 / Initialize repository
        
        Args:
            session: 数据库会话 / Database session
        """
        self._session = session
    
    async def create(
        self,
        symbol: str,
        market_type: MarketType,
        completeness_score: float,
        consistency_score: float,
        timeliness_score: float,
        accuracy_score: float,
        overall_score: float,
        total_records: int = 0,
        missing_records: int = 0,
        outlier_records: int = 0,
        issues: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        创建质量记录 / Create quality record
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            completeness_score: 完整性分数 / Completeness score
            consistency_score: 一致性分数 / Consistency score
            timeliness_score: 时效性分数 / Timeliness score
            accuracy_score: 准确性分数 / Accuracy score
            overall_score: 综合分数 / Overall score
            total_records: 总记录数 / Total records
            missing_records: 缺失记录数 / Missing records
            outlier_records: 异常记录数 / Outlier records
            issues: 问题列表 / Issue list
            
        Returns:
            Dict[str, Any]: 创建的记录 / Created record
        """
        query = """
            INSERT INTO data_quality_records 
            (symbol, market_type, completeness_score, consistency_score,
             timeliness_score, accuracy_score, overall_score,
             total_records, missing_records, outlier_records, issues)
            VALUES (:symbol, :market_type, :completeness_score, :consistency_score,
                    :timeliness_score, :accuracy_score, :overall_score,
                    :total_records, :missing_records, :outlier_records, :issues)
            RETURNING *
        """
        result = await self._session.execute(
            query,
            {
                "symbol": symbol,
                "market_type": market_type.value,
                "completeness_score": completeness_score,
                "consistency_score": consistency_score,
                "timeliness_score": timeliness_score,
                "accuracy_score": accuracy_score,
                "overall_score": overall_score,
                "total_records": total_records,
                "missing_records": missing_records,
                "outlier_records": outlier_records,
                "issues": issues or [],
            }
        )
        row = result.fetchone()
        return dict(row._mapping) if row else {}
    
    async def get_latest(
        self,
        symbol: str,
        market_type: MarketType,
    ) -> Optional[Dict[str, Any]]:
        """
        获取最新质量记录 / Get latest quality record
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            
        Returns:
            Optional[Dict[str, Any]]: 质量记录 / Quality record
        """
        query = """
            SELECT * FROM data_quality_records 
            WHERE symbol = :symbol AND market_type = :market_type
            ORDER BY check_time DESC
            LIMIT 1
        """
        result = await self._session.execute(
            query, {"symbol": symbol, "market_type": market_type.value}
        )
        row = result.fetchone()
        return dict(row._mapping) if row else None
    
    async def get_history(
        self,
        symbol: str,
        market_type: MarketType,
        start_date: datetime,
        end_date: datetime,
    ) -> List[Dict[str, Any]]:
        """
        获取质量历史 / Get quality history
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[Dict[str, Any]]: 质量记录列表 / Quality record list
        """
        query = """
            SELECT * FROM data_quality_records 
            WHERE symbol = :symbol 
              AND market_type = :market_type
              AND check_time BETWEEN :start_date AND :end_date
            ORDER BY check_time DESC
        """
        result = await self._session.execute(
            query,
            {
                "symbol": symbol,
                "market_type": market_type.value,
                "start_date": start_date,
                "end_date": end_date,
            }
        )
        return [dict(row._mapping) for row in result.fetchall()]



# ============================================================================
# 数据血缘仓储 / Data Lineage Repository
# ============================================================================

class DataLineageRepository:
    """
    数据血缘数据访问 / Data Lineage Data Access
    
    管理数据血缘追踪记录
    Manages data lineage tracking records
    
    Requirements: 10.1, 10.2
    """
    
    def __init__(self, session: AsyncSession):
        """
        初始化仓储 / Initialize repository
        
        Args:
            session: 数据库会话 / Database session
        """
        self._session = session
    
    async def create(
        self,
        symbol: str,
        market_type: MarketType,
        source: str,
        operation: str,
        source_version: Optional[str] = None,
        operation_params: Optional[Dict[str, Any]] = None,
        data_start: Optional[datetime] = None,
        data_end: Optional[datetime] = None,
        parent_id: Optional[UUID] = None,
        transformations: Optional[List[str]] = None,
        record_count: Optional[int] = None,
        checksum: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        创建血缘记录 / Create lineage record
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            source: 数据源 / Data source
            operation: 操作类型 / Operation type
            source_version: 数据源版本 / Source version
            operation_params: 操作参数 / Operation parameters
            data_start: 数据开始时间 / Data start time
            data_end: 数据结束时间 / Data end time
            parent_id: 父记录ID / Parent record ID
            transformations: 转换列表 / Transformation list
            record_count: 记录数量 / Record count
            checksum: 数据校验和 / Data checksum
            
        Returns:
            Dict[str, Any]: 创建的记录 / Created record
        """
        query = """
            INSERT INTO data_lineage 
            (symbol, market_type, source, operation, source_version,
             operation_params, data_start, data_end, parent_id,
             transformations, record_count, checksum)
            VALUES (:symbol, :market_type, :source, :operation, :source_version,
                    :operation_params, :data_start, :data_end, :parent_id,
                    :transformations, :record_count, :checksum)
            RETURNING *
        """
        result = await self._session.execute(
            query,
            {
                "symbol": symbol,
                "market_type": market_type.value,
                "source": source,
                "operation": operation,
                "source_version": source_version,
                "operation_params": operation_params or {},
                "data_start": data_start,
                "data_end": data_end,
                "parent_id": parent_id,
                "transformations": transformations or [],
                "record_count": record_count,
                "checksum": checksum,
            }
        )
        row = result.fetchone()
        return dict(row._mapping) if row else {}
    
    async def get_by_id(self, record_id: UUID) -> Optional[Dict[str, Any]]:
        """
        根据ID获取记录 / Get record by ID
        
        Args:
            record_id: 记录ID / Record ID
            
        Returns:
            Optional[Dict[str, Any]]: 血缘记录 / Lineage record
        """
        query = "SELECT * FROM data_lineage WHERE id = :id"
        result = await self._session.execute(query, {"id": record_id})
        row = result.fetchone()
        return dict(row._mapping) if row else None
    
    async def get_lineage(
        self,
        symbol: str,
        market_type: MarketType,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """
        获取数据血缘 / Get data lineage
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[Dict[str, Any]]: 血缘记录列表 / Lineage record list
        """
        query = """
            SELECT * FROM data_lineage 
            WHERE symbol = :symbol AND market_type = :market_type
        """
        params = {"symbol": symbol, "market_type": market_type.value}
        
        if start_date:
            query += " AND fetch_time >= :start_date"
            params["start_date"] = start_date
        
        if end_date:
            query += " AND fetch_time <= :end_date"
            params["end_date"] = end_date
        
        query += " ORDER BY fetch_time DESC"
        
        result = await self._session.execute(query, params)
        return [dict(row._mapping) for row in result.fetchall()]
    
    async def get_lineage_chain(
        self,
        record_id: UUID,
    ) -> List[Dict[str, Any]]:
        """
        获取血缘链(递归查询父记录) / Get lineage chain (recursive parent query)
        
        Args:
            record_id: 记录ID / Record ID
            
        Returns:
            List[Dict[str, Any]]: 血缘链 / Lineage chain
        """
        # 使用递归CTE查询血缘链 / Use recursive CTE for lineage chain
        query = """
            WITH RECURSIVE lineage_chain AS (
                SELECT *, 0 as depth
                FROM data_lineage 
                WHERE id = :id
                
                UNION ALL
                
                SELECT dl.*, lc.depth + 1
                FROM data_lineage dl
                INNER JOIN lineage_chain lc ON dl.id = lc.parent_id
                WHERE lc.depth < 10  -- 限制递归深度 / Limit recursion depth
            )
            SELECT * FROM lineage_chain ORDER BY depth
        """
        result = await self._session.execute(query, {"id": record_id})
        return [dict(row._mapping) for row in result.fetchall()]
    
    async def add_consumer(
        self,
        record_id: UUID,
        consumer: str,
    ) -> bool:
        """
        添加消费者 / Add consumer
        
        Args:
            record_id: 记录ID / Record ID
            consumer: 消费者标识 / Consumer identifier
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        query = """
            UPDATE data_lineage 
            SET consumed_by = consumed_by || :consumer::jsonb
            WHERE id = :id
              AND NOT consumed_by @> :consumer::jsonb
        """
        result = await self._session.execute(
            query, {"id": record_id, "consumer": f'["{consumer}"]'}
        )
        return result.rowcount > 0
    
    async def export_to_json(
        self,
        symbol: str,
        market_type: MarketType,
    ) -> str:
        """
        导出为JSON格式 / Export to JSON format
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            
        Returns:
            str: JSON字符串 / JSON string
        """
        import json
        
        records = await self.get_lineage(symbol, market_type)
        
        # 转换UUID和datetime为字符串 / Convert UUID and datetime to string
        for record in records:
            for key, value in record.items():
                if isinstance(value, UUID):
                    record[key] = str(value)
                elif isinstance(value, datetime):
                    record[key] = value.isoformat()
        
        return json.dumps(records, ensure_ascii=False, indent=2)
    
    async def export_to_csv(
        self,
        symbol: str,
        market_type: MarketType,
    ) -> str:
        """
        导出为CSV格式 / Export to CSV format
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            
        Returns:
            str: CSV字符串 / CSV string
        """
        import csv
        import io
        
        records = await self.get_lineage(symbol, market_type)
        
        if not records:
            return ""
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=records[0].keys())
        writer.writeheader()
        
        for record in records:
            # 转换复杂类型为字符串 / Convert complex types to string
            row = {}
            for key, value in record.items():
                if isinstance(value, (UUID, datetime)):
                    row[key] = str(value)
                elif isinstance(value, (dict, list)):
                    row[key] = str(value)
                else:
                    row[key] = value
            writer.writerow(row)
        
        return output.getvalue()
