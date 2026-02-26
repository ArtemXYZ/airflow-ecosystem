"""
    Фабричные функция создающая logger под среду Airflow.
"""

# Для Airflow 2.x - правильный импорт:
# from airflow.utils.log.logging_mixin import LoggingMixin

import logging

# cannot import name 'LoggingMixin' from 'airflow'
# (/home/airflow/.local/lib/python3.10/site-packages/airflow/__init__.py)
# from airflow import LoggingMixin

from src.beauty_printer.color_loggers.color_logger import ColorLogger


# ======================================================================================================================
def create_color_logger(name: str = "app") -> ColorLogger:
    """
        Создает ColorLogger из logger Airflow (LoggingMixin)
    """

    # _logger = LoggingMixin().log
    _logger = logging.getLogger(name)
    return ColorLogger(_logger)
