"""
    Модуль создания подключения к MinIOM.
"""

# ---------------------------- Базовые:
# ---------------------------- Сторонние:
import boto3

# ---------------------------- Локальные:
from src.connections_interface.connection_base import ConnectionBase


# ======================================================================================================================
# todo Устаревшее. Оставлено для совместимости. Удалить после рефакторинга всех устаревших взаимосвязей.
class EngineMinIO:
    """
       Коннектор для S3 \ MinIOM.
       В Airflow конфиг хранится в Connection: "MINIO_CONFIG".
    """

    def __init__(self, access_id, access_key, host_minio, resource_name='s3'):
        self.access_id = access_id
        self.access_key = access_key
        self.host_minio = host_minio
        self.resource_name = resource_name

    @property
    def get_engine(self):
        """
            Получаем объект подключения.
        """

        return boto3.resource(
            self.resource_name,
            aws_access_key_id=self.access_id,
            aws_secret_access_key=self.access_key,
            endpoint_url=self.host_minio
        )


# todo Устаревшее. Оставлено для совместимости. Удалить после рефакторинга всех устаревших взаимосвязей.
class EngineMinioMaker:  # Используется в ННП.
    """
        Универсальный конструктор подключений к S3 \ MinIOM, реализация которого позволяет обеспечить совместимость
        при работе как в среде Airflow, так и вне ее.

        Совместим с дочерними классами унаследованными с шаблона "ConfigBase" (единый интерфейс во всех инструментах).
    """

    def __init__(self, config: dict):
        #
        # self.config: dict = config.get_config()
        self.config: dict = config
        #
        self.access_id = self.config['MINIO_ACCESS_ID']  # login
        self.access_key = self.config['MINIO_ACCESS_KEY']  # password
        self.host_minio = self.config['MINIO_HOST']
        self.bucket_name = self.config['MINIO_BUCKET_NAME']
        self.resource_name = self.config['MINIO_RESOURCE_NAME']

    @property
    def get_engine(self):
        """
            Получаем объект подключения.
        """

        return boto3.resource(
            self.resource_name,
            aws_access_key_id=self.access_id,
            aws_secret_access_key=self.access_key,
            endpoint_url=self.host_minio
        )


class MinioConnection(ConnectionBase):
    """
        # MinioClient, MinioConnection
        Универсальный конструктор подключений к S3 \ MinIOM, реализация которого позволяет обеспечить совместимость
        при работе как в среде Airflow, так и вне ее.
        Совместим с дочерними классами унаследованными с шаблона "ConfigBase" (единый интерфейс во всех инструментах).

        Что делает этот класс?
            Создаёт и конфигурирует клиент для работы с S3/MinIO на основе переданных параметров.
            Возвращается объект boto3.resource, который представляет собой клиент для работы с S3/MinIO API.
            Но для понимания назван "MinioConnection", т.к. класс предназначен для установки соединения.
    """

    def get_connect(self):
        """
            Получаем объект подключения.
        """

        return boto3.resource(
            self.config['MINIO_RESOURCE_NAME'],
            aws_access_key_id=self.config['MINIO_ACCESS_ID'],  # login
            aws_secret_access_key=self.config['MINIO_ACCESS_KEY'],  # password
            endpoint_url=self.config['MINIO_HOST']
        )
