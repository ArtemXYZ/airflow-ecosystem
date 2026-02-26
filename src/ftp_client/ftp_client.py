"""
    Модуль содержит FTP клиент.
"""
import os
# ---------------------------- Базовые:
from io import BytesIO

# ---------------------------- Сторонние:
from ftplib import error_perm

from src.ftp_client.custom_errors import *
# ---------------------------- Локальные:
from src.ftp_client.ftp_connections import FtpTlsConnection, FtpConnection
from src.connections_interface.connection_base import ConnectionBase


# ======================================================================================================================
class FtpClient:
    """
        Клиент для работы с FTP.
    """

    def __init__(
            self,
            conn,  # : ConnectionBase
            display=False
    ):
        self.conn = conn.get_connect()
        self.display = display
        # self.base_dir = base_dir  # Каталог \ папка \ директория.

    def downloaded_bytefile(self, path_file: str, callback: callable = None) -> bytes:
        """
            Скачивание файла с сервера.
            По умолчанию файл сохраняется в байты, но имеется возможность переопределить callback.

            # '/path/to/remote/file.csv'
            bytefile = ftp_client.downloaded_bytefile(path_file=r'/uok007/uok007_2025-06-20_21-06-2025.zip')
            if bytefile:
                print('Буфер  не пустой!')

        """

        try:
            buffer = BytesIO()

            self.conn.retrbinary(
                cmd=f'RETR {path_file}',
                callback=callback if callback else buffer.write,
            )

            return buffer.getvalue()
        except Exception as e:
            raise SaveFileInDirError(f"❌ Ошибка загрузки файла в [{path_file}]. Причины: [{e}]")

    def downloaded_bytefiles(self, path_file_list: list, callback: callable = None) -> list[bytes]:
        """
            Скачивание файлов с сервера.
        """

        return [self.downloaded_bytefile(path_file=path_file, callback=callback) for path_file in path_file_list]

    def _get_files_in_directory(self, path: str) -> list:
        """
            Список файлов в директории.
            :param path: Путь к директории хранения.
            :return: Список всех файлов в директории.
        """

        try:
            return self.conn.nlst(path)
        except error_perm as e:
            raise GetFilesInDirError(f"❌ Не могу получить список файлов в {path}: {e}")

    @staticmethod
    def _filtered_files(file_list: list, file_extensions: list) -> list:
        """
            Список файлов в директории.
            :param file_list: Список всех файлов (в директории).
            :return: Отфильтрованный список всех файлов.
        """

        if file_extensions is not None and not isinstance(file_extensions, list):
            raise TypeError('❌ "file_extensions" должен быть списком')

        # Приводим расширения к нижнему регистру для сравнения
        extensions_lower = [ext.lower().lstrip('.') for ext in file_extensions]

        return [
            file for file in file_list
            if os.path.splitext(file)[1].lower().lstrip('.') in extensions_lower
        ]

    def get_files_in_directory(self, path: str, file_extensions: list = None) -> list:
        """
            Список файлов в директории.
            :param path: Путь к директории хранения.
            :param file_extensions: Список расширений искомых файлов.
            :return: Список всех файлов в директории.
        """

        all_files = self._get_files_in_directory(path)

        return all_files if file_extensions is None else self._filtered_files(all_files, file_extensions)

    # Остальные методы в порядке расширения класса при необходимости.
