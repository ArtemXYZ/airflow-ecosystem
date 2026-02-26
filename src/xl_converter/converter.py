"""
    Модуль основан на библиотеке xls2xlsx==0.2.0. Это инструмент для конвертации файлов Excel
    из старого формата .xls (Excel 97-2003) и других в современный .xlsx,
    а также для преобразования веб-страниц (.htm, .html, .mht) с таблицами в формат .xlsx.
"""

# ---------------------------- Базовые:
import io

# ---------------------------- Сторонние:
from xls2xlsx import XLS2XLSX
from openpyxl.workbook import Workbook
from pyxlsb import open_workbook

# ---------------------------- Локальные:
from src.xl_converter.custom_errors import *


# ======================================================================================================================
class XlConverterCore:
    """
        Класс содержит методы для конвертации файлов в различные форматы, в том числе с поддержкой устаревших.

        :param byte_file_xl: Файл в байтах.
    """

    def __init__(self, byte_file_xl: bytes):
        self.byte_file_xl = byte_file_xl

    @staticmethod
    def convert_xl_workbook_to_byte(file_xl: Workbook) -> bytes:
        """
            Сохраняем Workbook в байты
            :param file_xl:
            :return:
        """

        output = io.BytesIO()
        file_xl.save(output)

        return output.getvalue()

    def convert_xls_to_xlsx(self, rtype_mode: str = 'bytes') -> bytes | Workbook:  # , byte_file_xl: bytes
        """
            Конвертор старого формата ".xls" в ".xlsx".

            Примечание:
                * xls2xlsx может возвращать только openpyxl.Workbook", по этому приходится вводить доп обработку
                для получения файла в байтах.
                *  принимать может только BytesIO файл, по этому осуществляется конвертация.

            :param rtype_mode: 'workbook' \ 'bytes'

            :return Файл в байтах (сконвертированный).
        """
        # todo рассмотреть вариант с разделением функционала (убрать флаг)
        # Создаем временный файловый объект в памяти из байтов
        with io.BytesIO(self.byte_file_xl) as temp_file:

            try:
                # Конвертируем .xls в .xlsx (в памяти)
                old_xl = XLS2XLSX(temp_file)

                # Получаем объект "openpyxl.Workbook"
                xlsx_workbook = old_xl.to_xlsx()

            except Exception as e:
                raise UnexpectedConvertLegacyFileExcelError(
                    f'🆘 Ошибка конвертации файла в формате ".xls" в ".xlsx", значение ошибки: [{e}]'
                )

            if rtype_mode == 'bytes':
                # Сохраняем Workbook в байты
                return self.convert_xl_workbook_to_byte(file_xl=xlsx_workbook)

            elif rtype_mode == 'workbook':
                return xlsx_workbook

            else:
                raise ValueError(
                    f'❌ Ошибка, недопустимое значение "rtype_mode" (выбор возвращаемого типа данных файла)! '
                    f'Значение: {rtype_mode}'
                )

    def _convert_xlsb_to_xlsx(self) -> Workbook:
        """
            Конвертация (перегонка) из ".xlsb" в ".xlsx".

            Процесс обработки:

                1. Создаем временный файловый объект в памяти из байтов.
                2. Выполняем конвертацию

            :return Файл  в ".xlsx".
        """

        with io.BytesIO(self.byte_file_xl) as temp_file:
            # Создаем новый Workbook

            wb = Workbook()
            wb.remove(wb.active)  # Удаляем дефолтный лист

            # Открываем xlsb файл
            with open_workbook(temp_file) as xlsb_wb:
                # Обрабатываем каждый лист
                for sheet_name in xlsb_wb.sheets:
                    # Читаем данные листа построчно
                    with xlsb_wb.get_sheet(sheet_name) as sheet:
                        # Создаем лист в новом Workbook
                        ws = wb.create_sheet(title=sheet_name)

                        # Записываем данные напрямую, без промежуточного списка
                        for row_idx, row in enumerate(sheet.rows(), 1):
                            for col_idx, cell in enumerate(row, 1):
                                ws.cell(row=row_idx, column=col_idx, value=cell.v)

        return wb

    def convert_xlsb_to_xlsx(self) -> Workbook:
        """
            Перехват ошибок для метода self._convert_xlsb_to_xlsx().
        """

        try:
            return self._convert_xlsb_to_xlsx()
        except Exception as e:
            raise UnexpectedConvertLegacyFileExcelError(
                f'🆘 Ошибка конвертации файла в формате ".xlsb" в ".xlsx", значение ошибки: [{e}]'
            )
