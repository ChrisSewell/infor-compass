"""
Logging configuration for Infor Data Fabric operations.

This module provides:
- Structured logging for debugging
- Performance metrics collection
- Error tracking and reporting
- Security event logging (without exposing credentials)
"""

import logging
import logging.handlers
import sys
import time
from pathlib import Path
from typing import Optional, Any, Dict
from datetime import datetime


class DataFabricLogger:
    """Custom logger for Data Fabric operations with security-aware logging."""
    
    def __init__(self, name: str = "infor_datafabric", log_level: str = "INFO"):
        """
        Initialize the logger.
        
        Args:
            name: Logger name
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, log_level.upper()))
        
        # Avoid duplicate handlers
        if not self.logger.handlers:
            self._setup_handlers()
        
        # Performance tracking
        self._start_times: Dict[str, float] = {}
    
    def _setup_handlers(self):
        """Set up console and file handlers with appropriate formatters."""
        
        # Console handler for immediate feedback
        console_handler = logging.StreamHandler(sys.stdout)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        console_handler.setLevel(logging.INFO)
        
        # Set encoding to UTF-8 for better Unicode support on Windows
        if hasattr(console_handler.stream, 'reconfigure'):
            console_handler.stream.reconfigure(encoding='utf-8')
        elif sys.platform == 'win32':
            # Alternative for older Python versions on Windows
            import io
            console_handler.stream = io.TextIOWrapper(
                console_handler.stream.buffer, encoding='utf-8'
            )
        
        # File handler for detailed logging
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        file_handler = logging.handlers.RotatingFileHandler(
            log_dir / "datafabric.log",
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        file_handler.setLevel(logging.DEBUG)
        
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
    
    def _sanitize_message(self, message: str, **kwargs) -> str:
        """
        Sanitize log messages to prevent credential exposure.
        
        Args:
            message: Log message
            **kwargs: Additional context
            
        Returns:
            Sanitized message
        """
        # Keywords that might contain sensitive information
        sensitive_keywords = [
            'password', 'secret', 'token', 'key', 'credential', 
            'auth', 'client_secret', 'access_token'
        ]
        
        sanitized_kwargs = {}
        for key, value in kwargs.items():
            if any(keyword in key.lower() for keyword in sensitive_keywords):
                sanitized_kwargs[key] = '[REDACTED]'
            else:
                sanitized_kwargs[key] = value
        
        if sanitized_kwargs:
            message += f" | Context: {sanitized_kwargs}"
        
        return message
    
    def debug(self, message: str, **kwargs):
        """Log debug message with sanitization."""
        self.logger.debug(self._sanitize_message(message, **kwargs))
    
    def info(self, message: str, **kwargs):
        """Log info message with sanitization."""
        self.logger.info(self._sanitize_message(message, **kwargs))
    
    def warning(self, message: str, **kwargs):
        """Log warning message with sanitization."""
        self.logger.warning(self._sanitize_message(message, **kwargs))
    
    def error(self, message: str, **kwargs):
        """Log error message with sanitization."""
        self.logger.error(self._sanitize_message(message, **kwargs))
    
    def critical(self, message: str, **kwargs):
        """Log critical message with sanitization."""
        self.logger.critical(self._sanitize_message(message, **kwargs))
    
    def log_connection_attempt(self, connection_type: str, tenant_id: str):
        """Log connection attempt."""
        self.info(f"Attempting {connection_type} connection", 
                 connection_type=connection_type, tenant_id=tenant_id)
    
    def log_connection_success(self, connection_type: str, tenant_id: str):
        """Log successful connection."""
        self.info(f"Successfully established {connection_type} connection", 
                 connection_type=connection_type, tenant_id=tenant_id)
    
    def log_connection_failure(self, connection_type: str, tenant_id: str, error: str):
        """Log connection failure."""
        self.error(f"Failed to establish {connection_type} connection: {error}", 
                  connection_type=connection_type, tenant_id=tenant_id)
    
    def log_query_start(self, query_id: str, sql: str):
        """Log query execution start."""
        # Truncate long queries for logging
        truncated_sql = sql[:200] + "..." if len(sql) > 200 else sql
        self.info(f"Starting query execution", 
                 query_id=query_id, sql=truncated_sql)
        self._start_times[query_id] = time.time()
    
    def log_query_complete(self, query_id: str, row_count: Optional[int] = None):
        """Log query completion with performance metrics."""
        if query_id in self._start_times:
            duration = time.time() - self._start_times[query_id]
            del self._start_times[query_id]
        else:
            duration = None
        
        self.info(f"Query completed successfully", 
                 query_id=query_id, duration_seconds=duration, row_count=row_count)
    
    def log_query_error(self, query_id: str, error: str):
        """Log query execution error."""
        if query_id in self._start_times:
            duration = time.time() - self._start_times[query_id]
            del self._start_times[query_id]
        else:
            duration = None
        
        self.error(f"Query execution failed: {error}", 
                  query_id=query_id, duration_seconds=duration)
    
    def log_authentication(self, method: str, success: bool):
        """Log authentication attempts."""
        if success:
            self.info(f"Authentication successful", method=method)
        else:
            self.warning(f"Authentication failed", method=method)
    
    def log_performance_warning(self, operation: str, duration: float, threshold: float = 30.0):
        """Log performance warnings for slow operations."""
        if duration > threshold:
            self.warning(f"Slow operation detected: {operation}", 
                        duration_seconds=duration, threshold_seconds=threshold)
    
    def log_data_access(self, table_name: str, action: str, row_count: Optional[int] = None):
        """Log data access for audit purposes."""
        self.info(f"Data access: {action}", 
                 table_name=table_name, action=action, row_count=row_count, 
                 timestamp=datetime.utcnow().isoformat())


class PerformanceTimer:
    """Context manager for measuring operation performance."""
    
    def __init__(self, logger: DataFabricLogger, operation_name: str):
        """
        Initialize performance timer.
        
        Args:
            logger: DataFabricLogger instance
            operation_name: Name of the operation being timed
        """
        self.logger = logger
        self.operation_name = operation_name
        self.start_time = None
    
    def __enter__(self):
        """Start timing."""
        self.start_time = time.time()
        self.logger.debug(f"Starting operation: {self.operation_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """End timing and log results."""
        if self.start_time:
            duration = time.time() - self.start_time
            if exc_type:
                self.logger.error(f"Operation failed: {self.operation_name}", 
                                duration_seconds=duration)
            else:
                self.logger.debug(f"Operation completed: {self.operation_name}", 
                                duration_seconds=duration)
                # Check for performance warnings
                self.logger.log_performance_warning(self.operation_name, duration)


# Global logger instance
logger = DataFabricLogger()


def get_logger(name: Optional[str] = None, log_level: str = "INFO") -> DataFabricLogger:
    """
    Get a logger instance.
    
    Args:
        name: Logger name (uses default if None)
        log_level: Logging level
        
    Returns:
        DataFabricLogger instance
    """
    if name:
        return DataFabricLogger(name, log_level)
    return logger


def time_operation(operation_name: str):
    """
    Decorator for timing operations.
    
    Args:
        operation_name: Name of the operation
        
    Returns:
        Decorated function
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            with PerformanceTimer(logger, operation_name):
                return func(*args, **kwargs)
        return wrapper
    return decorator
