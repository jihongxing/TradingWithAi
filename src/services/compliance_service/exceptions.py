"""
合规审计服务异常 / Compliance Audit Service Exceptions

定义合规服务相关的自定义异常类。
Defines custom exception classes for compliance services.
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any


class ComplianceErrorCategory(Enum):
    """
    错误类别 / Error Category
    """
    AUDIT = "audit"            # 审计错误 / Audit errors
    LINEAGE = "lineage"        # 血缘错误 / Lineage errors
    RETENTION = "retention"    # 保留错误 / Retention errors
    REPORT = "report"          # 报告错误 / Report errors
    VALIDATION = "validation"  # 验证错误 / Validation errors
    SYSTEM = "system"          # 系统错误 / System errors


class ComplianceErrorCode(Enum):
    """
    错误代码 / Error Code
    """
    # 审计错误 / Audit errors (4xxx)
    INTEGRITY_VIOLATION = 4001
    EXPORT_FAILED = 4002
    RECORD_NOT_FOUND = 4003
    INVALID_FILTER = 4004
    
    # 血缘错误 / Lineage errors (5xxx)
    LINEAGE_NOT_FOUND = 5001
    LINEAGE_INTEGRITY_FAILED = 5002
    TRADE_NOT_FOUND = 5003
    
    # 保留错误 / Retention errors (6xxx)
    LEGAL_HOLD_ACTIVE = 6001
    ARCHIVE_FAILED = 6002
    POLICY_NOT_FOUND = 6003
    INVALID_RETENTION_PERIOD = 6004
    
    # 报告错误 / Report errors (7xxx)
    REPORT_NOT_FOUND = 7001
    TEMPLATE_NOT_FOUND = 7002
    GENERATION_FAILED = 7003
    INVALID_PERIOD = 7004
    
    # 系统错误 / System errors (9xxx)
    INTERNAL_ERROR = 9001
    DATABASE_ERROR = 9002


@dataclass
class ComplianceError(Exception):
    """
    合规错误基类 / Compliance Error Base Class
    
    所有合规服务异常的基类。
    Base class for all compliance service exceptions.
    """
    code: ComplianceErrorCode
    message: str
    category: ComplianceErrorCategory
    details: Optional[Dict[str, Any]] = None
    
    def __str__(self) -> str:
        return f"[{self.code.name}] {self.message}"
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        """
        return {
            "code": self.code.value,
            "code_name": self.code.name,
            "message": self.message,
            "category": self.category.value,
            "details": self.details,
        }


class IntegrityViolationError(ComplianceError):
    """
    完整性违规错误 / Integrity Violation Error
    """
    def __init__(
        self, 
        message: str = "Integrity violation detected", 
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=ComplianceErrorCode.INTEGRITY_VIOLATION,
            message=message,
            category=ComplianceErrorCategory.AUDIT,
            details=details,
        )


class LineageNotFoundError(ComplianceError):
    """
    血缘未找到错误 / Lineage Not Found Error
    """
    def __init__(
        self, 
        trade_id: str, 
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=ComplianceErrorCode.LINEAGE_NOT_FOUND,
            message=f"Lineage not found for trade: {trade_id}",
            category=ComplianceErrorCategory.LINEAGE,
            details=details or {"trade_id": trade_id},
        )


class LegalHoldActiveError(ComplianceError):
    """
    法律保留激活错误 / Legal Hold Active Error
    """
    def __init__(
        self, 
        resource_id: str, 
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=ComplianceErrorCode.LEGAL_HOLD_ACTIVE,
            message=f"Legal hold is active for resource: {resource_id}",
            category=ComplianceErrorCategory.RETENTION,
            details=details or {"resource_id": resource_id},
        )


class ReportNotFoundError(ComplianceError):
    """
    报告未找到错误 / Report Not Found Error
    """
    def __init__(
        self, 
        report_id: str, 
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=ComplianceErrorCode.REPORT_NOT_FOUND,
            message=f"Report not found: {report_id}",
            category=ComplianceErrorCategory.REPORT,
            details=details or {"report_id": report_id},
        )


class RetentionPolicyNotFoundError(ComplianceError):
    """
    保留策略未找到错误 / Retention Policy Not Found Error
    """
    def __init__(
        self, 
        policy_id: str, 
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=ComplianceErrorCode.POLICY_NOT_FOUND,
            message=f"Retention policy not found: {policy_id}",
            category=ComplianceErrorCategory.RETENTION,
            details=details or {"policy_id": policy_id},
        )
