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
import warnings
# from openpyxl.cell import Cell

# ---------------------------- Локальные:
from src.validators.validator import Validator
from src.xl_converter.old_converter import XlConverter  # old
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

    def __init__(self, xl_bytes: bytes, filename: str):

        # Инструмент валидации:
        self.valid: Validator = Validator()

        # Валидация:
        self.valid.validator(xl_bytes, bytes)

        # Первичный контейнер файла в байтах:
        self.xl_bytes = xl_bytes

        self.filename = filename

        # # Кеш файла в BytesIO (основной контейнер):
        # self.xl_bytes_io_container = self.load_xl_bytes_io_container()

        # Конвертор старого формата ".xls" в ".xlsx".
        self.xl_converter = XlConverter()

    def _determine_xl_format(self) -> bool:
        """
            Определитель старого формата Excel.

            Основная библиотека openpyxl читает все эксель расширения кроме .xls.

            * Для обработки .xls (старый формат Excel) нужно использовать движок pyxlsb
              (или xlrd (версию < 2.0 для поддержки .xls,в новых версиях xlrd удалил поддержку .xls)

            :return True, если определил, что файл старого формата.
        """

        # # 1. Определяем расширение файла:
        # if self.filename.lower().endswith('.xls'):
        #     raise LegacyExcelFormatError(
        #         f"🆘 Ошибка чтения Excel-файла [{self.filename}], "
        #         f"причина: [старый неподдерживаемый 'openpyxl' формат: '*.xls'.]"
        #     )

        return self.filename.lower().endswith('.xls')  # xlsm?

    def _get_engine_type(self):
        """

            Для обработки .xls (старый формат Excel) нужно использовать движок pyxlsb
            (или xlrd (версию < 2.0 для поддержки .xls,в новых версиях xlrd удалил поддержку .xls)
            :return:
        """

        # # 3. Выбор движка в зависимости от расширения
        # engine = 'pyxlsb' if filename.lower().endswith('.xls') else 'openpyxl'
        # # print(f"Чтение файла {file_name} через движок {engine}")
        pass

    # def load_xl_bytes_io_container(self):
    #     """
    #         Контейнер файла в файлоподобный объект.
    #         Необходим для работы при конвертации и загрузке в другие форматы файлов.
    #         :return: Файлоподобный объект.
    #     """
    #
    #     if len(self.xl_bytes) == 0:
    #         raise ValueError("Ошибка создания листа Excel из байтового файла: [файл пуст]!")
    #
    #     try:
    #
    #         # Создаем файлоподобный объект из байтов:
    #         return BytesIO(self.xl_bytes)
    #
    #     except Exception as e:
    #         raise Exception(f"Ошибка при конвертации байтового Excel-листа в файлоподобный объект (BytesIO): [{e}]")

    def get_xl_sheet(self) -> Worksheet:
        """
            Получает лист из BytesIO Excel-файла, возвращает объект листа openpyxl.
        """

        if len(self.xl_bytes) == 0:
            raise ValueError(
                f"🆘 Ошибка создания листа Excel из байтового файла: [{self.filename}], значение: [файл пуст]!"
            )

        if self._determine_xl_format():

            print(
                f'\n'
                f'    ➕ Фйл в старом формате (xls). Выполняется конвертирование в xlsx:'
            )

            # Форматирование
            wb = self.xl_converter.convert_xls_to_xlsx(byte_file_xl=self.xl_bytes, rtype_mode='workbook')

            print(
                f'\n'
                f'    ➕ Конвертирование в xlsx завершено!'
            )

            # Сохраняем Workbook в байты и пересохраняем результат в промежуточный контейнер для последующей обработки:
            self.xl_bytes = self.xl_converter.convert_xl_workbook_to_byte(file_xl=wb)

            return wb.active

        else:
            # Пересохраняем отформатированный файл

            try:

                # Создаем файлоподобный объект из байтов:
                with BytesIO(self.xl_bytes) as xl_file:

                    wb = load_workbook(filename=xl_file, data_only=True)
                    sheet = wb.active

                return sheet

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

    def get_xl_df(
            self,
            # todo  Добавить параметр для обрезки DataFrame
            header=None,
            use_cols=None,
            n_rows=None
    ) -> DataFrame:  # filename: str,
        """
            Получаем DataFrame из файла.
        """
        try:

            # Создаем файлоподобный объект из байтов:
            with BytesIO(self.xl_bytes) as xl_file:

                # Получаем DataFrame из файла:
                df_result = pd.read_excel(
                    xl_file,
                    parse_dates=True,  # ?
                    usecols=use_cols,
                    nrows=n_rows,
                    header=header,
                    engine='openpyxl'  # 'openpyxl' engine
                )

                return df_result

        except Exception as errors:
            raise Exception(
                f"❌ Ошибка при загрузке файлоподобного объекта (BytesIO) в DataFrame (pandas) : [{errors}]"
            )
