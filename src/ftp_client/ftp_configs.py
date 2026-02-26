"""
    Модуль содержит универсальный конструктор конфигураций подключений к FTP клиенту в соответствии
    с шаблоном "ConfigBase" (единый интерфейс во всех инструментах) для работы вне среды Airflow.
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

# Загружаем переменную окружения
load_dotenv(find_dotenv())


# =====================================================================================================================
class OutsideFtpConfig(ConfigBase):
    """
        Клиент для работы с FTP.
    """

    def __init__(self, timeout: int = 30) -> None:
        self.timeout = timeout

    def get_config(self) -> dict:
        return {
            'LOGIN': os.environ.get('LOGIN_FTP_FNS'),
            'PASSWORD': os.environ.get('PASSWORD_FTP_FNS'),
            'HOST': os.environ.get('HOST_FTP_FNS'),
            'PORT': os.environ.get('PORT_FTP_FNS'),
            'TIMEOUT': self.timeout,
        }


class AirflowFtpConfig(ConfigBase):
    """
        Параметры подключения к FTP клиенту для работы в среде Airflow.
        Получает данные из переменных окружения в среде Airflow через указание ее имени "config_name".
        Для формирования конфига необходимо передать "config_name" (определенному в "Connections").
    """

    def __init__(self, config_name: str, timeout: int = 30):
        self.config_name = config_name
        self.timeout = timeout

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к FTP.
        """

        conf_json = BaseHook.get_connection(self.config_name)

        return {  # todo: Добавить в Эйрфлоу коннектор, уточнить поля.
            "LOGIN": conf_json.login,
            "PASSWORD": conf_json.password,
            "HOST": conf_json.host,
            "PORT": conf_json.port,
            'TIMEOUT': self.timeout,
        }
