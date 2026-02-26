"""
    pass
"""

# -------------------------------- Стандартные модули
from functools import wraps
from typing import Callable

# -------------------------------- Сторонние библиотеки

# -------------------------------- Локальные модули
from src.universal_excel_parser.custom_errors import BaseExcelParserError


# ======================================================================================================================
class ErrorPayloadUpdater:
    """
        Реализация декоратора через класс.

        Пример:

            @ErrorPayloadUpdater.set_payload(payload=payload)
            def create_user(conn, username, email):
                pass

    """

    def __init__(self):
        self.payload = None

    def set_payload(self, payload: dict):
        """
            Настраивает payload после создания экземпляра
        """

        self.payload = payload

    def __call__(self, func: Callable):
        if self.payload is None:
            raise ValueError("В декоратор не передан аргумент 'payload'")

        @wraps(func)
        def wrapper(*args, **kwargs):

            try:

                # Основная логика:
                return func(*args, **kwargs)

            except BaseExcelParserError as e:
                # Ловим только кастомные ошибки - у них гарантировано есть .data
                e.data = self.payload | e.data
                raise e

            except Exception as e:
                # Другие ошибки:
                raise e

        return wrapper
