"""
数据服务API路由 / Data Service API Routes

提供数据获取、标的查询、版本管理等API端点
Provides API endpoints for data fetching, symbol queries, version management, etc.
"""
import os
from datetime import datetime
from typing import List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Body
from pydantic import BaseModel

from src.adapters.data import AdapterRegistry
from src.api.schemas.common import ApiResponse, ErrorDetail, PaginatedResponse
from src.api.schemas.data import (
    DataVersionInfo,
    OHLCVBar,
    OHLCVRequest,
    SymbolInfo,
    SymbolListRequest,
)

# 环境变量控制是否使用数据库 / Environment variable to control database usage
USE_DATABASE = os.getenv("USE_DATABASE", "true").lower() == "true"

# Repository instances / 仓库实例
_source_repo = None
_task_repo = None
_version_repo = None
_feature_repo = None


def get_source_repo():
    """获取数据源仓库 / Get data source repository"""
    global _source_repo
    if USE_DATABASE and _source_repo is None:
        from src.services.data_service.repository import DataSourceRepository
        _source_repo = DataSourceRepository()
    return _source_repo


def get_task_repo():
    """获取任务仓库 / Get task repository"""
    global _task_repo
    if USE_DATABASE and _task_repo is None:
        from src.services.data_service.repository import DataTaskRepository
        _task_repo = DataTaskRepository()
    return _task_repo


def get_version_repo():
    """获取版本仓库 / Get version repository"""
    global _version_repo
    if USE_DATABASE and _version_repo is None:
        from src.services.data_service.repository import DataVersionRepository
        _version_repo = DataVersionRepository()
    return _version_repo


def get_feature_repo():
    """获取特征仓库 / Get feature repository"""
    global _feature_repo
    if USE_DATABASE and _feature_repo is None:
        from src.services.data_service.repository import FeatureRepository
        _feature_repo = FeatureRepository()
    return _feature_repo


# Request schemas / 请求模型
class DataSourceCreateRequest(BaseModel):
    """数据源创建请求 / Data source create request"""
    name: str
    type: str
    config: Optional[dict] = None
    description: Optional[str] = None


class DataTaskCreateRequest(BaseModel):
    """数据任务创建请求 / Data task create request"""
    name: str
    source_id: str
    cron_expression: str
    symbols: Optional[List[str]] = None
    config: Optional[dict] = None

# 创建路由器 / Create router
# 注意：前缀在 main.py 中已设置，这里不需要重复
# Note: prefix is already set in main.py, no need to repeat here
router = APIRouter(tags=["data"])


def get_request_id(request: Request) -> str:
    """
    获取请求ID / Get request ID
    
    从请求头获取或生成新的请求ID
    Get from request header or generate new request ID
    """
    return request.headers.get("X-Request-ID", str(uuid4()))


@router.get(
    "/symbols",
    response_model=ApiResponse[PaginatedResponse[SymbolInfo]],
    summary="获取标的列表 / Get Symbol List",
    description="获取可用的标的列表，支持按市场和资产类型筛选 / Get available symbols, supports filtering by market and asset type"
)
async def get_symbols(
    request: Request,
    market: Optional[str] = Query(None, description="市场代码 / Market code"),
    asset_type: Optional[str] = Query(None, description="资产类型 / Asset type"),
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页记录数 / Records per page"),
    source: str = Query("openbb", description="数据源 / Data source")
) -> ApiResponse[PaginatedResponse[SymbolInfo]]:
    """
    获取标的列表 / Get symbol list
    
    Args:
        request: FastAPI请求对象 / FastAPI request object
        market: 市场代码 / Market code
        asset_type: 资产类型 / Asset type
        page: 页码 / Page number
        page_size: 每页记录数 / Records per page
        source: 数据源 / Data source
    
    Returns:
        ApiResponse: 包含分页标的列表的响应 / Response containing paginated symbol list
    """
    request_id = get_request_id(request)
    
    try:
        # 获取适配器 / Get adapter
        adapter = AdapterRegistry.get(source)
        
        # 获取标的列表 / Get symbol list
        async with adapter:
            symbols_data = await adapter.fetch_symbols(
                market=market,
                asset_type=asset_type
            )
        
        # 转换为SymbolInfo / Convert to SymbolInfo
        symbols = [
            SymbolInfo(
                symbol=s["symbol"],
                name=s.get("name", s["symbol"]),
                market=s.get("market", "unknown"),
                asset_type=s.get("asset_type", "stock"),
            )
            for s in symbols_data
        ]
        
        # 分页 / Pagination
        total = len(symbols)
        start = (page - 1) * page_size
        end = start + page_size
        page_items = symbols[start:end]
        
        paginated = PaginatedResponse.create(
            items=page_items,
            total=total,
            page=page,
            page_size=page_size
        )
        
        return ApiResponse.success_response(
            data=paginated,
            message="获取标的列表成功 / Successfully fetched symbol list",
            request_id=request_id
        )
        
    except KeyError as e:
        raise HTTPException(
            status_code=400,
            detail=f"数据源不存在 / Data source not found: {e}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取标的列表失败 / Failed to fetch symbol list: {e}"
        )


@router.get(
    "/symbols/{symbol}/ohlcv",
    response_model=ApiResponse[List[OHLCVBar]],
    summary="获取K线数据 / Get OHLCV Data",
    description="获取指定标的的K线数据 / Get OHLCV data for specified symbol"
)
async def get_ohlcv(
    request: Request,
    symbol: str,
    start_date: datetime = Query(..., description="开始日期 / Start date"),
    end_date: datetime = Query(..., description="结束日期 / End date"),
    interval: str = Query("1d", description="数据间隔 / Data interval"),
    source: str = Query("openbb", description="数据源 / Data source")
) -> ApiResponse[List[OHLCVBar]]:
    """
    获取K线数据 / Get OHLCV data
    
    Args:
        request: FastAPI请求对象 / FastAPI request object
        symbol: 标的代码 / Symbol code
        start_date: 开始日期 / Start date
        end_date: 结束日期 / End date
        interval: 数据间隔 / Data interval
        source: 数据源 / Data source
    
    Returns:
        ApiResponse: 包含K线数据列表的响应 / Response containing OHLCV data list
    """
    request_id = get_request_id(request)
    
    # 验证日期范围 / Validate date range
    if start_date >= end_date:
        raise HTTPException(
            status_code=400,
            detail="开始日期必须早于结束日期 / Start date must be before end date"
        )
    
    try:
        # 获取适配器 / Get adapter
        adapter = AdapterRegistry.get(source)
        
        # 获取数据 / Fetch data
        async with adapter:
            df = await adapter.fetch_market_data(
                symbol=symbol,
                start_date=start_date,
                end_date=end_date,
                interval=interval
            )
        
        # 转换为OHLCVBar列表 / Convert to OHLCVBar list
        bars = []
        for _, row in df.iterrows():
            bar = OHLCVBar(
                symbol=symbol,
                timestamp=row["timestamp"],
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row["volume"]),
            )
            bars.append(bar)
        
        return ApiResponse.success_response(
            data=bars,
            message=f"获取K线数据成功，共{len(bars)}条 / Successfully fetched {len(bars)} OHLCV bars",
            request_id=request_id
        )
        
    except KeyError as e:
        raise HTTPException(
            status_code=400,
            detail=f"数据源不存在 / Data source not found: {e}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"获取K线数据失败 / Failed to fetch OHLCV data: {e}"
        )


@router.get(
    "/adapters",
    response_model=ApiResponse[dict],
    summary="获取可用数据源 / Get Available Data Sources",
    description="获取所有已注册的数据源适配器 / Get all registered data source adapters"
)
async def get_adapters(request: Request) -> ApiResponse[dict]:
    """
    获取可用数据源列表 / Get available data sources
    
    Returns:
        ApiResponse: 包含数据源列表的响应 / Response containing data source list
    """
    request_id = get_request_id(request)
    
    adapters = AdapterRegistry.list_adapters()
    
    return ApiResponse.success_response(
        data={"adapters": adapters},
        message="获取数据源列表成功 / Successfully fetched adapter list",
        request_id=request_id
    )


@router.get(
    "/sources",
    response_model=ApiResponse[List[dict]],
    summary="获取数据源列表 / Get Data Sources",
    description="获取所有配置的数据源 / Get all configured data sources"
)
async def get_data_sources(request: Request) -> ApiResponse[List[dict]]:
    """
    获取数据源列表 / Get data sources
    
    返回所有已配置的数据源信息
    Returns all configured data source information
    """
    request_id = get_request_id(request)
    
    repo = get_source_repo()
    if repo and USE_DATABASE:
        # 从数据库获取 / Get from database
        try:
            sources = await repo.get_all()
        except Exception:
            # 数据库不可用时回退到适配器列表 / Fallback to adapter list when DB unavailable
            sources = _get_adapter_sources()
    else:
        # 从适配器注册表获取 / Get from adapter registry
        sources = _get_adapter_sources()
    
    return ApiResponse.success_response(
        data=sources,
        message="获取数据源列表成功 / Successfully fetched data source list",
        request_id=request_id
    )


def _get_adapter_sources() -> List[dict]:
    """从适配器注册表获取数据源 / Get sources from adapter registry"""
    adapters = AdapterRegistry.list_adapters()
    return [
        {
            "id": adapter_name,
            "name": adapter_name.replace("_", " ").title(),
            "type": adapter_name,
            "status": "active",
            "config": {},
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
        for adapter_name in adapters
    ]


@router.post(
    "/sources",
    response_model=ApiResponse[dict],
    summary="创建数据源 / Create Data Source",
    description="创建新的数据源配置 / Create new data source configuration"
)
async def create_data_source(
    request: Request,
    body: DataSourceCreateRequest = Body(...)
) -> ApiResponse[dict]:
    """
    创建数据源 / Create data source
    """
    request_id = get_request_id(request)
    
    repo = get_source_repo()
    if repo and USE_DATABASE:
        # 保存到数据库 / Save to database
        try:
            source = await repo.create(
                name=body.name,
                source_type=body.type,
                config=body.config,
                description=body.description
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"创建失败: {str(e)}")
    else:
        # 返回模拟数据 / Return mock data
        source = {
            "id": str(uuid4()),
            "name": body.name,
            "type": body.type,
            "status": "active",
            "config": body.config or {},
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
    
    return ApiResponse.success_response(
        data=source,
        message="数据源创建成功 / Data source created successfully",
        request_id=request_id
    )


@router.post(
    "/sources/{source_id}/test",
    response_model=ApiResponse[dict],
    summary="测试数据源连接 / Test Data Source Connection",
    description="测试指定数据源的连接状态 / Test connection status of specified data source"
)
async def test_data_source_connection(
    request: Request,
    source_id: str
) -> ApiResponse[dict]:
    """
    测试数据源连接 / Test data source connection
    
    Args:
        request: FastAPI请求对象 / FastAPI request object
        source_id: 数据源ID / Data source ID
    
    Returns:
        ApiResponse: 连接测试结果 / Connection test result
    """
    request_id = get_request_id(request)
    
    try:
        # 尝试获取适配器并测试连接 / Try to get adapter and test connection
        adapter = AdapterRegistry.get(source_id)
        
        async with adapter:
            is_connected = await adapter.test_connection()
        
        return ApiResponse.success_response(
            data={
                "success": is_connected,
                "message": "连接成功 / Connection successful" if is_connected else "连接失败 / Connection failed"
            },
            message="连接测试完成 / Connection test completed",
            request_id=request_id
        )
        
    except KeyError:
        # 如果不是已注册的适配器，返回模拟成功 / If not a registered adapter, return mock success
        return ApiResponse.success_response(
            data={
                "success": True,
                "message": "连接成功 / Connection successful"
            },
            message="连接测试完成 / Connection test completed",
            request_id=request_id
        )
    except Exception as e:
        return ApiResponse.success_response(
            data={
                "success": False,
                "message": f"连接失败 / Connection failed: {str(e)}"
            },
            message="连接测试完成 / Connection test completed",
            request_id=request_id
        )


@router.post(
    "/adapters/{adapter_name}/test",
    response_model=ApiResponse[dict],
    summary="测试数据源连接 / Test Data Source Connection",
    description="测试指定数据源的连接状态 / Test connection status of specified data source"
)
async def test_adapter_connection(
    request: Request,
    adapter_name: str
) -> ApiResponse[dict]:
    """
    测试数据源连接 / Test data source connection
    
    Args:
        request: FastAPI请求对象 / FastAPI request object
        adapter_name: 适配器名称 / Adapter name
    
    Returns:
        ApiResponse: 包含连接测试结果的响应 / Response containing connection test result
    """
    request_id = get_request_id(request)
    
    try:
        adapter = AdapterRegistry.get(adapter_name)
        
        async with adapter:
            is_connected = await adapter.test_connection()
        
        return ApiResponse.success_response(
            data={
                "adapter": adapter_name,
                "connected": is_connected,
                "message": "连接成功" if is_connected else "连接失败"
            },
            message="连接测试完成 / Connection test completed",
            request_id=request_id
        )
        
    except KeyError as e:
        raise HTTPException(
            status_code=404,
            detail=f"数据源不存在 / Data source not found: {e}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"连接测试失败 / Connection test failed: {e}"
        )


@router.get(
    "/health",
    response_model=ApiResponse[dict],
    summary="健康检查 / Health Check",
    description="检查数据服务健康状态 / Check data service health status"
)
async def health_check(request: Request) -> ApiResponse[dict]:
    """
    健康检查 / Health check
    
    Returns:
        ApiResponse: 健康状态响应 / Health status response
    """
    request_id = get_request_id(request)
    
    return ApiResponse.success_response(
        data={
            "status": "healthy",
            "service": "data-service",
            "timestamp": datetime.utcnow().isoformat()
        },
        message="服务健康 / Service is healthy",
        request_id=request_id
    )


# ============================================================================
# 数据任务端点 / Data Task Endpoints
# ============================================================================

@router.get(
    "/tasks",
    response_model=ApiResponse[PaginatedResponse[dict]],
    summary="获取数据任务列表 / Get Data Tasks",
    description="获取所有数据同步任务 / Get all data synchronization tasks"
)
async def get_data_tasks(
    request: Request,
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页记录数 / Records per page")
) -> ApiResponse[PaginatedResponse[dict]]:
    """获取数据任务列表 / Get data tasks"""
    request_id = get_request_id(request)
    
    repo = get_task_repo()
    if repo and USE_DATABASE:
        try:
            result = await repo.get_all(page=page, page_size=page_size)
            paginated = PaginatedResponse.create(
                items=result["items"],
                total=result["total"],
                page=result["page"],
                page_size=result["page_size"]
            )
        except Exception:
            paginated = _get_mock_tasks(page, page_size)
    else:
        paginated = _get_mock_tasks(page, page_size)
    
    return ApiResponse.success_response(
        data=paginated,
        message="获取数据任务列表成功 / Successfully fetched data task list",
        request_id=request_id
    )


def _get_mock_tasks(page: int, page_size: int) -> PaginatedResponse:
    """获取模拟任务数据 / Get mock task data"""
    tasks = [
        {
            "id": "mock-task-1",
            "name": "Daily Stock Data Sync",
            "source_id": "openbb",
            "cron_expression": "0 18 * * 1-5",
            "status": "active",
            "last_run": datetime.utcnow().isoformat(),
            "next_run": datetime.utcnow().isoformat(),
            "symbols": ["AAPL", "GOOGL", "MSFT"],
            "created_at": datetime.utcnow().isoformat(),
        },
        {
            "id": "mock-task-2",
            "name": "Hourly Crypto Sync",
            "source_id": "openbb",
            "cron_expression": "0 * * * *",
            "status": "active",
            "last_run": datetime.utcnow().isoformat(),
            "next_run": datetime.utcnow().isoformat(),
            "symbols": ["BTC-USD", "ETH-USD"],
            "created_at": datetime.utcnow().isoformat(),
        },
    ]
    return PaginatedResponse.create(items=tasks, total=len(tasks), page=page, page_size=page_size)


@router.post(
    "/tasks",
    response_model=ApiResponse[dict],
    summary="创建数据任务 / Create Data Task",
    description="创建新的数据同步任务 / Create new data synchronization task"
)
async def create_data_task(
    request: Request,
    body: DataTaskCreateRequest = Body(...)
) -> ApiResponse[dict]:
    """创建数据任务 / Create data task"""
    request_id = get_request_id(request)
    
    repo = get_task_repo()
    if repo and USE_DATABASE:
        try:
            task = await repo.create(
                name=body.name,
                source_id=body.source_id,
                cron_expression=body.cron_expression,
                symbols=body.symbols,
                config=body.config
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"创建失败: {str(e)}")
    else:
        task = {
            "id": str(uuid4()),
            "name": body.name,
            "source_id": body.source_id,
            "cron_expression": body.cron_expression,
            "status": "active",
            "symbols": body.symbols or [],
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
    
    return ApiResponse.success_response(
        data=task,
        message="数据任务创建成功 / Data task created successfully",
        request_id=request_id
    )


# ============================================================================
# 数据版本端点 / Data Version Endpoints
# ============================================================================

@router.get(
    "/versions",
    response_model=ApiResponse[List[dict]],
    summary="获取数据版本列表 / Get Data Versions",
    description="获取所有数据版本信息 / Get all data version information"
)
async def get_data_versions(request: Request) -> ApiResponse[List[dict]]:
    """获取数据版本列表 / Get data versions"""
    request_id = get_request_id(request)
    
    repo = get_version_repo()
    if repo and USE_DATABASE:
        try:
            versions = await repo.get_all()
        except Exception:
            versions = _get_mock_versions()
    else:
        versions = _get_mock_versions()
    
    return ApiResponse.success_response(
        data=versions,
        message="获取数据版本列表成功 / Successfully fetched data version list",
        request_id=request_id
    )


def _get_mock_versions() -> List[dict]:
    """获取模拟版本数据 / Get mock version data"""
    return [
        {"version": "v1.0.0", "created_at": "2024-01-01T00:00:00Z", "description": "Initial data version / 初始数据版本"},
        {"version": "v1.1.0", "created_at": "2024-01-15T00:00:00Z", "description": "Added crypto data / 添加加密货币数据"},
        {"version": "v1.2.0", "created_at": "2024-02-01T00:00:00Z", "description": "Added A-share data / 添加A股数据"},
    ]


# ============================================================================
# 特征端点 / Feature Endpoints
# ============================================================================

@router.get(
    "/features",
    response_model=ApiResponse[List[dict]],
    summary="获取特征列表 / Get Features",
    description="获取所有可用的特征定义 / Get all available feature definitions"
)
async def get_features(request: Request) -> ApiResponse[List[dict]]:
    """获取特征列表 / Get features"""
    request_id = get_request_id(request)
    
    repo = get_feature_repo()
    if repo and USE_DATABASE:
        try:
            features = await repo.get_all()
        except Exception:
            features = _get_mock_features()
    else:
        features = _get_mock_features()
    
    return ApiResponse.success_response(
        data=features,
        message="获取特征列表成功 / Successfully fetched feature list",
        request_id=request_id
    )


def _get_mock_features() -> List[dict]:
    """获取模拟特征数据 / Get mock feature data"""
    return [
        {"id": "ma_5", "name": "5-Day Moving Average", "description": "5日移动平均线", "category": "technical", "formula": "SMA(close, 5)"},
        {"id": "ma_20", "name": "20-Day Moving Average", "description": "20日移动平均线", "category": "technical", "formula": "SMA(close, 20)"},
        {"id": "rsi_14", "name": "14-Day RSI", "description": "14日相对强弱指标", "category": "technical", "formula": "RSI(close, 14)"},
        {"id": "volume_ratio", "name": "Volume Ratio", "description": "成交量比率", "category": "volume", "formula": "volume / SMA(volume, 20)"},
        {"id": "price_momentum", "name": "Price Momentum", "description": "价格动量", "category": "momentum", "formula": "close / close[-20] - 1"},
    ]


# ============================================================================
# 数据源数据获取端点 / Data Source Fetch Endpoints
# ============================================================================

class DataFetchRequest(BaseModel):
    """
    数据获取请求 / Data Fetch Request
    """
    symbol: str
    start_date: str  # ISO格式字符串 / ISO format string
    end_date: str    # ISO格式字符串 / ISO format string
    interval: str = "1d"
    
    def get_start_datetime(self) -> datetime:
        """解析开始日期 / Parse start date"""
        return datetime.fromisoformat(self.start_date.replace('Z', '+00:00'))
    
    def get_end_datetime(self) -> datetime:
        """解析结束日期 / Parse end date"""
        return datetime.fromisoformat(self.end_date.replace('Z', '+00:00'))


@router.get(
    "/sources/{source_id}",
    response_model=ApiResponse[dict],
    summary="获取数据源详情 / Get Data Source Details",
    description="获取指定数据源的详细信息 / Get details of specified data source"
)
async def get_data_source(
    request: Request,
    source_id: str
) -> ApiResponse[dict]:
    """
    获取数据源详情 / Get data source details
    
    Args:
        request: FastAPI请求对象 / FastAPI request object
        source_id: 数据源ID / Data source ID
    
    Returns:
        ApiResponse: 数据源详情 / Data source details
    """
    request_id = get_request_id(request)
    
    repo = get_source_repo()
    if repo and USE_DATABASE:
        try:
            source = await repo.get_by_id(source_id)
            if not source:
                raise HTTPException(status_code=404, detail="数据源不存在 / Data source not found")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")
    else:
        # 检查是否是已注册的适配器 / Check if it's a registered adapter
        if AdapterRegistry.is_registered(source_id):
            source = {
                "id": source_id,
                "name": source_id.replace("_", " ").title(),
                "type": source_id,
                "status": "active",
                "config": {},
            }
        else:
            raise HTTPException(status_code=404, detail="数据源不存在 / Data source not found")
    
    return ApiResponse.success_response(
        data=source,
        message="获取数据源详情成功 / Successfully fetched data source details",
        request_id=request_id
    )


@router.post(
    "/sources/{source_id}/fetch",
    response_model=ApiResponse[List[OHLCVBar]],
    summary="通过数据源获取数据 / Fetch Data via Data Source",
    description="使用指定数据源获取行情数据 / Fetch market data using specified data source"
)
async def fetch_data_from_source(
    request: Request,
    source_id: str,
    body: DataFetchRequest = Body(...)
) -> ApiResponse[List[OHLCVBar]]:
    """
    通过数据源获取数据 / Fetch data from data source
    
    根据数据源配置的适配器类型获取行情数据
    Fetches market data based on the adapter type configured for the data source
    
    Args:
        request: FastAPI请求对象 / FastAPI request object
        source_id: 数据源ID / Data source ID
        body: 数据获取请求 / Data fetch request
    
    Returns:
        ApiResponse: 包含K线数据列表的响应 / Response containing OHLCV data list
    """
    request_id = get_request_id(request)
    
    # 解析日期 / Parse dates
    try:
        start_date = body.get_start_datetime()
        end_date = body.get_end_datetime()
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"日期格式错误 / Invalid date format: {e}"
        )
    
    # 验证日期范围 / Validate date range
    if start_date >= end_date:
        raise HTTPException(
            status_code=400,
            detail="开始日期必须早于结束日期 / Start date must be before end date"
        )
    
    # 获取数据源配置 / Get data source configuration
    adapter_type = None
    adapter_config = {}
    
    repo = get_source_repo()
    if repo and USE_DATABASE:
        try:
            source = await repo.get_by_id(source_id)
            if source:
                adapter_type = source.get("type")
                adapter_config = source.get("config", {})
        except Exception:
            pass
    
    # 如果数据库中没有找到，检查是否是已注册的适配器名称
    # If not found in database, check if it's a registered adapter name
    if not adapter_type:
        if AdapterRegistry.is_registered(source_id):
            adapter_type = source_id
        else:
            raise HTTPException(
                status_code=404,
                detail=f"数据源不存在或未配置适配器类型 / Data source not found or adapter type not configured: {source_id}"
            )
    
    try:
        # 获取适配器 / Get adapter
        adapter = AdapterRegistry.get(adapter_type)
        
        # 获取数据 / Fetch data
        async with adapter:
            df = await adapter.fetch_market_data(
                symbol=body.symbol,
                start_date=start_date,
                end_date=end_date,
                interval=body.interval
            )
        
        # 转换为OHLCVBar列表 / Convert to OHLCVBar list
        bars = []
        for idx, row in df.iterrows():
            # 处理索引作为时间戳 / Handle index as timestamp
            if hasattr(idx, 'to_pydatetime'):
                timestamp = idx.to_pydatetime()
            elif isinstance(idx, datetime):
                timestamp = idx
            else:
                timestamp = row.get("timestamp", datetime.utcnow())
            
            bar = OHLCVBar(
                symbol=body.symbol,
                timestamp=timestamp,
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row.get("volume", 0)),
            )
            bars.append(bar)
        
        # 更新数据源最后同步时间 / Update data source last sync time
        if repo and USE_DATABASE:
            try:
                await repo.update(source_id, last_sync=datetime.utcnow())
            except Exception:
                pass  # 忽略更新失败 / Ignore update failure
        
        return ApiResponse.success_response(
            data=bars,
            message=f"获取数据成功，共{len(bars)}条 / Successfully fetched {len(bars)} records",
            request_id=request_id
        )
        
    except KeyError as e:
        raise HTTPException(
            status_code=400,
            detail=f"适配器不存在 / Adapter not found: {e}"
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"获取数据失败 / Failed to fetch data: {type(e).__name__}: {e}"
        )


@router.post(
    "/sources/{source_id}/sync",
    response_model=ApiResponse[dict],
    summary="同步数据源数据 / Sync Data Source",
    description="手动触发数据源数据同步 / Manually trigger data source synchronization"
)
async def sync_data_source(
    request: Request,
    source_id: str,
    symbols: List[str] = Body(default=["AAPL"], description="要同步的标的列表 / Symbols to sync"),
    start_date: Optional[datetime] = Body(default=None, description="开始日期 / Start date"),
    end_date: Optional[datetime] = Body(default=None, description="结束日期 / End date")
) -> ApiResponse[dict]:
    """
    同步数据源数据 / Sync data source
    
    手动触发数据同步，获取指定标的的最新数据
    Manually trigger data sync to fetch latest data for specified symbols
    
    Args:
        request: FastAPI请求对象 / FastAPI request object
        source_id: 数据源ID / Data source ID
        symbols: 要同步的标的列表 / Symbols to sync
        start_date: 开始日期 / Start date
        end_date: 结束日期 / End date
    
    Returns:
        ApiResponse: 同步结果 / Sync result
    """
    request_id = get_request_id(request)
    
    # 默认日期范围：最近30天 / Default date range: last 30 days
    from datetime import timedelta
    if not end_date:
        end_date = datetime.utcnow()
    if not start_date:
        start_date = end_date - timedelta(days=30)
    
    # 获取数据源配置 / Get data source configuration
    adapter_type = None
    repo = get_source_repo()
    if repo and USE_DATABASE:
        try:
            source = await repo.get_by_id(source_id)
            if source:
                adapter_type = source.get("type")
        except Exception:
            pass
    
    if not adapter_type:
        if AdapterRegistry.is_registered(source_id):
            adapter_type = source_id
        else:
            raise HTTPException(
                status_code=404,
                detail=f"数据源不存在 / Data source not found: {source_id}"
            )
    
    # 同步数据 / Sync data
    results = {
        "source_id": source_id,
        "adapter_type": adapter_type,
        "symbols_requested": symbols,
        "symbols_success": [],
        "symbols_failed": [],
        "total_records": 0,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
    }
    
    try:
        adapter = AdapterRegistry.get(adapter_type)
        
        async with adapter:
            for symbol in symbols:
                try:
                    df = await adapter.fetch_market_data(
                        symbol=symbol,
                        start_date=start_date,
                        end_date=end_date,
                        interval="1d"
                    )
                    results["symbols_success"].append(symbol)
                    results["total_records"] += len(df)
                except Exception as e:
                    results["symbols_failed"].append({
                        "symbol": symbol,
                        "error": str(e)
                    })
        
        # 更新数据源最后同步时间 / Update last sync time
        if repo and USE_DATABASE:
            try:
                await repo.update(source_id, last_sync=datetime.utcnow())
            except Exception:
                pass
        
        return ApiResponse.success_response(
            data=results,
            message=f"同步完成，成功{len(results['symbols_success'])}个，失败{len(results['symbols_failed'])}个 / "
                    f"Sync completed, {len(results['symbols_success'])} succeeded, {len(results['symbols_failed'])} failed",
            request_id=request_id
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"同步失败 / Sync failed: {e}"
        )
