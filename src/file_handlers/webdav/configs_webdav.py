"""
    Конфигурации подключений к WebDAV для работы в среде Airflow и вне.
    Выполнено в едином интерфейсе для обеспечения совместимости.
"""

import os
from dotenv import find_dotenv, load_dotenv

# ---------------------------- Airflow
try:
    from airflow.hooks.base import BaseHook
except ImportError:
    # Совместимость. Для работы вне Airflow.
    from src.airflow.fakes.fake_classes import BaseHook
    print(
        'Неудачный импорт "BaseHook" при инициализации "config_webdav" - скрипт запущен вне "Airflow", загружен фейк'
    )

from src.config_interface.config_base import ConfigBase

load_dotenv(find_dotenv())  # Загружаем переменную окружения


# ======================================================================================================================
class OutsideConfigWebDAV(ConfigBase):
    """
        Параметры подключения к WebDAV для работы вне Airflow.
    """

    def __init__(self) -> None:
        pass

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к Rabbitmq.
        """

        return {
            'LOGIN': os.environ.get('WEBDAV_LOGIN'),
            'PASSWORD': os.environ.get('WEBDAV_PASSWORD'),
            'HOST': os.environ.get('WEBDAV_HOST'),
            'SCHEMA': os.environ.get('WEBDAV_SCHEMA'),
        }


class AirflowConfigWebDAV(ConfigBase):
    """
        Параметры подключения к MinIO для работы в среде Airflow.
    """

    def __init__(self, connection_id: str = 'WEBDAV_CONFIG') -> None:
        self.connection_id = connection_id

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к 'MINIO'.
        """

        config: dict = {}

        # Получает конфиг подключения из Airflow:
        conf_json = BaseHook.get_connection(self.connection_id)

        # ------------------------ Переопределяем выходной конфиг:
        config['LOGIN'] = conf_json.login
        config['PASSWORD'] = conf_json.password
        config['HOST'] = conf_json.host
        config['SCHEMA'] = conf_json.schema

        return config

# ======================================================================================================================
# todo: Сделать переходник и в даге грузить уже только 1 объект.
