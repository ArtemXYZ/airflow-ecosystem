"""
    Конфигурации подключений к Minio для работы в среде Airflow и вне.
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
    print('Неудачный импорт "BaseHook" - скрипт запущен вне "Airflow".')

from src.config_interface.config_base import ConfigBase

load_dotenv(find_dotenv())  # Загружаем переменную окружения


# ======================================================================================================================
class OutsideConfigMinIO(ConfigBase):
    """
        Параметры подключения к Minio для работы вне Airflow.
    """

    def __init__(self, bucket_name: str) -> None:
        self.bucket_name = bucket_name

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к Rabbitmq.
        """

        return {
            'MINIO_ACCESS_ID': os.environ.get('MINIO_ACCESS_ID'),
            'MINIO_ACCESS_KEY': os.environ.get('MINIO_ACCESS_KEY'),
            'MINIO_HOST': os.environ.get('MINIO_HOST'),
            # 'MINIO_BUCKET_NAME': os.environ.get('MINIO_BUCKET_NAME'),
            'MINIO_RESOURCE_NAME': os.environ.get('MINIO_RESOURCE_NAME'),
            'MINIO_BUCKET_NAME': self.bucket_name,
        }


class AirflowConfigMinIO(ConfigBase):
    """
        Параметры подключения к MinIO для работы в среде Airflow.
    """

    def __init__(self, bucket_name: str) -> None:
        self.bucket_name = bucket_name

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к 'MINIO'.
        """

        # Получает конфиг подключения к 'MINIO':
        minio_conf_json = BaseHook.get_connection('MINIO_CONFIG')

        # Автоматически преобразует JSON в dict (получаем доп параметры из экстра):
        minio_conf_dict: dict = minio_conf_json.extra_dejson

        # ------------------------ Переопределяем выходной конфиг:
        minio_conf_dict['MINIO_ACCESS_ID'] = minio_conf_json.login
        minio_conf_dict['MINIO_ACCESS_KEY'] = minio_conf_json.password
        minio_conf_dict['MINIO_HOST'] = minio_conf_dict.get('host')
        minio_conf_dict['MINIO_BUCKET_NAME'] = self.bucket_name
        minio_conf_dict['MINIO_RESOURCE_NAME'] = minio_conf_dict.get('resource_name')  # s3.

        return minio_conf_dict

# ======================================================================================================================
