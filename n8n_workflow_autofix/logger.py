"""
Centralized Logging System for n8n Workflow Builder

Provides structured logging with JSON format, file rotation, and multiple output targets.
Configurable via environment variables - NO HARDCODED PATHS OR SETTINGS.
"""

import logging
import logging.handlers
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from enum import Enum


class LogLevel(Enum):
    """Log level enumeration."""
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields if present
        if hasattr(record, "extra_data"):
            log_data["extra"] = record.extra_data
        
        return json.dumps(log_data)


class N8nLogger:
    """
    Centralized logger for the n8n workflow builder.
    
    Features:
    - Structured JSON logging
    - File rotation
    - Console and file output
    - Configurable log levels
    - Performance metrics logging
    """
    
    _instance: Optional['N8nLogger'] = None
    _initialized: bool = False
    
    def __new__(cls):
        """Singleton pattern to ensure one logger instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize logger with configuration from environment."""
        if self._initialized:
            return
        
        # Get configuration from environment
        self.log_level = os.getenv("LOG_LEVEL", "INFO").upper()
        self.log_dir = os.getenv("LOG_DIR", "./logs")
        self.log_file = os.getenv("LOG_FILE", "n8n_builder.log")
        self.json_logging = os.getenv("JSON_LOGGING", "true").lower() == "true"
        self.console_logging = os.getenv("CONSOLE_LOGGING", "true").lower() == "true"
        self.max_bytes = int(os.getenv("LOG_MAX_BYTES", str(10 * 1024 * 1024)))  # 10MB default
        self.backup_count = int(os.getenv("LOG_BACKUP_COUNT", "5"))
        
        # Create log directory
        Path(self.log_dir).mkdir(parents=True, exist_ok=True)
        
        # Initialize root logger
        self.logger = logging.getLogger("n8n_builder")
        self.logger.setLevel(getattr(logging, self.log_level))
        self.logger.handlers.clear()  # Clear any existing handlers
        
        # Add handlers
        self._add_file_handler()
        if self.console_logging:
            self._add_console_handler()
        
        self._initialized = True
        self.logger.info("Logger initialized", extra={"extra_data": {
            "log_level": self.log_level,
            "log_dir": self.log_dir,
            "json_logging": self.json_logging
        }})
    
    def _add_file_handler(self):
        """Add rotating file handler."""
        log_path = os.path.join(self.log_dir, self.log_file)
        
        file_handler = logging.handlers.RotatingFileHandler(
            log_path,
            maxBytes=self.max_bytes,
            backupCount=self.backup_count
        )
        
        if self.json_logging:
            file_handler.setFormatter(JSONFormatter())
        else:
            file_handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            ))
        
        self.logger.addHandler(file_handler)
    
    def _add_console_handler(self):
        """Add console handler."""
        console_handler = logging.StreamHandler(sys.stdout)
        
        # Console uses simple format for readability
        console_handler.setFormatter(logging.Formatter(
            '%(levelname)s - %(message)s'
        ))
        
        self.logger.addHandler(console_handler)
    
    def debug(self, message: str, **kwargs):
        """Log debug message."""
        self.logger.debug(message, extra={"extra_data": kwargs} if kwargs else None)
    
    def info(self, message: str, **kwargs):
        """Log info message."""
        self.logger.info(message, extra={"extra_data": kwargs} if kwargs else None)
    
    def warning(self, message: str, **kwargs):
        """Log warning message."""
        self.logger.warning(message, extra={"extra_data": kwargs} if kwargs else None)
    
    def error(self, message: str, **kwargs):
        """Log error message."""
        self.logger.error(message, extra={"extra_data": kwargs} if kwargs else None)
    
    def critical(self, message: str, **kwargs):
        """Log critical message."""
        self.logger.critical(message, extra={"extra_data": kwargs} if kwargs else None)
    
    def exception(self, message: str, exc_info=True, **kwargs):
        """Log exception with traceback."""
        self.logger.exception(message, exc_info=exc_info, extra={"extra_data": kwargs} if kwargs else None)
    
    def log_api_request(self, method: str, url: str, status_code: Optional[int] = None, 
                       duration_ms: Optional[float] = None, **kwargs):
        """Log API request details."""
        data = {
            "type": "api_request",
            "method": method,
            "url": url,
            "status_code": status_code,
            "duration_ms": duration_ms,
            **kwargs
        }
        self.info(f"API Request: {method} {url}", **data)
    
    def log_api_response(self, method: str, url: str, status_code: int, 
                        duration_ms: float, **kwargs):
        """Log API response details."""
        data = {
            "type": "api_response",
            "method": method,
            "url": url,
            "status_code": status_code,
            "duration_ms": duration_ms,
            **kwargs
        }
        
        level = "info" if 200 <= status_code < 400 else "error"
        getattr(self, level)(f"API Response: {method} {url} - {status_code}", **data)
    
    def log_workflow_operation(self, operation: str, workflow_id: Optional[str] = None,
                              workflow_name: Optional[str] = None, **kwargs):
        """Log workflow operation."""
        data = {
            "type": "workflow_operation",
            "operation": operation,
            "workflow_id": workflow_id,
            "workflow_name": workflow_name,
            **kwargs
        }
        self.info(f"Workflow Operation: {operation}", **data)
    
    def log_test_execution(self, test_name: str, status: str, duration_ms: Optional[float] = None,
                          **kwargs):
        """Log test execution."""
        data = {
            "type": "test_execution",
            "test_name": test_name,
            "status": status,
            "duration_ms": duration_ms,
            **kwargs
        }
        
        level = "info" if status == "passed" else "error"
        getattr(self, level)(f"Test: {test_name} - {status}", **data)
    
    def log_validation(self, validation_type: str, is_valid: bool, issues: Optional[list] = None,
                      **kwargs):
        """Log validation results."""
        data = {
            "type": "validation",
            "validation_type": validation_type,
            "is_valid": is_valid,
            "issue_count": len(issues) if issues else 0,
            **kwargs
        }
        
        level = "info" if is_valid else "warning"
        getattr(self, level)(f"Validation: {validation_type} - {'Valid' if is_valid else 'Invalid'}", **data)
    
    def log_performance_metric(self, metric_name: str, value: float, unit: str = "ms", **kwargs):
        """Log performance metric."""
        data = {
            "type": "performance_metric",
            "metric_name": metric_name,
            "value": value,
            "unit": unit,
            **kwargs
        }
        self.info(f"Performance: {metric_name} = {value}{unit}", **data)
    
    def get_logger(self, name: str) -> logging.Logger:
        """Get a child logger with the specified name."""
        return logging.getLogger(f"n8n_builder.{name}")


# Global logger instance
_logger_instance: Optional[N8nLogger] = None


def get_logger() -> N8nLogger:
    """
    Get the global logger instance.
    
    Returns:
        N8nLogger instance
    """
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = N8nLogger()
    return _logger_instance


def setup_logger(
    log_level: Optional[str] = None,
    log_dir: Optional[str] = None,
    json_logging: Optional[bool] = None
) -> N8nLogger:
    """
    Setup logger with custom configuration.
    
    Args:
        log_level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directory for log files
        json_logging: Enable JSON logging format
    
    Returns:
        Configured N8nLogger instance
    """
    if log_level:
        os.environ["LOG_LEVEL"] = log_level
    if log_dir:
        os.environ["LOG_DIR"] = log_dir
    if json_logging is not None:
        os.environ["JSON_LOGGING"] = str(json_logging).lower()
    
    # Force re-initialization
    global _logger_instance
    _logger_instance = None
    N8nLogger._initialized = False
    
    return get_logger()
