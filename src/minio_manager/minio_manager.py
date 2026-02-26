"""
    Модуль содержит класс, обеспечивающий извлечение данных из хранилища MinIO в различных форматах
    и различной логикой их содержания.

    MinIO — это высокопроизводительное объектное хранилище с открытым исходным кодом, которое:
    Совместимо с Amazon S3 API (можно использовать те же инструменты, например boto3).
    Работает как самостоятельный сервер (можно развернуть на своих серверах, в Kubernetes или даже локально).
    Подходит для локального использования, облачных развёртываний и edge-устройств S3 \ MinIOM.
"""

# ---------------------------- Базовые:
import re
import io
import os

# ---------------------------- Сторонние:
import boto3
# import botocore
import pendulum
import mimetypes


# ---------------------------- Локальные:
# ======================================================================================================================
class MinIOManager:
    """
        Класс-менеджер по работе с MinIO, обеспечивающий извлечение данных из хранилища MinIO в различных форматах
        и различной логикой их содержания.
    """

    def __init__(self, minio_connection: boto3.client):

        # Подключение к s3 хранилищу (МИНИО):
        self.minio_connection = minio_connection

        # # Подключение к Постгресс БД DS_PROJECT:
        # self.sql_executer = SQLExecuter(ENGINE_DS_PROJECT)

    def get_file_container(self, bucket_name: str, file_name: str):
        """
            Метод получения объекта.

            :param bucket_name: Имя бакета.
            :param file_name: Имя файла.
            :return: Объект файла.
        """

        return self.minio_connection.Object(bucket_name, file_name)

    @staticmethod
    def get_file_tags(file_container, bucket_name: str, file_name: str) -> list | None:
        """
            Метод получения тегов файла из MinIO.

            :param file_container: Объект файла.
            :param bucket_name: Имя бакета.
            :param file_name: Имя файла.
            :return: Список тегов или None.
        """

        try:

            # Получаем теги объекта
            tags_dict = file_container.meta.client.get_object_tagging(
                Bucket=bucket_name,
                Key=file_name
            )
            return tags_dict.get('TagSet', None)

        except Exception as errors:
            raise Exception(f'🆘 Неожиданная ошибка при получении метаданных файла из МИНИО: {errors}')

    @staticmethod
    def get_received_date(file_container, tz="Europe/Moscow") -> pendulum.DateTime:
        """
            Возвращает дату загрузки объекта в местном времени.
            :param tz: По умолчанию часовой пояс - "Europe/Moscow".
            :param file_container: Объект файла.
            :return: Дата в указанном часовом поясе.
        """

        # Возвращает дату и время с учётом часового пояса.
        # last_modified всегда возвращает datetime объект
        return pendulum.instance(file_container.last_modified).in_tz(tz)

    @staticmethod
    def get_file_metadata(file_container) -> dict:
        """
            Извлекает метаданные объекта из МИНИО.

            :param file_container: Объект файла.
            :return: Возвращает метаданные объекта из МИНИО.
        """

        try:

            return file_container.metadata

        except file_container.meta.client.exceptions.ClientError as e:
            if e.response['Error']['Code'] == '404':
                raise ValueError(f'🆘 Файл не найден на сервере по указанному имени в "file_container": {e}')

    @staticmethod
    def check_file_exists(file_container) -> bool:  # bucket_name: str, file_name: str
        """
            Проверяет существование файла в MinIO.

            :param file_container: Объект файла.
            :return: True если файл существует, иначе False.
        """

        try:
            # Пытаемся загрузить метаданные объекта
            file_container.load()
            return True

        except file_container.meta.client.exceptions.ClientError as e:
            if e.response['Error']['Code'] == '404':
                return False

    @staticmethod
    def get_bytefile_from_minio(file_container) -> bytes:  #
        """
             Метод получения файла в -> bytes из облачного хранилища MinIO.

            :param file_container: Объект файла.
            :return: Содержимое файла.
        """

        try:

            # ---------------------------- Получение файла:
            response = file_container.get()

            # Возвращает bytes:
            file_content = response['Body'].read()

            # Вариант на дату изменения файла return response['Body'].read(), response['LastModified']

            # # ---------------------------- Получение тегов файла:
            # file_tags = self._get_file_tags(file_container=container, bucket_name=bucket_name, file_name=file_name)

            return file_content

        except Exception as errors:
            raise Exception(f'🆘 Ошибка при получении файла из МИНИО: {errors}')

    @staticmethod
    def _extractfile_extensions(file) -> tuple[str, ...]:
        """
            Возвращает кортеж расширений.

            Процесс обработки:
                1. Модуль os.path.splitext() разделяет путь к файлу на кортеж из двух элементов:
                os.path.splitext("Document.REPORT.pdf")  # возвращает ('Document.REPORT', '.pdf').
                2. Мы берем второй элемент кортежа (с индексом 1) - то есть само расширение.
                3. Применяем срез строки [1:] к строке .pdf (забираем расширение без точки).

            Справочно:
                * Метод os.path.splitext() возвращает кортеж (root, ext), где ext уже включает точку.
                * Если есть файл без расширения - вернёт пустую строку.
        """

        return os.path.splitext(file)[1][1:].lower()

    @staticmethod
    def _check_file_extensions(file_extensions: list) -> None:
        """
            Валидация аргумента - допустимые расширения.
        """

        # if any('.' in ext for ext in file_extensions):
        #     raise ValueError(
        #         f'Расширения файлов не должны содержать точку. '
        #         f'Получено: {file_extensions}. '
        #         f'Используйте формат: "pdf", "jpg", "txt"'
        #     )

        invalid_extensions = [ext for ext in file_extensions if '.' in ext]

        if invalid_extensions:
            raise ValueError(
                f'Расширения файлов не должны содержать точку. '
                f'Получено: {file_extensions}. '
                f"Используйте формат: ['xls', 'xlsm', 'pdf', 'jpg', 'txt', ...]"
            )

    def get_all_file_names_from_bucket(self, bucket_name: str, file_extensions: list) -> list:
        """
            Получаем имена всех файлов появившихся в хранилище указанном бакете.
            :param bucket_name: Имя бакета (директории хранения).
            :param file_extensions: Список расширений искомых файлов.
            :return: Список всех файлов в бакете.
        """

        # Валидация:
        self._check_file_extensions(file_extensions)
        # file_extensions = [ex.replace('.', '') for ex in file_extensions] Альтернатива.

        # Инициализация подключения к бакету:
        bucket = self.minio_connection.Bucket(bucket_name)

        return [
            obj.key for obj in bucket.objects.all()
            if (self._extractfile_extensions(file=obj.key)) in file_extensions
        ]

    def get_new_file_names(
            self,
            # form_id: str,
            bucket_name: str,
            file_extension: list[str],
            old_file_names: list[str],
    ) -> list[str]:
        """
            Получаем имена новых файлов появившихся в хранилище указанном бакете (вычислив разницу старых и новых).
            :param old_file_names:
            :param bucket_name: Имя бакета (директории хранения).
            :param file_extension: Расширение искомых файлов.
        """

        # # Получаем список уже имеющихся файлов (список их имен, занесенных в бд):
        # old_file_names = self.get_old_files_id_received_forms(form_id_value=form_id)

        all_mino_files = self.get_all_file_names_from_bucket(bucket_name, file_extension)
        new_files = list(set(all_mino_files).difference(old_file_names))

        return new_files

    def upload_file(
            self,
            bucket_name: str,
            file_name: str,
            byte_file: bytes,
            metadata: dict[str, str] = None,
            tag: str = None
    ) -> None:

        # Автоопределение Content-Type:
        content_type = mimetypes.guess_type(file_name)[0] or "application/octet-stream"

        # Формирование полезной нагрузки для метода put (для вставки объекта в МИНИО):
        payload = {'Bucket': bucket_name, 'Key': file_name, 'Body': byte_file, 'ContentType': content_type}

        if metadata:
            payload['Metadata'] = metadata

        if tag:
            payload['Tagging'] = tag

        try:

            # self.minio_connection.meta.client.put_object(**payload)
            self.minio_connection.meta.client.put_object(**payload)

        except Exception as errors:
            raise Exception(f'🆘 Неожиданная ошибка при загрузке файла в МИНИО: {errors}')
            