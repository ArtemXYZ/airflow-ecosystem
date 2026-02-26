"""
    Модуль инструментов для работы с Эксель документами.
"""

# ---------------------------- Базовые:
from typing import Iterator

#  ---------------------------- Сторонние:
import pandas as pd
from pandas import DataFrame
from openpyxl.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet


#  ---------------------------- Локальные:


# ======================================================================================================================
class WbHandlerTools:
    """
        Набор инструментов для обработки Workbook.
    """

    def __init__(self, wb: Workbook, display: bool = False):  # , file_name: str =

        # self.file_name = file_name
        self.wb = wb
        self.display = display
        self.sheet_names: list = self.wb.sheetnames

    @staticmethod
    def get_df_from_sheet(worksheet: Worksheet, sheet_name: str) -> DataFrame:
        """
            Преобразование worksheet в DataFrame.
        """

        data = []

        try:
            for row in worksheet.iter_rows(values_only=True):
                data.append(row)

            return pd.DataFrame(data)
        except Exception as errors:
            raise Exception(
                f"❌ Ошибка при преобразовании листа '{sheet_name}' в DataFrame: [{errors}]"
            )

    def get_next_sheet(self) -> Iterator[tuple[Worksheet, str]]:
        """
            Генератор, возвращающий листы в файле.
        """

        for sheet_name in self.sheet_names:

            if self.display:
                print(
                    '\n'
                    f'================================ Обработка листа: [{sheet_name}]. '
                    '=================================\n'
                    '\n'
                )

            yield self.wb[sheet_name], sheet_name

    def get_next_df_sheet(self) -> Iterator[tuple[DataFrame, str]]:
        """
            Генератор, возвращающий листы wb преобразованные в df.
        """

        for xl_sheet, sheet_name in self.get_next_sheet():
            yield self.get_df_from_sheet(worksheet=xl_sheet, sheet_name=sheet_name), sheet_name
