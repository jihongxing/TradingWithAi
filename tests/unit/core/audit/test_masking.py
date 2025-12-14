"""
数据脱敏服务测试 / Data Masking Service Tests

测试数据脱敏功能
Tests data masking functionality
"""
import pytest
from hypothesis import given, strategies as st, settings

from src.core.audit.masking import DataMaskingService


class TestDataMaskingService:
    """
    数据脱敏服务测试 / Data masking service tests
    """
    
    @pytest.fixture
    def masking_service(self):
        """创建脱敏服务实例 / Create masking service instance"""
        return DataMaskingService()
    
    @given(
        password=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        token=st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
        api_key=st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
    )
    @settings(max_examples=50)
    def test_sensitive_data_masking(self, password, token, api_key):
        """
        **Feature: audit-log, Property 20: Sensitive Data Masking**
        **Validates: Requirements 7.5**
        
        敏感字段必须被脱敏
        Sensitive fields must be masked
        """
        masking_service = DataMaskingService()
        
        data = {
            "username": "testuser",
            "password": password,
            "token": token,
            "api_key": api_key,
            "normal_field": "normal_value",
        }
        
        masked = masking_service.mask_dict(data)
        
        # 验证敏感字段被脱敏 / Verify sensitive fields are masked
        assert masked["password"] == "***MASKED***"
        assert masked["token"] == "***MASKED***"
        assert masked["api_key"] == "***MASKED***"
        
        # 验证非敏感字段未被脱敏 / Verify non-sensitive fields are not masked
        assert masked["username"] == "testuser"
        assert masked["normal_field"] == "normal_value"
    
    def test_mask_nested_sensitive_fields(self, masking_service):
        """
        测试嵌套敏感字段脱敏 / Test nested sensitive field masking
        """
        data = {
            "user": {
                "name": "John",
                "auth_info": {
                    "password": "secret123",
                    "api_key": "key-abc-123",
                },
            },
        }
        
        masked = masking_service.mask_dict(data)
        
        assert masked["user"]["name"] == "John"
        assert masked["user"]["auth_info"]["password"] == "***MASKED***"
        assert masked["user"]["auth_info"]["api_key"] == "***MASKED***"
    
    def test_mask_email_pattern(self, masking_service):
        """
        测试邮箱脱敏 / Test email masking
        """
        value = "user@example.com"
        masked = masking_service.mask_value(value)
        
        assert "***@example.com" == masked
    
    def test_mask_ip_pattern(self, masking_service):
        """
        测试IP地址脱敏 / Test IP address masking
        """
        value = "192.168.1.100"
        masked = masking_service.mask_value(value)
        
        assert masked == "***.***.***.***"
    
    def test_mask_list_data(self, masking_service):
        """
        测试列表数据脱敏 / Test list data masking
        """
        data = [
            {"password": "secret1"},
            {"password": "secret2"},
        ]
        
        masked = masking_service.mask_list(data)
        
        assert masked[0]["password"] == "***MASKED***"
        assert masked[1]["password"] == "***MASKED***"
    
    def test_add_custom_sensitive_field(self, masking_service):
        """
        测试添加自定义敏感字段 / Test adding custom sensitive field
        """
        masking_service.add_sensitive_field("custom_secret")
        
        data = {"custom_secret": "my_secret_value"}
        masked = masking_service.mask_dict(data)
        
        assert masked["custom_secret"] == "***MASKED***"
    
    def test_add_custom_mask_pattern(self, masking_service):
        """
        测试添加自定义脱敏模式 / Test adding custom mask pattern
        """
        masking_service.add_mask_pattern(
            "ssn",
            r"\d{3}-\d{2}-\d{4}",
            "***-**-****"
        )
        
        value = "123-45-6789"
        masked = masking_service.mask_value(value)
        
        assert masked == "***-**-****"
    
    def test_empty_data_handling(self, masking_service):
        """
        测试空数据处理 / Test empty data handling
        """
        assert masking_service.mask_dict({}) == {}
        assert masking_service.mask_dict(None) is None
        assert masking_service.mask_list([]) == []
        assert masking_service.mask_list(None) is None
        assert masking_service.mask_value("") == ""
        assert masking_service.mask_value(None) is None
