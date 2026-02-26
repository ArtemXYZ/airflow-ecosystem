"""
    Модуль содержит логику универсального обработчика (парсера) данных в файлах эксель.
"""

# ---------------------------- Базовые:
import io
import re
from datetime import datetime

# ---------------------------- Сторонние:
from pandas import DataFrame
import pandas as pd
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.cell import Cell
from openpyxl.workbook import Workbook

# ---------------------------- Локальные:
from src.universal_excel_parser.base_handlers import CellHandlerBase
from src.universal_excel_parser.excel_sources import ExcelFileConverter
from src.universal_excel_parser.handlers import CellsHandlerCore
from src.universal_excel_parser.models import ParsingSheetProtocol
from src.validators.validator import Validator
from src.universal_excel_parser.custom_errors import *
from src.repositories.ds_progect.planer_schem.received_forms.typical_db_queries import ReceivedFormsTypicalQueries


# ======================================================================================================================
class ExcelSheetParser:
    """
        todo ! описание!
        Универсальный обработчик (парсер) данных в файлах эксель.

        Разбор осуществляется в соответствии с протоколом - кастомные настройки для парсинга каждого конкретного файла:
            где парсить (включая маркеры), как обрабатывать и др. На каждую целевую ячейку можно назначить обработчик,
            который будет выполнять индивидуальную логику.

        Результат работы - словарь с данными.

        :param file_name:
        # :param xl_bytes: Файл в байтах.
        # :param protocol:

    """

    # Паттерн валидации входной строки:
    CELL_PATTERN = re.compile(
        r'^(?:[A-Z]+\d+(?::(?:[A-Z]+(?:\d+|\?)|\?\?))?'
        r'|\?\?(?::[A-Z]+\d+)?'
        r'|\?\?:\?\?'
        r'|[A-Z]+\d+:[A-Z]+\d+'
        r')$',
        re.IGNORECASE
    )

    # Протокол обработки документа:
    LOG_PRINT_PART_1 = (
        '\n'
        '================================================================================='
        '=========================\n'
        '========================= I Цикл, I этап обработки эксель файла: поиск маркеров. '
        '=========================\n'
        '=================================================================================='
        '========================'
        f'\n'
    )

    LOG_PRINT_PART_2 = (
        '\n'
        '================================================================================='
        '=========================\n'
        '================= II Цикл, II этап обработки эксель файла: поиск и обработка данных. '
        '=====================\n'
        '=================================================================================='
        '========================'
        f'\n'
    )

    def __init__(
            self,
            file_name: str,
            xl_sheet: Worksheet,
            sheet_protocol: ParsingSheetProtocol,
            db_service: ReceivedFormsTypicalQueries,
    ):
        """
            df: DataFrame с данными из Excel.
            config: Список шагов парсинга в формате:
                [{
                    "target": "inn",  # Ключ в выходном словаре
                    "method": "by_address" | "by_column",
                    "source": "A1" | "ColumnName",
                    "validator": lambda x: ...,
                    "error": "Не заполнен ИНН"
                }, ...]
        """

        self.valid: Validator = Validator()
        self.valid.validator(file_name, str)
        self.valid.validator(sheet_protocol, ParsingSheetProtocol)

        # ------------------------------ Основные атрибуты:
        self.file_name: str = file_name
        self.xl_sheet = xl_sheet
        self.db_service = db_service
        self.sheet_protocol = sheet_protocol
        # ------------------------------ Служебные:
        self.result_parsing: dict = {}

    # @staticmethod
    # def get_xl_df_from_sheet(
    #         worksheet: Worksheet,
    #         header=None,
    #         use_cols=None,
    #         n_rows=None,
    # ) -> DataFrame:
    #     """
    #     Получаем DataFrame напрямую из листа openpyxl
    #     Повторяет старую логику: header=None + ручное назначение заголовков
    #     """
    #     try:
    #         # Получаем все данные
    #         data = list(worksheet.iter_rows(values_only=True))
    #
    #         # Создаем DataFrame БЕЗ заголовков (как при header=None)
    #         df_result = pd.DataFrame(data)
    #
    #         print(f"🔍 ДЕБАГ: DataFrame создан (header=None), форма: {df_result.shape}")
    #
    #         # Применяем фильтры
    #         if use_cols is not None:
    #             df_result = df_result.iloc[:, use_cols]
    #
    #         if n_rows is not None:
    #             df_result = df_result.head(n_rows)
    #
    #         print(f"🔍 ДЕБАГ: DataFrame ДО correct_headers_and_index_df:")
    #         print(df_result.head(3))
    #
    #         return df_result
    #
    #     except Exception as errors:
    #         raise Exception(
    #             f"❌ Ошибка при преобразовании листа '{worksheet.title}' в DataFrame: [{errors}]"
    #         )

    @staticmethod
    def get_xl_df_from_sheet(
            worksheet: Worksheet,
            header=None,
            use_cols=None,
            n_rows=None,
    ) -> DataFrame:
        """
            Сохраняем лист во временный BytesIO и загружаем через pd.read_excel
        """
        try:
            # Создаем временную книгу с одним листом
            temp_wb = Workbook()
            temp_wb.remove(temp_wb.active)  # Удаляем дефолтный лист

            # Копируем лист в временную книгу
            new_sheet = temp_wb.create_sheet(worksheet.title)

            # Копируем данные
            for row in worksheet.iter_rows():
                for cell in row:
                    new_sheet[cell.coordinate].value = cell.value

            # Сохраняем временную книгу в BytesIO
            output = io.BytesIO()
            temp_wb.save(output)
            output.seek(0)

            # Загружаем через pd.read_excel
            df_result = pd.read_excel(
                output,
                header=header,
                usecols=use_cols,
                nrows=n_rows,
                engine='openpyxl'
            )

            return df_result

        except Exception as errors:
            raise Exception(
                f"❌ Ошибка при преобразовании листа '{worksheet.title}' в DataFrame: [{errors}]"
            )

    def determine_limits_slice_array(self, address_cell: str) -> tuple | None:
        """
            Определение исходных координат для среза по DataFrame, если передан диапазон с неполными координатами
            (автоопределение для заранее неизвестных границ).

            :param address_cell: Диапазон.
            :return: Характеристики известных границ диапазона.
        """

        # 1. Сразу проверяем на неопределенный диапазон:
        if "??:??" in address_cell:

            # None - явный маркер, что грузим весь df.
            return None

        # Если неизвестна, только часть диапазона, есть исходные координаты:
        else:

            # 0. Делаем нечувствительным к регистру:
            address_cell = address_cell.upper()

            # 1. Разделяем части диапазона:
            parts = address_cell.split(":")

            # start никогда не будет содержать "?", должна быть полная координата всегда (стартовая точка):
            # end всегда будет содержать "?" или "??":
            start, end = parts

            # ---------------------- Получаем координаты доступных точек диапазона в openpyxl:
            start_cell = self.xl_sheet[start]

            # Номера:
            start_row_number = start_cell.row
            start_column_number = start_cell.column

            # Если правый диапазон полностью неизвестен (неизвестна последняя колонка и строка):
            if end == "??":

                return start_column_number, start_row_number, None, None, 'double'

            # Если правый диапазон содержит один "?" (неизвестна последняя строка)
            elif end.endswith("?"):  # todo ? startwith ищем в начале.

                # Получаем доступ к колонке, а затем к первой ячейке (column работает только для 1 ячейки):
                end_cell = self.xl_sheet[end[:-1]][0]

                # Номер колонки:
                end_column_number = end_cell.column

                # todo наверное еще может быть: A1:?4!  single_left | single_right

                return start_column_number, start_row_number, end_column_number, None, 'single'

            else:
                raise ValueError("Неизвестный формат диапазона!")

    @classmethod
    def is_valid_range(cls, cell_address: str):
        """
            ^ — начало строки.
            (?:...) - незахватывающая группа
            [A-Z]+\d+ - одиночная ячейка (буквы + цифры)
            |\?\?:\?\? - или полный авто-диапазон
            |[A-Z]+\d+:[A-Z]+\? - или диапазон с неизвестной правой строкой
            $ - конец строки
            \re.IGNORECASE — регистронезависимость.
        """

        return bool(cls.CELL_PATTERN.fullmatch(cell_address))

    def determine_type_target_cell_address(self, address_cell: str) -> str:
        """
            Метод определяет тип переданного адреса целевой ячейки или диапазона:
                либо для DataFrame для диапазона ячеек с неизвестными границами,
                либо для массива ячеек, если указан точный диапазон,
                либо для одной ячейки.

                "A1:B?" # Вертикальный срез: фиксированное начало A1, автострока в колонке B.
                "X5:??"  # Прямоугольник: фиксированное начало X5, автоопределение границ.
                "??:??"  # Полный авто-диапазон.

            :param address_cell: Диапазон или адрес конкретной ячейки.
            :return: Условный (логический) тип диапазона. Используется в других методах для управления логикой.

        """

        # 1. ---------------------------- Валидация строки на предмет мусора:
        if not self.is_valid_range(address_cell):
            raise ValueError(
                f'Переданный адрес целевой ячейки не соответствует допустимому шаблону или содержит мусор: '
                f'[{self.CELL_PATTERN}], получено значение: [{address_cell}].'
            )

        # 2. ---------------------------- Определение типа адреса:

        # Проверка на отсутствие знака "?" (либо ячейка, либо диапазон полный):
        if '?' not in address_cell:

            # Проверка на отсутствие разделителя ":" (значит ячейка):
            if ':' not in address_cell:
                return 'single_cell'

            # Если есть разделитель (значит диапазон полный):
            else:
                return 'openpyxl_array'

        # Если есть знак "?" (значит диапазон неполный, необходимо определять границы динамически):
        else:
            return 'df_array'

    @staticmethod
    def correct_headers_and_index_df(df: DataFrame) -> DataFrame:
        """
            Коррекция DataFrame после обрезки по номеру строки.
            Предполагается логика, где первая указанная строка становится заголовком, однако,
            поведение pandas в этом случае не совсем подходящее: дублируется требуемая строка.
            Этот метод удаляет дубль и сбрасывает индекс.

            Важно: Заголовки назначаются pandas автоматически из первой строки, но цепочка вызовов сбивает эту логику.
            Необходимо выполнять в несколько строк для поддержания логики.
            :return:
        """

        # Берём первую строку как заголовки:
        headers = df.iloc[0].tolist()

        # Удаление первой строки и сброс индекса:
        df = df.iloc[1:].reset_index(drop=True)

        # Явно задаём названия столбцов
        df.columns = headers

        return df

    def execute_df_from_sheet(self, address_cell: str) -> DataFrame:
        """
            Метод извлечения DataFrame из листа эксель по указанному диапазону.
        """

        # 1. Грузим DataFrame целиком:
        xl_df = self.get_xl_df_from_sheet(worksheet=self.xl_sheet).reset_index(drop=True)

        # Определение доступных исходных координат:
        tuple_value = self.determine_limits_slice_array(address_cell=address_cell)

        # ---------------------------- Обрезка файла на основе анализа границ:

        # Если полностью неизвестен диапазон:
        if tuple_value is None:

            # Возвращаем полный DataFrame из кеша:
            return xl_df

        else:

            '''
                При обрезке DataFrame происходит копирование требуемой начальной строки в заголовок,
                по этому, дублируемую строку данных удаляем 
                и сбрасываем индекс.
            '''

            # Распаковка параметров диапазона:
            start_column_number, start_row_number, end_column_number, end_row_number, type_pass = tuple_value

            # Определяем, начинается ли диапазон с первой ячейки (A1)
            is_top_left = (start_column_number == 1 and start_row_number == 1)

            # ----------------------------- Корректируем индексы для pandas:
            start_row_number = start_row_number - 1
            start_column_number = start_column_number - 1

            # -----------------------------
            # Если только один параметр в диапазоне не определен, (не известна нижняя граница диапазона):
            if type_pass == 'single':  # 'A27:AK?'
                # todo наверное еще может быть: A1:?4!  single_left | single_right

                # Случай, когда неизвестна только одна граница (правая или нижняя)
                if is_top_left:
                    # Если начинается с A1, указываем только конечные границы
                    if end_column_number is None:  # Неизвестна правая граница (колонка)
                        return xl_df.iloc[:end_row_number, :].iloc[1:].reset_index(drop=True)
                    else:
                        # Неизвестна нижняя граница (строка)
                        df_tmp = xl_df.iloc[:, :end_column_number]

                        return self.correct_headers_and_index_df(df_tmp)
                else:
                    # Если не с A1, указываем все параметры
                    # return self.xl_df.iloc[
                    #        start_row_number - 1:end_row_number,
                    #        start_column_number - 1:end_column_number
                    #        ]

                    df_tmp = xl_df.iloc[
                             start_row_number: end_row_number,
                             start_column_number: end_column_number
                             ]

                    return self.correct_headers_and_index_df(df_tmp)

            # Если только два параметра в диапазоне не определены, (не известна правая и нижняя граница диапазона):
            elif type_pass == 'double':

                # Случай, когда неизвестны обе границы (правая и нижняя)
                if is_top_left:
                    # Если начинается с A1, берем весь DataFrame
                    return xl_df
                else:
                    # Если не с A1, указываем стартовую точку и берем до конца
                    # return self.xl_df.iloc[
                    #        start_row_number - 1:,
                    #        start_column_number - 1:
                    #        ]
                    df_tmp = xl_df.iloc[
                             start_row_number:,
                             start_column_number:
                             ]

                    return self.correct_headers_and_index_df(df_tmp)

    # todo выделить метод в класс и разделить на методы
    def get_cell_data_or_array(self, address_cell: str):  # -> DataFrame | any
        """
            Метод возвращает:
                либо DataFrame для диапазона ячеек с неизвестными границами,
                либо массив ячеек, если указан точный диапазон,
                либо значение искомой ячейки.

            Применение pandas связано с особенностями openpyxl (не корректно рассчитывает границы документа,
            в них попадают пустые ячейки, если в них есть какое-либо форматирование).

            Лучшим решением является сочетание openpyxl и pandas.

            :param address_cell: Диапазон или адрес конкретной ячейки.
            :return: Данные: для ячейки в openpyxl | для среза в openpyxl | для среза с неизвестными границами в pandas.
        """

        type_target: str = self.determine_type_target_cell_address(address_cell)

        # Если передан адрес для одной ячейки:
        if type_target == 'single_cell':

            # Получаем содержание искомой ячейки и тип данных по ее адресу:
            target_value_cell, *_ = self.get_cell_data(address_cell)
            return target_value_cell

        # Если передан точный диапазон -> (массив ячеек в openpyxl):
        elif type_target == 'openpyxl_array':  # todo Может сделать через пандас?

            # Получить массив по срезу диапазона (не значения, диапазон координат):
            range_data = self.xl_sheet[address_cell]

            # Получаем данные:
            column_data = [cell.value for row in range_data for cell in row]

            return column_data

        # Если передан диапазон с неизвестными границами (правой, нижней, обе) в документе -> (DataFrame):
        elif type_target == 'df_array':

            return self.execute_df_from_sheet(address_cell)

        else:
            raise ValueError(f'❌ Ошибка, получен неизвестный тип диапазона! Значение: {type_target}')

    def check_is_merged_cell(self, cell_address) -> bool:
        """
            Проверка на объединение (объединена ли ячейка).
        """

        return cell_address in self.xl_sheet.merged_cells

    def get_cell_data(self, address_cell: str) -> tuple:
        """
            Получаем содержание целевой ячейки (значение и тип данных) по ее адресу.

            Если нужно ли обрабатывать формулы data_only=False

            * Основные типы:

                Тип данных в Excel	Тип в Python (cell.value)
                =================   ================================================
                Число:	            int или float	42, 3.14
                Текст:	            str	"Hello"
                Булево значение:	bool	True, False
                Дата/Время:	        datetime.datetime	datetime(2023, 5, 15)
                Пустая ячейка:	    None	None
                Ошибка: 	        str (с кодом ошибки)	"#N/A", "#VALUE!"

            * Важные нюансы:

                Числа vs. Текст:
                Если в Excel число сохранено как текст ('42'), OpenPyXL вернёт строку "42".

                Даты:
                Для корректного чтения дат убедитесь, что ячейка в Excel отформатирована как дата (не как строка).

                Булевы значения:
                В Excel TRUE/FALSE преобразуются в True/False Python.

                Ошибки формул:
                Возвращаются как строки с префиксом # (например, "#DIV/0!").

            * Возвращаемые значения типов данных в openpyxl (cell.data_type):

                Тип данных в Excel	cell.data_type (возвращаемое значение)	Соответствующий Python-тип (cell.value)
                Число (целое/дробное)	'n' (TYPE_NUMERIC)	int или float
                Текст (строка)	's' (TYPE_STRING)	str
                Булево значение	'b' (TYPE_BOOL)	bool
                Дата/Время	'n' (TYPE_NUMERIC, но значение — datetime)	datetime.datetime
                Формула	'f' (TYPE_FORMULA)	Зависит от результата формулы
                Пустая ячейка	'n' или None	None
                Ошибка	'e' (TYPE_ERROR)	str (например, "#N/A")

            :param, address_cell: Имя ячейки, например "А1".

            При чтении пустой ячейки OpenPyXL всегда возвращает None,
            независимо от режима загрузки (data_only=True/False).
        """

        # Если только значения — data_only=True. в модуль чтения загнать.
        # todo возможно расширить для обработки (формул или типа данных и тд или вынести в отдельные методы.

        try:
            # Объединена ли ячейка: # todo недописанная логика (нет получения ячеек содержащих данных)
            is_merged_property = self.check_is_merged_cell(address_cell)

            # Получаем содержание целевой ячейки (все атрибуты, в том числе и значение) по ее адресу:
            cell_data: Cell = self.xl_sheet[address_cell]

            # Вернёт None для нерабочих формул или пустых ячеек
            value_cell: str | int | float | bool | None | datetime = cell_data.value

            # Возвращает тип извлекаемых данных в ячейке:
            value_type: str = cell_data.data_type

            return value_cell, value_type, is_merged_property

        # Срабатывает, если адрес существует, но выходит за границы данных
        except (KeyError, AttributeError):
            raise ValueError(f"Ячейка {address_cell} не найдена")

    # todo Проверка размерности документа (ширина длинна если можно)

    def save_data(self, target_cell_name: str, processed_data: any, title_key: str) -> None:
        """
            Общая логика сохранения данных.
            Можно переопределить в дочерних классах при необходимости.

            # :param container_data: Словарь "result_parsing" передаваемый из верхнего уровня
            #     где хранятся общие результаты.
            :param target_cell_name: Ключ для словаря выходного значения (извлекается из атрибута title  \
                класса ParsingProtocol). Позволяет осуществлять поиск в результатах при их извлечении, \
                является алиасом для целевой ячейки, позволяя абстрагироваться от конкретного указания адреса ячейки \
                (адрес ячейки не несет логическую и смысловую нагрузку, тогда как имя дает точное понимание, \
                какой объект хранится в ячейке).
            :param processed_data: Результаты полученные из ячейки.
            :param title_key: Ключ из атрибута title класса ParsingProtocol.
            :return: Добавляет вновь спарсенные данные в словарь "result_parsing".
        """

        # Проверяем, не существует ли уже такой ключ
        if title_key in self.result_parsing:
            print(f"⚠️  Внимание: ключ [{title_key}] уже существует и будет перезаписан")

        part = {
            title_key: {
                'target_cell_name': target_cell_name,
                'data': processed_data,
            }
        }

        # container_data = container_data | part
        # container_data.update(part) (обновляем словарь на месте):
        self.result_parsing |= part

        print(
            f"          ✅ Обработанные данные ячейки {target_cell_name} сохранены в контейнер!\n\n"
        )

    def match_markers_in_sheet(self) -> None:  # todo переделать в класс?
        """
            Валидация макета документа на предмет "съезжания". Пересчет координат документа, если возможно.
            Поиск маркеров в документе (сопоставление границ документа).
        """

        print(self.LOG_PRINT_PART_1)

        try:

            # ==========================================================================================================
            # ========================= I Цикл, I этап обработки эксель файла: поиск маркеров. =========================
            # ==========================================================================================================

            for numb, marker in enumerate(self.sheet_protocol.markers, start=1):

                cell_name: str = marker.target_cell_name
                pattern_value: str | int | float | None | datetime = marker.pattern
                is_merged_property: bool = marker.is_merged

                # Получаем содержание целевой ячейки и тип данных по ее адресу:
                value_cell, value_type, value_is_merged = self.get_cell_data(cell_name)

                # Обработка значения ячейки и проверка результата:
                ch = CellsHandlerCore(
                    pattern=pattern_value,
                    value_cell=value_cell,
                    cell_name=cell_name,
                    value_type=value_type,
                    is_merged=(is_merged_property, value_is_merged),
                    iter_number=numb,
                )

                # Проверка ячейки на соответствие шаблону, при необходимости преобразование кривых данных:
                try:
                    if not ch.check_cell():
                        # todo выводить ли остальные данные по точкам.
                        raise SearchMarkerError(
                            f'🆘 Макет документа нарушен: не найдена контурная точка #{numb} '
                            f'со значением [{pattern_value}] '
                            f'в заданном диапазоне [{cell_name}].'
                        )
                except MergedCellVerificationError as err:
                    raise SearchMarkerError(
                        f'🆘 Макет документа нарушен: не найдена контурная точка #{numb} '
                        f'со значением [{pattern_value}] '
                        f'в заданном диапазоне [{cell_name}].'
                        f'Причина: {err}'
                    )

                print(
                    f'\n'
                    f'    🆗 #{numb} "Маркер смещения" [ячейка: {cell_name}] валиден!'
                )

                # todo  если совпадает то записываем результаты (что пишем), ндо ли писать
                # todo  если все результаты совпали то приступаем к сбору основных данных
                # todo  если не совпали, поиск по всему документу ячейки,
                #     если нашлась - пересчет координат ячеек
                #     если не нашлась выброс ошибки запись лога - макет в файле бракованный

            print(
                '\n'
                '✅ Обработка всех "маркеров смещения" завершена с успехом: '
                'макет валиден (без смещений колонок | столбцов)!\n'
                'Все значения контурных точек соответствуют заявленным значениям шаблонов из протокола обработки.'
            )

        except SearchMarkerError as e:
            raise MarkersInspectionError(f'🆘 Проверка "маркеров смещения" не пройдена: [{e}]')

        except Exception as e:
            raise UnexpectedMarkersInspectionError(
                f'🆘 Проверка "маркеров смещения" завершилась непредвиденной ошибкой: [{e}]'
            )

    # todo переделать на генератор и для container_data поменять аннотацию на соотв. класс
    def match_data_in_sheet(self) -> None:
        """
            Поиск данных в документе в соответствии заданных параметров в протоколе.

            # :param db_service: Инициализированный объект менеджера запросов к определенной базе данных.
            #     Передается в кастомные обработчики опционально.
            # :param result_parsing: Хранилище данных (спарсеных).
        """

        print(self.LOG_PRINT_PART_2)

        try:
            # ==========================================================================================================
            # ================== II Цикл, II этап обработки эксель файла: поиск и обработка данных =====================
            # ==========================================================================================================

            for numb, steps in enumerate(self.sheet_protocol.steps, start=1):

                # ---------------------------- Извлечение данных из конфига: ----------------------------
                # Имя искомой ячейки:
                target_cell_name: str = steps.target_cell_name

                # Текстовый идентификатор ячейки:
                title_cell_name: str = steps.title

                # Левая \ правая ячейки для валидации положения целевой по горизонтальной оси:
                lr_marker_target_cell_name: str = steps.lr_marker.target_cell_name
                lr_marker_pattern: str = steps.lr_marker.pattern
                lr_is_merged_property: bool = steps.lr_marker.is_merged

                # Верхняя \ нижняя ячейки для валидации положения целевой по вертикальной оси:
                tb_marker_target_cell_name: str = steps.tb_marker.target_cell_name
                tb_marker_pattern: str = steps.tb_marker.pattern
                tb_is_merged_property: bool = steps.tb_marker.is_merged

                # Переданный метод обработки для ячейки или колонки:
                method_for_target_cell_name: CellHandlerBase = steps.method

                # ------------------------------------- 0. Шаги обработки:
                print(
                    f'\n'
                    f'⏬ ==================================================== Шаг #{numb}, [{target_cell_name}]:'
                )

                # ------------------------------------- Обработка ориентиров -------------------------------------------
                # ----------------- (смежные ячейки по 2-м осям) для валидации целевой ячейки: -------------------------
                # try:
                # ------------------------------------- 1. Горизонтальный маркер:
                print(
                    f'\n'
                    '     ▶️ ------------------------------------- 1. Старт обработки горизонтального маркера:'
                )

                # Получаем содержание целевой ячейки и тип данных по ее адресу:
                lr_marker_value_cell, lr_marker_value_type, lr_value_is_merged = self.get_cell_data(
                    lr_marker_target_cell_name
                )

                # Обработка левого маркера:
                lr_marker_value = CellsHandlerCore(
                    # Данные протокола:
                    cell_name=lr_marker_target_cell_name,
                    pattern=lr_marker_pattern,

                    # Данные ячейки:
                    value_cell=lr_marker_value_cell,
                    value_type=lr_marker_value_type,

                    is_merged=(lr_is_merged_property, lr_value_is_merged),
                    iter_number=numb
                )

                # Проверка ячейки на соответствие шаблону, при необходимости преобразование кривых данных:
                try:
                    if not lr_marker_value.check_cell():
                        raise PositionCellByHorizontalAxisError(
                            f'🆘 Контроль положения искомой ячейки [{target_cell_name}] '
                            f'по горизонтальному маркеру [{lr_marker_target_cell_name}] не пройден: '
                            f'структура документа нарушена, шаг протокола #{numb}'
                        )
                except MergedCellVerificationError as err:
                    raise PositionCellByHorizontalAxisError(
                        f'🆘 Контроль положения искомой ячейки [{target_cell_name}] '
                        f'по горизонтальному маркеру [{lr_marker_target_cell_name}] не пройден: '
                        f'структура документа нарушена, шаг протокола #{numb} '
                        f'Причина: {err}'
                    )

                print(
                    f'\n'
                    f'         🟢 #{numb} "Горизонтальный маркер захвата" '
                    f'[{tb_marker_target_cell_name}] валиден!'
                )

                # ------------------------------------- 2. Вертикальный маркер:
                print(
                    f'\n'
                    '     ▶️ ------------------------------------- 2. Старт обработки вертикального маркера:'
                )

                # Получаем содержание целевой ячейки и тип данных по ее адресу:
                tb_marker_value_cell, tb_marker_value_type, tb_value_is_merged = self.get_cell_data(
                    tb_marker_target_cell_name
                )

                # Обработка верхнего маркера:
                tb_marker_value = CellsHandlerCore(
                    # Данные протокола:
                    cell_name=tb_marker_target_cell_name,
                    pattern=tb_marker_pattern,

                    # Данные ячейки:
                    value_cell=tb_marker_value_cell,
                    value_type=tb_marker_value_type,

                    is_merged=(tb_is_merged_property, tb_value_is_merged),
                    iter_number=numb
                )

                # Проверка ячейки на соответствие шаблону, при необходимости преобразование кривых данных:
                try:
                    # vertical_check_cell_value = tb_marker_value.check_cell()
                    if not tb_marker_value.check_cell():
                        raise PositionCellByVerticalAxisError(
                            f'🆘 Контроль положения искомой ячейки [{target_cell_name}] '
                            f'по вертикальному маркеру [{tb_marker_target_cell_name}] не пройден: '
                            f'структура документа нарушена, шаг протокола #{numb}'
                        )
                except MergedCellVerificationError as err:
                    raise PositionCellByVerticalAxisError(
                        f'🆘 Контроль положения искомой ячейки [{target_cell_name}] '
                        f'по вертикальному маркеру [{tb_marker_target_cell_name}] не пройден: '
                        f'структура документа нарушена, шаг протокола #{numb}. '
                        f'Причина: {err}'
                    )

                print(
                    f'\n'
                    f'         🟢 #{numb} "Вертикальный маркер захвата" [{tb_marker_target_cell_name}] валиден!'
                )

                print(
                    f'\n'
                    '     ▶️ ------------------------------------- 3. Результат координатной верификации:\n'
                    '         ✔️ Координатная привязка завершена, положение ячейки соответствует протоколу!'
                )

                print(
                    f'\n'
                    f'     ▶️ ------------------------------------- 4. Извлечение данных искомой ячейки '
                    f'[{target_cell_name}]:\n'
                    # 
                    f'          ➖ обработка переданным методом '
                    f'[{method_for_target_cell_name.__class__.__name__}]'
                )

                # Получаем искомое значение:
                target_value_cell = self.get_cell_data_or_array(target_cell_name)

                # Передаем значение ячейки в кастомный метод обработки:
                processed_data = method_for_target_cell_name.execute(
                    cell_name=target_cell_name,
                    cell_data=target_value_cell,

                    # Передаем данные полученные обработчиком из документа для обработки связанных данных:
                    processed_data=self.result_parsing,  # todo  Переместить или передавать в протокол!

                    # ------------------------------------------------- kwargs:
                    # Передаем класс для выполнения запросов к бд.
                    db_service=self.db_service,  # todo убрать - жесткая зависимость!
                    # todo  Переместить в протокол подключение и все классы
                    #  (db_service и подобные инициализировать в самих кастомных обработчиках).
                    # todo  нужно быть готовым к тому , что придется переписать ННП и др жестко привязанные обработчики.

                    file_name=self.file_name
                )

                print(
                    f'\n'
                    '     ▶️ ------------------------------------- 5. Итог за шаг обработки:'
                )

                # Сохраняем результат в общий контейнер данных (хранит все результаты сбора данных по документу):
                self.save_data(
                    target_cell_name=target_cell_name,
                    processed_data=processed_data,
                    title_key=title_cell_name
                )

        except (PositionCellByVerticalAxisError, PositionCellByHorizontalAxisError) as e:
            raise VerificationTargetCellPositionError(f'🆘 Проверка "маркеров захвата" не пройдена: [{e}]')

        except CustomCellHandlerError as e:
            raise CustomCellHandlerError(
                # f'🆘 Данные целевой ячейки не прошли обработку: [{e}]'
                f'{e}'
            )

        # Возникает нга уровне инициализации ExcelParser в \
        # self.xl_sheet: Worksheet = self.excel_file_converter.get_xl_sheet() - по этому здесь отловить невозможно.
        # except AccessErrorToSheet as e:
        # f"❌ Ошибка доступа к данным в файле: лист защищен паролем. Подробности: {e}"
        # raise AccessErrorToSheet(e)

        except Exception as e:
            raise UnexpectedVerificationTargetCellPositionError(
                f'🆘 Обработка документа в соответствии с протоколом завершилась непредвиденной ошибкой: [{e}]'
            )

    def execute_parsing_sheet_core(self) -> dict:  #
        """
            Метод обработки одного файла.
            :return:
        """

        # Проверка документа на смещение по контурным точкам:
        self.match_markers_in_sheet()

        # Обработка документа и сохранение извлеченных данных в контейнер:
        self.match_data_in_sheet()

        print(
            f"✅ -------------------------------------- Обработан файл: [{self.file_name}]"
            f'\n'
        )

        print(
            f'\n'
            f'{self.result_parsing}'  # todo: Добавить json форматирование и параметр дисплей.
            f'\n'
        )

        return self.result_parsing

    def execute_parsing_sheet(self) -> dict:
        """
            Метод-обертка (execute_parsing_sheet_core) для корректной передачи полезных данных (спарсенных)
            из низших слоев на верхний (текущий).
            Логика:
                В случае ошибок на низшем (перехват ошибок, сохранение результатов в self.result_parsing,
                проброс ошибки выше).
        """

        # todo: переделать в декоратор единый!

        try:

            # Основная логика обработки эксель файлов:
            return self.execute_parsing_sheet_core()

        # Ловим только кастомные ошибки - у них гарантировано есть .data
        except BaseExcelParserError as e:
            # Сначала обновляем результаты в текущем классе
            # (запись ошибки завязана на self.result_parsing а не из непосредственно из ошибки):
            self.result_parsing = self.result_parsing | e.data
            # После обновляем контейнер ошибки полными данными:
            e.data = self.result_parsing
            raise e

        # Другие ошибки:
        except Exception as e:
            raise e


class ExcelWbParser:
    """
        pass
    """

    # LOG_PRINT_SHEET = (
    #     '\n'
    #     '================================================================================='
    #     '=========================\n'
    #     '========================= Старт обработки листов эксель: поиск маркеров. '
    #     '=========================\n'
    #     '=================================================================================='
    #     '========================'
    #     f'\n'
    # )

    def __init__(
            self,
            file_name: str,
            protocols: ParsingSheetProtocol | list[ParsingSheetProtocol],
            excel_converter: ExcelFileConverter,
            db_service: ReceivedFormsTypicalQueries,  # todo !?
    ):

        # ------------------------------ Основные атрибуты:
        self.file_name: str = file_name
        self.db_service = db_service
        self.protocols = protocols
        self.excel_converter = excel_converter

        # ------------------------------ Служебные:
        self.valid: Validator = Validator()
        self.protocol_list: list[ParsingSheetProtocol] = self._get_protocol_list()
        self.result_parsing: dict = {}

        # Получение файла эксель из байтов в openpyxl,
        # при необходимости выполняется конвертация из устаревших форматов в современные.
        self.xl_wb = self.excel_converter.get_xl_workbook()

    def _check_types_in_protocol_list(self, protocol_list: list[ParsingSheetProtocol]) -> None:
        """
            Проверка на корректность переданных параметров
            (в списке протоколов, все классы должны быть переданы типа: "ParsingSheetProtocol")
        """

        try:
            [self.valid.validator(protocol, ParsingSheetProtocol) for protocol in protocol_list]
        except TypeError as err:
            raise TypeError(
                f' ❌ Ошибка! Неоднородный тип данных в списке: "self.protocols".\n'
                f'Список протоколов обработки листов эксель должен содержать классы "ParsingProtocol".\n'
                f'Подробно: {err}'
            )

    def _get_protocol_list_core(self) -> list[ParsingSheetProtocol]:
        """
            Возвращает всегда список протоколов, независимо от преданного значения:
            (list[ParsingProtocol] | ParsingProtocol).

            Значения None не пропустит self.valid.validator.
        """

        if isinstance(self.protocols, ParsingSheetProtocol):
            return [self.protocols]
        else:
            return self.protocols

    def _get_protocol_list(self) -> list[ParsingSheetProtocol]:
        """
            pass
        """

        protocol_list = self._get_protocol_list_core()

        self._check_types_in_protocol_list(protocol_list)

        return protocol_list

    def _get_xl_sheet(self, sheet_name: str) -> Worksheet:
        """
            Метод получения листа Эксель.
        """

        try:
            return self.xl_wb[sheet_name]
        except KeyError:
            raise SheetNameError(
                f'❌ Ошибка! Неудачная попытка извлечения листа Эксель (Worksheet from openpyxl): '
                f'соответствие по указанному имени листа [{sheet_name}] не было найдено в Workbook.'
                f'Доступные листы: {self.xl_wb.sheetnames}'
            )

    def get_result_parsing_sheet(self, sheet_protocol: ParsingSheetProtocol, xl_sheet: Worksheet) -> dict:  #
        """
            Инициализация класса ExcelSheetParser возвращающего результат обработки
            листа эксель в соответствии с протоколом обработки.
        """

        parser = ExcelSheetParser(
            file_name=self.file_name,
            xl_sheet=xl_sheet,
            sheet_protocol=sheet_protocol,
            db_service=self.db_service,
        )
        result_parsing_sheet: dict = parser.execute_parsing_sheet()

        self.result_parsing = self.result_parsing | result_parsing_sheet

        return self.result_parsing

    def execute_parsing_wb(self) -> dict:  #
        """
            Обработка всех листов в файле.
        """

        for sheet_protocol in self.protocol_list:

            sheet_name_in_protocol = sheet_protocol.sheet_name

            # Логика обработки, когда не указан лист:
            if sheet_name_in_protocol is None:

                # for sheet_name in self.xl_wb.worksheets:

                xl_sheet: Worksheet = self.xl_wb.active

                print(
                    '\n'
                    '================================================================================='
                    '=========================\n'
                    f'========================= Обработка активного листа: [{xl_sheet.title}]. '
                    '=========================\n'
                    '=================================================================================='
                    '========================'
                    '\n'
                )

                # Данные за активный лист:
                ''' 
                    Метод "self.get_result_parsing_sheet" возвращает result_parsing_sheet: dict и одновременно
                    сохраняет результат в self.result_parsing, по этому в контексте данной логики, результат 
                    метода "self.execute_parsing_wb" будет равен self.result_parsing.
                    Такая особенность возникает, потому что в блоке "else" выполняется условие обработки 
                    нескольких листов (приводит в действие цикл, тогда как в первом условии, срабатывает 
                    одна итерация - активный лист всегда 1), и для обработки (сохранения результатов) 
                    нескольких листов ранее результаты суммировались, но так как это дублирование, оно  упразднено
                    путем переноса кода, отвечающего за обновление self.result_parsing (суммирование результатов)
                    было перенесено в "self.get_result_parsing_sheet". По этому для метода "self.execute_parsing_wb" 
                    просто возвращается self.result_parsing.
                '''
                self.get_result_parsing_sheet(sheet_protocol=sheet_protocol, xl_sheet=xl_sheet)

            else:

                print(
                    '\n'
                    '================================================================================='
                    '=========================\n'
                    f'================================ Обработка листа: [{sheet_name_in_protocol}]. '
                    '=================================\n'
                    '=================================================================================='
                    '========================'
                    '\n'
                )
                # Данные за всю книгу (за все указанные в протоколе листы):
                xl_sheet: Worksheet = self._get_xl_sheet(sheet_name_in_protocol)
                self.get_result_parsing_sheet(sheet_protocol=sheet_protocol, xl_sheet=xl_sheet)

        return self.result_parsing

    # def check_have_sheet_name(self, sheet_name: str) -> bool:
    #     """
    #         Проверка наличия листа в книге.
    #     """
    #
    #     if sheet_name not in self.xl_wb.worksheets:
    #         raise SheetNameError()
    # Данные за всю книгу (за все листы):
    # return self.result_parsing
