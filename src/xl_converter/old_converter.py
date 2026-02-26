"""
    Модуль основан на библиотеке xls2xlsx==0.2.0. Это инструмент для конвертации файлов Excel
    из старого формата .xls (Excel 97-2003) в современный .xlsx,
    а также для преобразования веб-страниц (.htm, .html, .mht) с таблицами в формат .xlsx.
"""

# ---------------------------- Базовые:
import io

# ---------------------------- Сторонние:
from xls2xlsx import XLS2XLSX
from openpyxl.workbook import Workbook


# ======================================================================================================================
class UnexpectedConvertLegacyFileExcelError(Exception):
    """
        Непредвиденная ошибка форматирования файла Excel (старых форматов).
    """
    pass


class XlConverter:
    """
        Класс содержит методы для конвертации файлов в различные форматы, в том числе с поддержкой устаревших.
    """

    def __init__(self):
        pass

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

    def convert_xls_to_xlsx(self, byte_file_xl: bytes, rtype_mode: str = 'bytes') -> bytes | Workbook:
        """
            Конвертор старого формата ".xls" в ".xlsx".

            Примечание:
                * xls2xlsx может возвращать только openpyxl.Workbook", по этому приходится вводить доп обработку
                для получения файла в байтах.
                *  принимать может только BytesIO файл, по этому осуществляется конвертация.

            :param byte_file_xl: Файл в байтах.
            :param rtype_mode: 'workbook' \ 'bytes'

            :return Файл в байтах (сконвертированный).
        """

        # Создаем временный файловый объект в памяти из байтов
        with io.BytesIO(byte_file_xl) as temp_file:

            try:
                # Конвертируем .xls в .xlsx (в памяти)
                old_xl = XLS2XLSX(temp_file)

                # Получаем объект "openpyxl.Workbook"
                xlsx_workbook = old_xl.to_xlsx()

            except Exception as e:
                raise UnexpectedConvertLegacyFileExcelError(
                    f'🆘 Ошибка конвертации старого формата ".xls" в ".xlsx", значение ошибки: [{e}]'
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
