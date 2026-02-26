"""
    Модуль содержит логику универсального обработчика (парсера) данных в файлах эксель.
"""

# ---------------------------- Базовые:
import re
from datetime import datetime

# ---------------------------- Сторонние:
from pandas import DataFrame

from openpyxl.worksheet.worksheet import Worksheet

from openpyxl.cell import Cell

# ---------------------------- Локальные:
from src.universal_excel_parser.base_handlers import CellHandlerBase
from src.universal_excel_parser.old_excel_sources import ExcelFileConverter  # old
from src.universal_excel_parser.handlers import CellsHandlerCore
from src.universal_excel_parser.models import ParsingSheetProtocol   # ParsingProtocol
from src.validators.validator import Validator
from src.universal_excel_parser.custom_errors import *


# from minio_to_db_1.nnp_files_handler_dag import DsProjectManager

# Если только значения — data_only=True. в модуль чтения загнать.
# ======================================================================================================================


class OldExcelParser:
    """
        Универсальный обработчик (парсер) данных в файлах эксель.

        Разбор осуществляется в соответствии с протоколом - кастомные настройки для парсинга каждого конкретного файла:
            где парсить (включая маркеры), как обрабатывать и др. На каждую целевую ячейку можно назначить обработчик,
            который будет выполнять индивидуальную логику.

        Результат работы - словарь с данными.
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

    def __init__(
            self,
            filename: str,
            xl_bytes: bytes,
            protocol: ParsingSheetProtocol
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

        # Инструмент валидации:
        self.valid: Validator = Validator()

        # Валидация:
        self.valid.validator(xl_bytes, bytes)
        self.valid.validator(filename, str)

        # Основной контейнер файла в байтах:
        self.xl_bytes: bytes = xl_bytes

        self.filename: str = filename

        # Загружаем байтовое представление файла в инструмент форматирования, содержит кеш bytes_io:
        self.excel_file_converter: ExcelFileConverter = ExcelFileConverter(self.xl_bytes, self.filename)

        # Лист эксель через openpyxl:
        self.xl_sheet: Worksheet = self.excel_file_converter.get_xl_sheet()

        # Контейнер файла при преобразовании (только для массивов используется) в DataFrame, создается по требованию:
        self.xl_df: DataFrame | None = None

        self.protocol = protocol
        # self.container_data: dict = {}

        # todo Добавить запись логов на ошибках (имя файла - ошибка)
        # self.log_data: list = []

        # Протокол обработки документа:
        self.protocol = protocol if protocol else []

        self.log_print_part_1 = (
            '\n'
            '================================================================================='
            '=========================\n'
            '========================= I Цикл, I этап обработки эксель файла: поиск маркеров. '
            '=========================\n'
            '=================================================================================='
            '========================'
            f'\n'
        )

        self.log_print_part_2 = (
            '\n'
            '================================================================================='
            '=========================\n'
            '================= II Цикл, II этап обработки эксель файла: поиск и обработка данных. '
            '=====================\n'
            '=================================================================================='
            '========================'
            f'\n'
        )

        # Паттерн валидации входной строки:
        # self.pattern_start = re.compile(r'^([A-Z]+\d+|\?\?):([A-Z]+\?|\?\?)$', re.IGNORECASE)

    def determine_limits_slice_array(self, address_cell: str) -> tuple[int, int, None | int, None | int, str] | None:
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

            # 1. Грузим DataFrame целиком:
            self.xl_df = self.excel_file_converter.get_xl_df().reset_index(drop=True)

            # Определение доступных исходных координат:
            tuple_value = self.determine_limits_slice_array(address_cell=address_cell)

            # ---------------------------- Обрезка файла на основе анализа границ:

            # Если полностью неизвестен диапазон:
            if tuple_value is None:

                # Возвращаем полный DataFrame из кеша:
                return self.xl_df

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
                            return self.xl_df.iloc[:end_row_number, :].iloc[1:].reset_index(drop=True)
                        else:
                            # Неизвестна нижняя граница (строка)
                            df_tmp = self.xl_df.iloc[:, :end_column_number]

                            return self.correct_headers_and_index_df(df_tmp)
                    else:
                        # Если не с A1, указываем все параметры
                        # return self.xl_df.iloc[
                        #        start_row_number - 1:end_row_number,
                        #        start_column_number - 1:end_column_number
                        #        ]

                        df_tmp = self.xl_df.iloc[
                                 start_row_number: end_row_number,
                                 start_column_number: end_column_number
                                 ]

                        return self.correct_headers_and_index_df(df_tmp)

                # Если только два параметра в диапазоне не определены, (не известна правая и нижняя граница диапазона):
                elif type_pass == 'double':

                    # Случай, когда неизвестны обе границы (правая и нижняя)
                    if is_top_left:
                        # Если начинается с A1, берем весь DataFrame
                        return self.xl_df
                    else:
                        # Если не с A1, указываем стартовую точку и берем до конца
                        # return self.xl_df.iloc[
                        #        start_row_number - 1:,
                        #        start_column_number - 1:
                        #        ]
                        df_tmp = self.xl_df.iloc[
                                 start_row_number:,
                                 start_column_number:
                                 ]

                        return self.correct_headers_and_index_df(df_tmp)

        else:
            raise ValueError(f'Ошибка, получен неизвестный тип диапазона! Значение: {type_target}')

    def check_is_merged_cell(self, cell_address) -> bool:
        """
            Проверка на объединение (объединена ли ячейка).
        """

        return cell_address in self.xl_sheet.merged_cells

    def get_cell_data(self, address_cell: str) -> tuple[str | int | float | bool | None | datetime, str, bool]:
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

    @staticmethod
    def save_data(container_data, target_cell_name: str, processed_data: any, title_key: str) -> None:
        """
            Общая логика сохранения данных.
            Можно переопределить в дочерних классах при необходимости.

            :param container_data: Словарь "result_parsing" передаваемый из верхнего уровня
                где хранятся общие результаты.
            :param target_cell_name: Ключ для словаря выходного значения (извлекается из атрибута title  \
                класса ParsingProtocol). Позволяет осуществлять поиск в результатах при их извлечении, \
                является алиасом для целевой ячейки, позволяя абстрагироваться от конкретного указания адреса ячейки \
                (адрес ячейки не несет логическую и смысловую нагрузку, тогда как имя дает точное понимание, \
                какой объект хранится в ячейке).
            :param processed_data: Результаты полученные из ячейки.
            :param title_key: Ключ из атрибута title класса ParsingProtocol.
            :return: Добавляет вновь спарсенные данные в словарь "result_parsing".
        """

        part = {
            title_key: {
                'target_cell_name': target_cell_name,
                'data': processed_data,
            }
        }

        # container_data = container_data | part
        # container_data.update(part) (обновляем словарь на месте):
        container_data |= part

        print(
            f"          ✅ Обработанные данные ячейки {target_cell_name} сохранены в контейнер!\n\n"
        )

    def match_markers_in_file(self) -> None:  # todo переделать в класс?
        """
            Валидация макета документа на предмет "съезжания". Пересчет координат документа, если возможно.
            Поиск маркеров в документе (сопоставление границ документа).
        """

        print(self.log_print_part_1)

        try:

            # ==========================================================================================================
            # ========================= I Цикл, I этап обработки эксель файла: поиск маркеров. =========================
            # ==========================================================================================================

            for numb, marker in enumerate(self.protocol.markers, start=1):

                cell_name: str = marker.target_cell_name
                pattern_value: str | int | float | None | datetime = marker.pattern
                is_merged_property: bool = marker.is_merged

                # Получаем содержание целевой ячейки и тип данных по ее адресу:
                value_cell, value_type, value_is_merged = self.get_cell_data(cell_name)

                # todo логику перепроверки по всему документу оставляем на потом.

                # todo проверяем все точки или по 1 вылет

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
    def match_data_in_file(self, container_data: dict, db_service=None) -> None:
        """
            Поиск данных в документе в соответствии заданных параметров в протоколе.

            :param db_service: Инициализированный объект менеджера запросов к определенной базе данных.
                Передается в кастомные обработчики опционально.
            :param container_data: Хранилище данных (спарсеных).
        """

        # Защита от не инициализации раздела "steps":
        if not self.protocol:
            raise ValueError(
                f'Отсутствуют данные в протоколе для обработки документа ("steps"), значение: [{self.protocol}]'
            )

        print(self.log_print_part_2)

        try:
            # ==========================================================================================================
            # ================== II Цикл, II этап обработки эксель файла: поиск и обработка данных =====================
            # ==========================================================================================================

            for numb, steps in enumerate(self.protocol.steps, start=1):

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
                    processed_data=container_data,  # todo  Переместить или передавать в протокол!

                    # ------------------------------------------------- kwargs:
                    # Передаем класс для выполнения запросов к бд.
                    db_service=db_service,  # todo убрать - жесткая зависимость!
                    # todo  Переместить в протокол подключение и все классы
                    #  (db_service и подобные инициализировать в самих кастомных обработчиках).
                    # todo  нужно быть готовым к тому , что придется переписать ННП и др жестко привязанные обработчики.

                    file_name=self.filename
                )

                print(
                    f'\n'
                    '     ▶️ ------------------------------------- 5. Итог за шаг обработки:'
                )

                # Сохраняем результат в общий контейнер данных (хранит все результаты сбора данных по документу):
                self.save_data(
                    container_data=container_data,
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
