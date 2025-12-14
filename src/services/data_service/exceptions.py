"""
数据服务异常 / Data Service Exceptions
"""
from typing import Optional, Dict, Any, List
from src.core.exceptions import DataError


class DataPipelineError(DataError):
    def __init__(self, message: str, pipeline_id: Optional[str] = None,
                 step: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        self.pipeline_id = pipeline_id
        self.step = step
        error_details = details or {}
        if pipeline_id:
            error_details["pipeline_id"] = pipeline_id
        if step:
            error_details["step"] = step
        super().__init__(message, error_details)
        self.error_code = "DATA_PIPELINE_ERROR"


class DataSourceConnectionError(DataPipelineError):
    def __init__(self, message: str, source_type: Optional[str] = None,
                 source_name: Optional[str] = None, retry_count: int = 0,
                 details: Optional[Dict[str, Any]] = None):
        self.source_type = source_type
        self.source_name = source_name
        self.retry_count = retry_count
        error_details = details or {}
        if source_type:
            error_details["source_type"] = source_type
        if source_name:
            error_details["source_name"] = source_name
        error_details["retry_count"] = retry_count
        super().__init__(message, details=error_details)
        self.error_code = "DATA_SOURCE_CONNECTION_ERROR"


class DataValidationError(DataPipelineError):
    def __init__(self, message: str, field: Optional[str] = None, value: Any = None,
                 expected: Optional[str] = None,
                 validation_errors: Optional[List[Dict[str, Any]]] = None,
                 details: Optional[Dict[str, Any]] = None):
        self.field = field
        self.value = value
        self.expected = expected
        self.validation_errors = validation_errors or []
        error_details = details or {}
        if field:
            error_details["field"] = field
        if value is not None:
            error_details["value"] = str(value)
        if expected:
            error_details["expected"] = expected
        super().__init__(message, details=error_details)
        self.error_code = "DATA_VALIDATION_ERROR"


class DataQualityError(DataPipelineError):
    def __init__(self, message: str, quality_score: Optional[float] = None,
                 threshold: Optional[float] = None, issues: Optional[List[str]] = None,
                 missing_rate: Optional[float] = None, anomaly_rate: Optional[float] = None,
                 details: Optional[Dict[str, Any]] = None):
        self.quality_score = quality_score
        self.threshold = threshold
        self.issues = issues or []
        self.missing_rate = missing_rate
        self.anomaly_rate = anomaly_rate
        error_details = details or {}
        if quality_score is not None:
            error_details["quality_score"] = quality_score
        if threshold is not None:
            error_details["threshold"] = threshold
        if issues:
            error_details["issues"] = issues
        super().__init__(message, details=error_details)
        self.error_code = "DATA_QUALITY_ERROR"
