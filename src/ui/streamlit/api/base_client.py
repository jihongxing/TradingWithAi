# -*- coding: utf-8 -*-
"""
基础API客户端
Base API client

提供HTTP请求的基础封装，包含认证、超时和错误处理
Provides base HTTP request wrapper with authentication, timeout and error handling
"""
from typing import Any, Dict, Optional

import httpx
from pydantic import BaseModel


class APIError(Exception):
    """
    API错误
    API error
    """
    def __init__(
        self,
        status_code: int,
        message: str,
        detail: Optional[str] = None,
        errors: Optional[list] = None
    ):
        self.status_code = status_code
        self.message = message
        self.detail = detail
        self.errors = errors or []
        super().__init__(message)


class APITimeoutError(APIError):
    """
    API超时错误
    API timeout error
    """
    def __init__(self, timeout: float):
        super().__init__(
            status_code=408,
            message=f"请求超时 ({timeout}秒) / Request timeout ({timeout}s)",
            detail=f"timeout={timeout}"
        )
        self.timeout = timeout


class APIResponse(BaseModel):
    """
    API响应
    API response
    """
    success: bool
    code: int
    message: str
    data: Optional[Any] = None
    errors: Optional[list] = None
    timestamp: Optional[str] = None
    request_id: Optional[str] = None


class BaseAPIClient:
    """
    基础API客户端
    Base API client
    
    所有API客户端的基类，提供通用的请求方法
    Base class for all API clients, provides common request methods
    """
    
    DEFAULT_TIMEOUT = 10.0
    
    def __init__(self, base_url: str, token: Optional[str] = None):
        """
        初始化API客户端
        Initialize API client
        
        Args:
            base_url: API基础URL / API base URL
            token: JWT认证令牌 / JWT authentication token
        """
        self.base_url = base_url.rstrip("/")
        self.token = token
    
    def set_token(self, token: str) -> None:
        """
        设置认证令牌
        Set authentication token
        
        Args:
            token: JWT认证令牌 / JWT authentication token
        """
        self.token = token
    
    def _build_headers(self) -> Dict[str, str]:
        """
        构建请求头
        Build request headers
        
        Returns:
            Dict[str, str]: 请求头字典 / Request headers dictionary
        """
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers
    
    def _handle_error(self, response: httpx.Response) -> None:
        """
        处理错误响应
        Handle error response
        
        Args:
            response: HTTP响应 / HTTP response
            
        Raises:
            APIError: API错误 / API error
        """
        try:
            data = response.json()
            message = data.get("message", "未知错误 / Unknown error")
            errors = data.get("errors", [])
        except Exception:
            message = response.text or "未知错误 / Unknown error"
            errors = []
        
        raise APIError(
            status_code=response.status_code,
            message=message,
            detail=response.text,
            errors=errors
        )
    
    async def request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        timeout: float = DEFAULT_TIMEOUT
    ) -> APIResponse:
        """
        发送API请求
        Send API request
        
        Args:
            method: HTTP方法 / HTTP method
            endpoint: API端点 / API endpoint
            data: 请求体数据 / Request body data
            params: 查询参数 / Query parameters
            timeout: 超时时间(秒) / Timeout in seconds
            
        Returns:
            APIResponse: API响应 / API response
            
        Raises:
            APIError: API错误 / API error
            APITimeoutError: 超时错误 / Timeout error
        """
        url = f"{self.base_url}{endpoint}"
        headers = self._build_headers()
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=data,
                    params=params,
                    timeout=timeout
                )
                
                if response.status_code >= 400:
                    self._handle_error(response)
                
                response_data = response.json()
                return APIResponse(**response_data)
                
        except httpx.TimeoutException:
            raise APITimeoutError(timeout=timeout)
        except APIError:
            raise
        except Exception as e:
            raise APIError(
                status_code=500,
                message=f"请求失败 / Request failed: {str(e)}"
            )
    
    async def get(
        self,
        endpoint: str,
        params: Optional[Dict] = None,
        timeout: float = DEFAULT_TIMEOUT
    ) -> APIResponse:
        """
        发送GET请求
        Send GET request
        """
        return await self.request("GET", endpoint, params=params, timeout=timeout)
    
    async def post(
        self,
        endpoint: str,
        data: Optional[Dict] = None,
        timeout: float = DEFAULT_TIMEOUT
    ) -> APIResponse:
        """
        发送POST请求
        Send POST request
        """
        return await self.request("POST", endpoint, data=data, timeout=timeout)
    
    async def put(
        self,
        endpoint: str,
        data: Optional[Dict] = None,
        timeout: float = DEFAULT_TIMEOUT
    ) -> APIResponse:
        """
        发送PUT请求
        Send PUT request
        """
        return await self.request("PUT", endpoint, data=data, timeout=timeout)
    
    async def delete(
        self,
        endpoint: str,
        timeout: float = DEFAULT_TIMEOUT
    ) -> APIResponse:
        """
        发送DELETE请求
        Send DELETE request
        """
        return await self.request("DELETE", endpoint, timeout=timeout)
