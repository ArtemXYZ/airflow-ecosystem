"""
    Фабричные функция создающая обычный logger для применения вне Airflow.
"""

import logging

from src.beauty_printer.color_loggers.color_logger import ColorLogger


# ======================================================================================================================
def create_color_logger(name: str = "app") -> ColorLogger:
    """
        Создает ColorLogger со стандартным logger (logging)
    """

    _logger = logging.getLogger(name)
    return ColorLogger(_logger)
