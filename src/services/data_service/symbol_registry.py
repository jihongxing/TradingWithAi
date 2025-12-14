"""
标的注册服务 / Symbol Registry Service
"""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Set
from src.services.data_service.exceptions import DataPipelineError

logger = logging.getLogger(__name__)


class SymbolInfo:
    def __init__(self, symbol: str, name: str = "", market: str = "", asset_type: str = "stock",
                 exchange: str = "", currency: str = "", status: str = "active",
                 first_seen: Optional[datetime] = None, last_seen: Optional[datetime] = None,
                 metadata: Optional[Dict[str, Any]] = None):
        self.symbol = symbol
        self.name = name
        self.market = market
        self.asset_type = asset_type
        self.exchange = exchange
        self.currency = currency
        self.status = status
        self.first_seen = first_seen or datetime.utcnow()
        self.last_seen = last_seen or datetime.utcnow()
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {"symbol": self.symbol, "name": self.name, "market": self.market, "asset_type": self.asset_type,
                "exchange": self.exchange, "currency": self.currency, "status": self.status}


class SymbolChange:
    def __init__(self, symbol: str, change_type: str, detected_at: datetime, details: Optional[Dict[str, Any]] = None):
        self.symbol = symbol
        self.change_type = change_type
        self.detected_at = detected_at
        self.details = details or {}


class SymbolRegistryService:
    def __init__(self):
        self._symbols: Dict[str, SymbolInfo] = {}
        self._changes: List[SymbolChange] = []
        self._last_sync: Optional[datetime] = None

    async def sync_symbols(self, source_type: str = "openbb", market: Optional[str] = None) -> List[SymbolChange]:
        try:
            from src.adapters.data import adapter_registry
            adapter = adapter_registry.get_adapter(source_type)
            symbols_data = await adapter.fetch_symbols(market=market)
            changes = await self.detect_changes(symbols_data)
            now = datetime.utcnow()
            current_symbols: Set[str] = set()
            for data in symbols_data:
                symbol = data.get("symbol", "")
                if not symbol:
                    continue
                current_symbols.add(symbol)
                if symbol in self._symbols:
                    self._symbols[symbol].last_seen = now
                else:
                    self._symbols[symbol] = SymbolInfo(symbol=symbol, name=data.get("name", ""),
                                                        market=data.get("market", ""), asset_type=data.get("asset_type", "stock"),
                                                        exchange=data.get("exchange", ""), currency=data.get("currency", ""),
                                                        first_seen=now, last_seen=now)
            self._last_sync = now
            return changes
        except Exception as e:
            raise DataPipelineError(f"Failed to sync symbols: {str(e)}", step="sync_symbols")

    async def detect_changes(self, new_symbols: List[Dict[str, Any]]) -> List[SymbolChange]:
        changes = []
        now = datetime.utcnow()
        new_symbol_set = {s.get("symbol", "") for s in new_symbols}
        old_symbol_set = set(self._symbols.keys())
        for symbol in new_symbol_set - old_symbol_set:
            if symbol:
                change = SymbolChange(symbol=symbol, change_type="ipo", detected_at=now)
                changes.append(change)
                self._changes.append(change)
        for symbol in old_symbol_set - new_symbol_set:
            if self._symbols[symbol].status == "active":
                change = SymbolChange(symbol=symbol, change_type="delisted", detected_at=now)
                changes.append(change)
                self._changes.append(change)
        return changes

    async def query_symbols(self, market: Optional[str] = None, asset_type: Optional[str] = None,
                            status: str = "active", search: Optional[str] = None) -> List[SymbolInfo]:
        results = []
        for symbol_info in self._symbols.values():
            if market and symbol_info.market != market:
                continue
            if asset_type and symbol_info.asset_type != asset_type:
                continue
            if status and symbol_info.status != status:
                continue
            if search:
                search_lower = search.lower()
                if search_lower not in symbol_info.symbol.lower() and search_lower not in symbol_info.name.lower():
                    continue
            results.append(symbol_info)
        results.sort(key=lambda x: x.symbol)
        return results

    async def get_symbol(self, symbol: str) -> Optional[SymbolInfo]:
        return self._symbols.get(symbol)

    async def get_symbols_by_group(self, group_by: str = "market") -> Dict[str, List[SymbolInfo]]:
        groups: Dict[str, List[SymbolInfo]] = {}
        for symbol_info in self._symbols.values():
            if symbol_info.status != "active":
                continue
            key = getattr(symbol_info, group_by, "unknown")
            if key not in groups:
                groups[key] = []
            groups[key].append(symbol_info)
        return groups

    async def get_recent_changes(self, days: int = 7, change_type: Optional[str] = None) -> List[SymbolChange]:
        cutoff = datetime.utcnow() - timedelta(days=days)
        results = [c for c in self._changes if c.detected_at >= cutoff and (not change_type or c.change_type == change_type)]
        results.sort(key=lambda x: x.detected_at, reverse=True)
        return results

    async def add_symbol(self, symbol_info: SymbolInfo) -> None:
        self._symbols[symbol_info.symbol] = symbol_info

    async def update_symbol_metadata(self, symbol: str, metadata: Dict[str, Any]) -> bool:
        if symbol not in self._symbols:
            return False
        self._symbols[symbol].metadata.update(metadata)
        return True

    @property
    def symbol_count(self) -> int:
        return len(self._symbols)

    @property
    def active_symbol_count(self) -> int:
        return sum(1 for s in self._symbols.values() if s.status == "active")
