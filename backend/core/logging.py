"""
Logging Configuration
====================
Structured logging setup for the application.

Provides:
- setup_logging(): Configure logging with JSON structured format
- Per-module loggers
- DEBUG/INFO/ERROR levels
"""

import logging
import sys
import warnings
from pathlib import Path


def setup_logging(log_level: str = "INFO", log_file: str = None) -> None:
    """
    Configure application logging.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional file path for log file
        
    Example:
        setup_logging("INFO")
        logger = logging.getLogger(__name__)
        logger.info("Application started")
    """
    # Create logs directory if needed
    if log_file:
        log_path = Path(log_file).parent
        log_path.mkdir(parents=True, exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level.upper())
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler with formatted output
    # Force UTF-8 encoding on Windows to avoid UnicodeEncodeError with special characters
    console_handler = logging.StreamHandler(sys.stdout)
    if hasattr(console_handler, 'setEncoding'):
        console_handler.setEncoding('utf-8')
    console_handler.setLevel(log_level.upper())
    
    # Format: [LEVEL] module:function:line - message
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
        file_handler.setLevel(log_level.upper())
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    
    # Suppress verbose libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
    logging.getLogger("transformers").setLevel(logging.ERROR)
    logging.getLogger("numpy").setLevel(logging.ERROR)
    logging.getLogger("huggingface_hub").setLevel(logging.WARNING)
    
    # Suppress Python deprecation warnings
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    warnings.filterwarnings("ignore", category=UserWarning)
