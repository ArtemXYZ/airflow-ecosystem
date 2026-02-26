"""
    Модуль конвертации файла эксель в различные целевые форматы.
"""

# ---------------------------- Базовые:
from io import BytesIO
import os
import zipfile

# ---------------------------- Сторонние:
import pandas as pd
from pandas import DataFrame
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.workbook.workbook import Workbook
import warnings

# ---------------------------- Локальные:
from src.validators.validator import Validator
from src.xl_converter.converter import XlConverterCore
from src.universal_excel_parser.custom_errors import AccessErrorToSheet

# Отключаем предупреждения openpyxl о колонтитулах
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl.worksheet.header_footer")
# Отключаем предупреждения DrawingML
warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")


# ======================================================================================================================
class ExcelFileConverter:
    """
        Инструмент конвертации файла эксель в различные целевые форматы.
        Использует кеширование файлоподобный объект для экономии ресурса при конвертации.
        Поддерживается конвертация в Worksheet (openpyxl), DataFrame (pandas) и другие:
    """

    OLD_XL_FORMATS: tuple = ('xls',)
    XLSB_FORMAT: tuple = ('xlsb',)
    MSG_LOG_COVERT_SUCCESS = (
        f'\n'
        f'    ➕ Конвертирование в xlsx завершено!'
    )

    def __init__(
            self,
            xl_bytes: bytes,
            filename: str,
    ):

        # ---------------------------------- Основные атрибуты:
        self.filename = filename
        self.xl_bytes = xl_bytes  # Первичный контейнер файла в байтах:

        # ---------------------------------- Служебные:
        Validator().validator(xl_bytes, bytes)
        # Проверка на пустоту перед началом работы:
        self._check_is_null()
        # Определение принадлежности файла к формату эксель:
        self._is_old_xl_format: bool = self._determine_xl_format(self.OLD_XL_FORMATS)
        self._is_xlsb_format: bool = self._determine_xl_format(self.XLSB_FORMAT)
        self.xl_converter = XlConverterCore(byte_file_xl=self.xl_bytes)
        self.xl_wb: Workbook | None = None

    def _check_is_null(self) -> None:
        """
            Проверка на пустоту Bytes-файла.
        """

        if len(self.xl_bytes) == 0:
            raise ValueError(
                f"🆘 Ошибка создания листа Excel из байтового файла: [{self.filename}], значение: [файл пуст]!"
            )

    def _determine_xl_format(self, endswith: tuple) -> bool:  # , endswith: tuple = ('.xls', 'xlsb')
        """
            Определитель формата файла Excel.

            :param endswith: Набор окончаний строки для проверки.
            :return True, если определил, что файл указанного в аргументе "endswith" формата.
        """

        return self.filename.lower().endswith(endswith)

    def _convert_xls_to_xlsx(self) -> Workbook:
        """
            Процесс конвертации старого формата файла эксель в современный:'xls' в xlsx.

            Порядок обработки:

                1. Конвертация в _xlsx.
                2. Сохранение xlsx в промежуточный контейнер для дальнейшей работы.
        """

        print(
            f'\n'
            f'    ➕ Фйл в устаревшем формате [имеет принадлежность к расширениям: {self.OLD_XL_FORMATS})].\n'
            f'    ➖ Выполняется конвертирование в xlsx:'
        )

        self.xl_wb = self.xl_converter.convert_xls_to_xlsx(rtype_mode='workbook')
        print(self.MSG_LOG_COVERT_SUCCESS)

        return self.xl_wb

    def _convert_xlsb_to_xlsx(self) -> Workbook:
        """
            Процесс конвертации бинарного формата файла эксель в современный:'xlsb' в xlsx.

            Порядок обработки:

                1. Конвертация в _xlsx.
                . Сохранение xlsx в промежуточный контейнер для дальнейшей работы.
        """

        print(
            f'\n'
            f'    ➕ Фйл в бинарном формате [имеет принадлежность к расширению: {self.XLSB_FORMAT}].\n'
            f'    ➖ Выполняется конвертирование в xlsx:'
        )

        self.xl_wb = self.xl_converter.convert_xlsb_to_xlsx()
        print(self.MSG_LOG_COVERT_SUCCESS)

        return self.xl_wb

    def _get_xlsx_workbook_core(self) -> Workbook:
        """
            Создаем файлоподобный объект из байтов.
        """

        with BytesIO(self.xl_bytes) as xl_file:
            return load_workbook(filename=xl_file, data_only=True)

    def _get_xlsx_workbook(self) -> Workbook:
        """
            Создаем файлоподобный объект из байтов.
        """

        try:

            return self._get_xlsx_workbook_core()

        except zipfile.BadZipFile as e:
            raise AccessErrorToSheet(
                f"❌ Ошибка доступа к данным в файле: лист защищен паролем. Подробности: "
                f"ошибка при открытии Excel-файла (листа) в Openpyxl: ,  "
                f"файл: [{self.filename}], оригинальное значение ошибки: [{e}]"
            )

        except Exception as e:
            # Пропускаем, если это уже AccessErrorToSheet:
            if not isinstance(e, AccessErrorToSheet):
                raise Exception(
                    f"❌ Ошибка конвертации Excel-файла (листа) из байтов (файлоподобного объекта (BytesIO)) "
                    f"в Worksheet (Openpyxl), "
                    f"файл: [{self.filename}], оригинальное значение ошибки: [{e}]"
                )

    def get_xl_workbook(self) -> Workbook:
        """
            Получает лист из BytesIO Excel-файла, возвращает объект листа openpyxl.
        """

        if self._is_old_xl_format:
            return self._convert_xls_to_xlsx()

        elif self._is_xlsb_format:
            return self._convert_xlsb_to_xlsx()

        else:
            return self._get_xlsx_workbook()

    # todo: Рефакторить!  sheet = wb.active
    @staticmethod
    def loud_xl_sheet_from_file(path_filename: str) -> Worksheet:
        """
             Загрузка из файла.
            :param path_filename:
            :return:
        """

        wb = load_workbook(path_filename, data_only=True)
        sheet = wb.active
        return sheet

    @staticmethod
    def loud_xl_sheet_from_file_to_byte(path_filename: str) -> bytes:
        """
             Загрузка из файла в байтах.
            :param path_filename:
            :return:
        """

        if not os.path.exists(path_filename):
            raise FileNotFoundError(f"Файл {path_filename} не найден!")

        # if not path_filename.lower().endswith((".xlsx", ".xls")):
        #     raise ValueError("Файл должен быть в формате .xlsx или .xls!")

        with open(path_filename, "rb") as file:
            return file.read()
