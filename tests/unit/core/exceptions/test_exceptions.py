"""
异常体系单元测试 / Exception Hierarchy Unit Tests

测试异常类的创建、继承和序列化
Tests exception class creation, inheritance, and serialization
"""
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from src.core.exceptions import (
    QuantPlatformError,
    DataError,
    ModelError,
    TradingError,
    RiskError,
    ConfigurationError,
    ValidationError,
)


class TestQuantPlatformError:
    """基础异常测试类 / Base exception test class"""
    
    def test_create_error(self):
        """
        测试创建异常 / Test creating exception
        """
        error = QuantPlatformError(
            message="Something went wrong",
            error_code="TEST_ERROR",
            details={"key": "value"},
        )
        
        assert error.message == "Something went wrong"
        assert error.error_code == "TEST_ERROR"
        assert error.details == {"key": "value"}
        assert str(error) == "Something went wrong"
    
    def test_default_values(self):
        """
        测试默认值 / Test default values
        """
        error = QuantPlatformError(message="Error")
        
        assert error.error_code == "UNKNOWN_ERROR"
        assert error.details == {}
    
    def test_to_dict(self):
        """
        测试转换为字典 / Test converting to dict
        """
        error = QuantPlatformError(
            message="Test error",
            error_code="TEST_ERROR",
            details={"context": "test"},
        )
        
        result = error.to_dict()
        
        assert result["error_code"] == "TEST_ERROR"
        assert result["message"] == "Test error"
        assert result["details"] == {"context": "test"}
    
    def test_is_exception(self):
        """
        测试是Exception子类 / Test is Exception subclass
        """
        error = QuantPlatformError(message="Error")
        
        assert isinstance(error, Exception)
    
    def test_can_be_raised(self):
        """
        测试可以被抛出 / Test can be raised
        """
        with pytest.raises(QuantPlatformError) as exc_info:
            raise QuantPlatformError(message="Test error")
        
        assert exc_info.value.message == "Test error"


class TestDomainExceptions:
    """
    领域异常测试 / Domain Exception Tests
    
    Property 10: Exception Hierarchy
    """
    
    @pytest.mark.parametrize("exception_class,expected_code", [
        (DataError, "DATA_ERROR"),
        (ModelError, "MODEL_ERROR"),
        (TradingError, "TRADING_ERROR"),
        (RiskError, "RISK_ERROR"),
        (ConfigurationError, "CONFIG_ERROR"),
        (ValidationError, "VALIDATION_ERROR"),
    ])
    def test_domain_exception_error_codes(self, exception_class, expected_code):
        """
        测试领域异常错误代码 / Test domain exception error codes
        """
        error = exception_class(message="Test error")
        
        assert error.error_code == expected_code
    
    @pytest.mark.parametrize("exception_class", [
        DataError,
        ModelError,
        TradingError,
        RiskError,
        ConfigurationError,
        ValidationError,
    ])
    def test_domain_exceptions_inherit_from_base(self, exception_class):
        """
        测试领域异常继承自基类 / Test domain exceptions inherit from base
        
        Property 10: Exception Hierarchy
        """
        error = exception_class(message="Test error")
        
        assert isinstance(error, QuantPlatformError)
        assert isinstance(error, Exception)
    
    @pytest.mark.parametrize("exception_class", [
        DataError,
        ModelError,
        TradingError,
        RiskError,
        ConfigurationError,
        ValidationError,
    ])
    def test_domain_exceptions_have_required_fields(self, exception_class):
        """
        测试领域异常有必需字段 / Test domain exceptions have required fields
        
        Property 10: Exception Hierarchy
        """
        details = {"key": "value"}
        error = exception_class(message="Test error", details=details)
        
        assert hasattr(error, "message")
        assert hasattr(error, "error_code")
        assert hasattr(error, "details")
        assert error.message == "Test error"
        assert error.details == details
    
    @pytest.mark.parametrize("exception_class", [
        DataError,
        ModelError,
        TradingError,
        RiskError,
        ConfigurationError,
        ValidationError,
    ])
    def test_domain_exceptions_to_dict(self, exception_class):
        """
        测试领域异常to_dict方法 / Test domain exceptions to_dict method
        """
        error = exception_class(message="Test error", details={"key": "value"})
        result = error.to_dict()
        
        assert "error_code" in result
        assert "message" in result
        assert "details" in result


class TestExceptionUsage:
    """异常使用场景测试 / Exception usage scenario tests"""
    
    def test_data_error_usage(self):
        """
        测试DataError使用场景 / Test DataError usage scenario
        """
        with pytest.raises(DataError) as exc_info:
            raise DataError(
                message="Failed to fetch market data",
                details={"symbol": "AAPL", "source": "yahoo"},
            )
        
        error = exc_info.value
        assert error.error_code == "DATA_ERROR"
        assert error.details["symbol"] == "AAPL"
    
    def test_trading_error_usage(self):
        """
        测试TradingError使用场景 / Test TradingError usage scenario
        """
        with pytest.raises(TradingError) as exc_info:
            raise TradingError(
                message="Order rejected",
                details={"order_id": "123", "reason": "insufficient funds"},
            )
        
        error = exc_info.value
        assert error.error_code == "TRADING_ERROR"
        assert error.details["reason"] == "insufficient funds"
    
    def test_risk_error_usage(self):
        """
        测试RiskError使用场景 / Test RiskError usage scenario
        """
        with pytest.raises(RiskError) as exc_info:
            raise RiskError(
                message="Position limit exceeded",
                details={"current": 100, "limit": 50},
            )
        
        error = exc_info.value
        assert error.error_code == "RISK_ERROR"
        assert error.details["current"] == 100


class TestExceptionHierarchyProperty:
    """
    异常层次结构属性测试 / Exception Hierarchy Property Tests
    
    Property 10: Exception Hierarchy
    """
    
    @given(message=st.text(min_size=1, max_size=100))
    @settings(max_examples=50)
    @pytest.mark.property
    def test_all_exceptions_have_message(self, message: str):
        """
        测试所有异常都有消息 / Test all exceptions have message
        """
        exception_classes = [
            QuantPlatformError,
            DataError,
            ModelError,
            TradingError,
            RiskError,
            ConfigurationError,
            ValidationError,
        ]
        
        for cls in exception_classes:
            if cls == QuantPlatformError:
                error = cls(message=message)
            else:
                error = cls(message=message)
            
            assert error.message == message
            assert str(error) == message
