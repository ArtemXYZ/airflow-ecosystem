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
    print('Неудачный импорт "BaseHook" - скрипт запущен вне "Airflow".')

# ---------------------------- Сторонние:
from dotenv import find_dotenv, load_dotenv  # Для переменных окружения

# ---------------------------- Локальные:
from src.config_interface.config_base import ConfigBase

load_dotenv(find_dotenv())  # Загружаем переменную окружения


# =====================================================================================================================
class OutsideConfigMailMaker(ConfigBase):
    """
        Параметры подключения к почтовому клиенту для работы локально.
        Для работы необходимо передать имена переменных окружения (расположенных в файле ".env").
        Сформируется конфигурация подключения в словаре (dict).
    """

    def __init__(
            self,
            login_env_name: str,
            password_env_name: str,
            host_env_name: str,
            port_env_name: str,

    ):
        self.login_env_name = login_env_name
        self.password_env_name = password_env_name
        self.host_env_name = host_env_name
        self.port_env_name = port_env_name

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к Mail.
        """

        return {
            "LOGIN": os.environ.get(self.login_env_name),
            "PASSWORD": os.environ.get(self.password_env_name),
            "HOST": os.environ.get(self.host_env_name),
            "PORT": os.environ.get(self.port_env_name),
        }


class AirflowConfigMailMaker(ConfigBase):
    """
        Параметры подключения к почтовому клиенту для работы в среде Airflow.
        Получает данные из переменных окружения в среде Airflow через указание ее имени "config_name".
        Для формирования конфига необходимо передать "config_name" (определенному в "Connections").
    """

    def __init__(self, config_name: str):
        self.config_name = config_name

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к Mail.
        """

        # Получает конфиг подключения к DB:
        conf_json = BaseHook.get_connection(self.config_name)

        return {
            "LOGIN": conf_json.login,
            "PASSWORD": conf_json.password,
            "HOST": conf_json.host,
            "PORT": conf_json.port,
        }
