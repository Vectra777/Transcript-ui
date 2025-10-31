"""Logging configuration for the transcript application."""

import logging
import sys
from pathlib import Path
from typing import Optional


def setup_logging(
    log_file: Optional[str] = None,
    level: int = logging.INFO,
    console: bool = True
) -> logging.Logger:
    """Setup logging configuration.
    
    Args:
        log_file: Path to log file. If None, uses default location.
        level: Logging level (default: INFO)
        console: Whether to also log to console (default: True)
        
    Returns:
        Configured logger instance
    """
    # Create logger
    logger = logging.getLogger("transcript")
    logger.setLevel(level)
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Add console handler if requested
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # Add file handler if log_file specified
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Get a logger instance.
    
    Args:
        name: Logger name. If None, returns root transcript logger.
        
    Returns:
        Logger instance
    """
    if name:
        return logging.getLogger(f"transcript.{name}")
    return logging.getLogger("transcript")


# Setup default logging
_default_logger = None


def get_default_logger() -> logging.Logger:
    """Get the default configured logger."""
    global _default_logger
    if _default_logger is None:
        _default_logger = setup_logging(level=logging.INFO, console=True)
    return _default_logger
