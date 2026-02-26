"""
    Модуль содержит универсальный конструктор конфигураций подключений к базам данных в соответствии
    с шаблоном "ConfigBase" (единый интерфейс во всех инструментах) для работы вне среды Airflow.

    Для работы скопируйте на локальную машину и выполните pip install python-dotenv (если не установлено).
"""

# ---------------------------- Базовые:
import os

# ---------------------------- Airflow:
try:
    from airflow.hooks.base import BaseHook
except ImportError:
    from src.airflow.fakes.fake_classes import BaseHook

# ---------------------------- Сторонние:
from dotenv import find_dotenv, load_dotenv  # Для переменных окружения

# ---------------------------- Локальные:
from src.config_interface.config_base import ConfigBase

load_dotenv(find_dotenv())  # Загружаем переменную окружения


# ======================================================================================================================
class OutsideConfigDBMaker(ConfigBase):
    """
        Параметры подключения к базе данных для работы локально.
        Для работы необходимо передать имена переменных окружения (расположенных в файле ".env").
        Сформируется конфигурация подключения в словаре (dict), SqlAlchemy автоматически преобразует
        данные в строку подключения при передаче в create_engine  (from sqlalchemy import create_engine).
    """

    def __init__(
            self,
            user_name: str,
            password: str,
            host: str,
            port: str,
            database: str,
            driver_name: str = None,
    ):
        self.driver_name = driver_name
        self.user_name = user_name
        self.password = password
        self.host = host
        self.port = port
        self.database = database

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к Rabbitmq.
        """

        return {
            "drivername": os.environ.get(self.driver_name) if self.driver_name else "postgresql",
            "username": os.environ.get(self.user_name),
            "password": os.environ.get(self.password),
            "host": os.environ.get(self.host),
            "port": os.environ.get(self.port),
            "database": os.environ.get(self.database),
        }


class AirflowConfigDBMaker(ConfigBase):  
    """
        Параметры подключения к базам данных для работы в среде Airflow.
        Получает данные из переменных окружения в среде Airflow через указание ее имени "config_name".
        Для формирования конфига необходимо передать "config_name" (определенному в "Connections")
        и "driver_name" (по умолчанию - 'postgresql').
    """

    def __init__(self, config_name: str, driver_name: str = None):
        self.config_name = config_name
        self.driver_name = driver_name

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к DB.
        """

        # Получает конфиг подключения к DB:
        conf_json = BaseHook.get_connection(self.config_name)

        return {
            "drivername": self.driver_name if self.driver_name else "postgresql",
            "username": conf_json.login,
            "password": conf_json.login,
            "host": conf_json.host,
            "port": conf_json.port,
            "database": conf_json.schema,
        }
        