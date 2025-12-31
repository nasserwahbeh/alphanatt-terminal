"""Logging configuration for the AlphaNatt backend."""
import logging
import sys
from typing import Optional


def setup_logging(level: str = "INFO", name: Optional[str] = None) -> logging.Logger:
    """Configure and return a logger instance.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        name: Logger name (defaults to 'alphanatt')

    Returns:
        Configured logger instance
    """
    logger_name = name or "alphanatt"
    logger = logging.getLogger(logger_name)

    # Avoid duplicate handlers if called multiple times
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Console handler with formatting
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG)

    # Format: [timestamp] [level] [module] message
    formatter = logging.Formatter(
        fmt="[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


# Default logger instance
logger = setup_logging()


def get_logger(name: str) -> logging.Logger:
    """Get a child logger with the given name.

    Args:
        name: Module/component name (e.g., 'metrics', 'vwap')

    Returns:
        Logger instance with the given name
    """
    return logging.getLogger(f"alphanatt.{name}")
