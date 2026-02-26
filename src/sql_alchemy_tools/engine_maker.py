"""
    Модуль для создания подключений к базам данных через SQLAlchemy.
    Реализует фабрику engine-ов SQLAlchemy с унифицированным интерфейсом.
    Поддерживает как строки подключения, так и параметризованные конфигурации.
"""

from sqlalchemy import create_engine
# from sqlalchemy.engine.base import Engine  # Правильный путь для Engine
# from sqlalchemy.engine.url import URL     # Правильный путь для URL

from sqlalchemy.engine import Engine
# from sqlalchemy.engine.base import Engine  # Более точный путь
from sqlalchemy.engine import URL
# from sqlalchemy.engine.url import URL


from src.config_interface.config_base import ConfigBase


# ======================================================================================================================
class EngineDBMaker:
    """
        Класс - фабрика подключений к БД.
        Реализует шаблон Factory Method для создания engine SQLAlchemy с единым интерфейсом для различных типов БД.
    """

    def __init__(self, config: ConfigBase):
        """
            Инициализирует подключение с конфигурацией.
            :param config: Объект конфигурации, реализующий ConfigBase
        """

        self.config = config.get_config()

    @property
    def url_string(self) -> str | URL:
        """
            Формирует URL строку подключения из словаря в строку объекта URL (from sqlalchemy.engine import URL)
            для "скармливания" в create_engine().

            Примеры:
                get_url_string({"drivername": "sqlite", "database": "local_base.db"}) ->
                    * 'sqlite:///local_base.db'

                get_url_string("sqlite+aiosqlite:///local_base.db")
                    * 'sqlite+aiosqlite:///local_base.db'
        """

        return URL.create(**self.config)

    def get_engine(self) -> Engine:
        """
             Создает и возвращает engine SQLAlchemy.
            :return Engine: Объект engine для работы с БД.
        """
        # Создаем объект engine для подключения через SQLAlchemy к бд:
        return create_engine(self.url_string)
