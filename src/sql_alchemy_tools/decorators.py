"""
    Декораторы для работы с SqlAlchemy.

    * from sqlalchemy_utils import transaction (готовые декораторы).

    * Пример базового декоратора:

        def custom_wrap(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                func(*args, **kwargs)
            return wrapper
"""

# -------------------------------- Стандартные модули
from functools import wraps
from typing import Callable

# -------------------------------- Сторонние библиотеки
from sqlalchemy.engine import Engine


# -------------------------------- Локальные модули


# ======================================================================================================================
class TransactionalMethod:  # todo: Криво, engine - нужно передавать явно
    """
        Декоратор для методов класса.

        Особенность! Класс, где применяется декоратор - должен иметь атрибут экземпляра "engine"!

    """

    def __init__(self, func: Callable):
        self.func = func

    def __get__(self, instance, owner):
        """
            Вызывается когда обращаются к методу: obj.method_name.

            :param instance: Это self (экземпляр класса).
            :param owner: Класс.
        """

        if instance is None:
            return self

        def wrapper(*args, **kwargs):
            # instance.engine - доступ к engine экземпляра:
            with instance.engine.begin() as conn:
                return self.func(instance, conn, *args, **kwargs)

        return wrapper


class NotFoundEngineError(Exception):
    """
        Декоратор с поздней привязкой engine для корректной работы с методами классов.
    """
    pass


class Transaction:
    """
        Реализация декоратора транзакций через класс.
        Декоратор с поздней привязкой engine для корректной работы с методами классов.
        wraps(func)  # Сохраняет метаданные [__name__ , __doc__, __annotations__, ...]

        Пример:

            @transaction(engine=my_engine)
            def create_user(conn, username, email):
                conn.execute(
                    "INSERT INTO users (username, email) VALUES (:username, :email)",
                    {"username": username, "email": email}
                )

        @
    """

    def __init__(self):
        self.engine = None

    def set_engine(self, engine: Engine):
        """
            Настраивает engine после создания экземпляра
        """
        self.engine = engine

    def __call__(self, func: Callable):
        if self.engine is None:
            raise NotFoundEngineError("В декоратор транзакций не передан 'Engine'")

        @wraps(func)
        def wrapper(*args, **kwargs):
            with self.engine.begin() as conn:
                return func(conn, *args, **kwargs)

        return wrapper


class TransactionWrapper:  # todo: Не работает в классах! на момент иниц. класса engine не существует
    """
        Реализация декоратора транзакций через класс.
    """

    def __init__(self, engine: Engine):
        self.engine = engine

    # def __call__(self, func):
    #     @wraps(func)
    #     def wrapper(*args, **kwargs):
    #         with self.engine.begin() as conn:
    #             return func(conn, *args, **kwargs)
    #
    #     return wrapper

    def wrap(self, func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            with self.engine.begin() as conn:
                return func(conn, *args, **kwargs)

        return wrapper


def create_transaction_decorator(engine: Engine):
    """
        Реализация декоратора транзакций на базе функций.
        Создает декоратор транзакции для конкретного engine.
    """

    def decorator(func: Callable):
        """
            Декоратор обеспечивает транзакцию.

            Пример:

                @transaction(engine=my_engine)
                def create_user(conn, username, email):
                    conn.execute(
                        "INSERT INTO users (username, email) VALUES (:username, :email)",
                        {"username": username, "email": email}
                    )

            @wraps(func)  # Сохраняет метаданные [__name__ , __doc__, __annotations__, ...]
        """

        @wraps(func)
        def wrapper(*args, **kwargs):
            # Транзакция и соединение
            with engine.begin() as conn:
                return func(conn, *args, **kwargs)

        return wrapper

    return decorator
