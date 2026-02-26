"""
    Модуль содержит кастомные инструменты для работы с архивами с расширением [*.zip].
"""

# ---------------------------- Базовые:
import os
import zipfile
import io


#  ---------------------------- Сторонние:
# ---------------------------- Локальные:


# ======================================================================================================================
class ByteZipHandler:
    """
        Инструмент обработки zip-архивов в байтовом представлении.
        :param file_extensions: Разрешенные к обработке расширения файлов в архиве.
        :param bytefile: Файл в байтах.
    """

    def __init__(self, bytefile: bytes, file_extensions: list | None = None, display=False):
        self.display = display
        self.file_extensions = file_extensions
        self._orig_zip_bytefile = bytefile
        self.io_zip_bytefile = io.BytesIO(self._orig_zip_bytefile)

    @property
    def is_zipfile(self) -> bool:
        """
            Проверка на принадлежность файла к ZIP архиву.

            _check_is_zipfile old name.

            Примечание:
                сделано как свойство (метод) для возможности последующего расширения (метод библиотеки не дает 100%
                результат определения, это возможно только через попытку открытия и перехват ошибки).


            Важно помнить, что is_zipfile() проверяет только "магическое число" (первые байты файла),
            а не полную структуру архива. Это быстрая, но не абсолютно надежная проверка:

            Что это значит на практике: файл может успешно пройти проверку, но при попытке открытия или извлечения
            файлов вызвать исключение BadZipFile из-за внутренних повреждений.

            Надежная альтернатива: лучший способ убедиться, что архив валиден — это попытаться открыть его в блоке
            try/except, как показано в "Способе 2" выше. Это даст гарантию, что архив не только выглядит как ZIP,
            но и может быть прочитана.
        """

        return zipfile.is_zipfile(self.io_zip_bytefile)

    def _filtered_files(self, file_list: list, ) -> list:
        """
            Список файлов в директории.
            :param file_list: Список всех файлов (в директории).
            :return: Отфильтрованный список всех файлов.
        """

        if self.file_extensions is not None and not isinstance(self.file_extensions, list):
            raise TypeError('❌ "file_extensions" должен быть списком')  # todo Добавить кастомную ошибку!

        # Приводим расширения к нижнему регистру для сравнения
        extensions_lower = [ext.lower().lstrip('.') for ext in self.file_extensions]

        return [
            file for file in file_list
            if os.path.splitext(file)[1].lower().lstrip('.') in extensions_lower
        ]

    def _get_all_file_names(self) -> list:
        """
            Получение полного списка файлов в архиве.
        """

        with zipfile.ZipFile(self.io_zip_bytefile, 'r') as zip_ref:
            return zip_ref.namelist()

    def get_file_names(self) -> list:
        """
            Получение отфильтрованного списка файлов в архиве.
        """

        all_file_names = self._get_all_file_names()

        return all_file_names if self.file_extensions is None else self._filtered_files(all_file_names)

    def get_files(self) -> list[tuple[bytes, str, int]]:
        """
            Получить список файлов из архива.

            # Получаем метаинформацию
            file_info = zip_ref.getinfo(file_name)

            metadata = {
                'original_size': file_info.file_size,          # Размер до сжатия
                'compressed_size': file_info.compress_size,    # Размер после сжатия
                'compression_type': file_info.compress_type,   # Тип сжатия (0=без, 8=DEFLATE)
                'compress_level': getattr(file_info, 'compress_level', None),  # Уровень сжатия (1-9)
                'modified': file_info.date_time,               # Время модификации (год,мес,день,час,мин,сек)
                'crc': file_info.CRC,                         # Контрольная сумма CRC-32
                'comment': file_info.comment,                 # Комментарий к файлу
                'is_dir': file_name.endswith('/'),            # Является ли директорией
                'extract_version': file_info.extract_version, # Версия для извлечения
                'create_version': file_info.create_version,   # Версия создания
                'flag_bits': file_info.flag_bits,             # Флаги
                'internal_attr': file_info.internal_attr,     # Внутренние атрибуты
                'external_attr': file_info.external_attr,     # Внешние атрибуты (права доступа)
                'header_offset': file_info.header_offset,     # Смещение заголовка в архиве
            }
        """

        extracted_files = []

        with zipfile.ZipFile(self.io_zip_bytefile, 'r') as zip_ref:
            file_names_to_extract = self.get_file_names()

            for file_name in file_names_to_extract:
                if self.display:
                    print(f'Начало извлечения вложений в zip файле: [{file_name}]...')

                # Читаем файл напрямую в байты
                file_bytes = zip_ref.read(file_name)

                # Получаем метаинформацию о размере файла:
                original_file_size: int = zip_ref.getinfo(file_name).file_size

                #
                extracted_files.append((file_bytes, file_name, original_file_size))

        return extracted_files

# class ZipMultiTool:
#     """
#         pass
#     """
#
#     def __init__(self):
#         pass
