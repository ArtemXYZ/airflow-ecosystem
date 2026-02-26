"""
    Инструмент срезов.

    Пример:

    slicer_df: DataFrameSlicer = DataFrameSlicer()

    patterns: list = [

        RangeBorders(
            name='info_about_contracts_2',  # delivery_basis
            top_line='2.1',
            bottom_line='3.1',
            bottom_offset=-3,
        ),
        RangeBorders(
            name='insurance_company_goods_3',  # number_contracts
            top_line='3.1',
            bottom_line='4.1',
            bottom_offset=-3,
        ),
        RangeBorders(
            name='insurance_company_ship_owners_4',
            top_line='4.1',
            bottom_line='5.1',
            bottom_offset=-3,
        ),
        RangeBorders(
            name='insurance_company_ship_owners_5',
            top_line='4.1',
            top_offset=1,
            bottom_line='5.1',
            bottom_offset=-3,
        ),
    ]


    for num, range_inst in enumerate(ranges_config, start=1):

        array_data: DataFrame | Series = self.slicer_df.get_array_data(
            file_df=file_df,
            range_inst=range_inst,
            num=num
        )
"""

# ---------------------------- Базовые:
import re

# ---------------------------- Сторонние:
import pandas as pd
from pandas import DataFrame, Series

# ---------------------------- Локальные:
from src.dataframe_slicer.custom_errors import *
from src.dataframe_slicer.borders import RangeBorders
from src.beauty_printer.color_patterns import ColorPrintPatterns


# # Установка параметров для отображения всех строк, столбцов и полной ширины ячеек
# pd.set_option('display.max_rows', None)
# pd.set_option('display.max_columns', None)
# pd.set_option('display.max_colwidth', None)  # Или конкретное число, например, 500
# pd.set_option('display.width', None)  # Чтобы таблица не переносилась по ширине[citation:3]

# ======================================================================================================================
class DataFrameSlicer:
    """
        Предназначение:
            Точечное извлечение данных с плавающей структурой
            (индексы меняются в каждом новом документе, ориентироваться можно только на стандартные заголовки).

        Принцип работы:
            Выполняет срезы данных в DataFrame  с помощью iloc[] по индексам или по текстовой метке
            (ищет в подстроке по всему DataFrame указанную метку, при нахождении передает в iloc[]
            индекс строки с искомой текстовой меткой).
    """

    LOG_BLANK = '❌ Получено недопустимое значение для "{0}" [{1}]!\n'

    # log_blank_params = 'Проверьте параметры [base: {0} // offset: {1}]]'

    @staticmethod
    def clean_df_on_escape_value(df: DataFrame) -> DataFrame:
        """
            Агрессивная очистка DataFrame для поиска.
        """

        df_clean = df.copy()

        # Заменяем ВСЕ проблемные значения
        problematic_values = {
            '\t': '',
            '\n': '',
            '\b': '',
            '\r': '',
            '\'': '',
            '"': '',
            '\\': '',
            '/': '',
        }

        # Заменяем все проблемные значения на пустые строки
        df_clean = df_clean.replace(problematic_values, regex=False)

        return df_clean

    @staticmethod
    def correct_headers_and_index_df(df: DataFrame, display_log: bool = False) -> DataFrame | Series:
        """
            Коррекция DataFrame после обрезки по номеру строки.
            Предполагается логика, где первая указанная строка становится заголовком.

            :return:
        """

        # Берём первую строку как заголовки:
        headers = df.iloc[0].tolist()

        # Удаление первой строки и сброс индекса:
        df = df.iloc[1:]  # reset_index(drop=True)

        # Явно задаём названия столбцов
        df.columns = headers

        return df

    @staticmethod
    def drop_nan_columns_df(df: DataFrame, display_log: bool = False) -> DataFrame | Series:
        """
            Удаляет столбцы, где имя колонки ['nan', 'none', ''].
            :param df: Исходный DataFrame.
            :param display_log: Флаг, указывающий на включение \ выключение print результатов работы.
            :return: Преобразованный DataFrame с очищенными колонками.
        """

        df = df.copy()

        if display_log:
            print(
                f"Список наименований столбцов исходного df:\n"
                f"{df.columns.tolist()}"
            )

        # 1. Удаляем проблемные колонки
        cols_to_keep = [
            col for col in df.columns
            if str(col).strip().lower() not in ['nan', 'none', ''] and not pd.isna(col)
        ]

        df = df[cols_to_keep]

        if display_log:
            print(
                f"Список столбцов df после удаления столбцов с названием NaN:\n"
                f"{df.columns.tolist()}"
            )

        return df

    @staticmethod
    def _drop_nan_columns_df(df: DataFrame, display_log: bool = False) -> DataFrame | Series:
        """
            Удаляет столбцы, где вся колонка пустая.
            :param df: Исходный DataFrame.
            :param display_log: Флаг, указывающий на включение \ выключение print результатов работы.
            :return: Преобразованный DataFrame с очищенными колонками.
        """

        df = df.copy()

        if display_log:
            print(
                f"Список наименований столбцов исходного df:\n"
                f"{df.columns.tolist()}"
            )

        # 1. Удаляем проблемные колонки
        df = df.dropna(axis=1, how='any')

        if display_log:
            print(
                f"Список столбцов df после удаления столбцов с названием NaN:\n"
                f"{df.columns.tolist()}"
            )

        return df

    @staticmethod
    def del_punctuation_and_space(string: str) -> str:
        """
            Очистка строки от запятых, точек, последовательности пробельных символов.

            Подготовка строки для поиска подстроки.

            :param string: Входная строка необработанная.
            :return: Подготовленная строка для анализа.
        """

        # Удаляем все запятые и точки:
        no_punctuation = re.sub("[,.]", "", str(string))

        # Удаляем все последовательности пробелов (включая \t, \n):
        del_space = re.sub(r'\s+', '', no_punctuation)

        return del_space.lower()

    def check_line_for_inclusions(self, string_pattern: str, line: str) -> bool:
        """
            Проверка искомой строки на наличие вхождений шаблона (слова, фразы)
            в объекте поиска.

            :param string_pattern: Шаблон для поиска.
            :param line: Текст для поиска.
            :return: True | False (результат поиска)
        """

        return self.del_punctuation_and_space(string_pattern) in self.del_punctuation_and_space(line)

    def check_name_column_and_rename(self, df: DataFrame, new_columns: dict, display_log: bool = False) -> DataFrame:
        """
            Осуществляет проверку правильности имен колонок DataFrame, пытаясь получить доступ к ним по имени.
        """

        df = df.copy()

        to_rename_old_columns_name: dict = {}

        # Наименования колонок до преобразования:
        old_columns_name = df.columns.tolist()

        # ------------------------------------------- 1. Старт обработки:
        # Берем имена колонок в исходном виде:
        for column_name_old in old_columns_name:

            # Если попалась колонка с наименованием 'nan':
            if str(column_name_old) == 'nan':
                continue

            # 1. Очищаем:
            clean_column_name_old = str(column_name_old).lower().strip()

            # print('\n')
            # print('clean_column_name_old', clean_column_name_old)
            # print('new_columns', new_columns)
            # print('\n')

            # Или если ключи могут быть не только строками:
            # normalized_new_columns = {str(k).lower().strip(): v for k, v in new_columns.items()}
            # print(normalized_new_columns)

            try:

                # todo: Если передан ограниченный список полей для переименования - будет ошибка!
                #  НУжно корректировать логику!
                # Пробуем найти в шаблоне по прямому доступу:
                new_column_name = new_columns[clean_column_name_old]

                # # Находит ключ по значению (только первый найденный)
                # key = next((k for k, v in new_columns_name.items() if v == clean_column_name_old), None)

                # Если доступ есть (наименование колонки полностью соответствует шаблону)
                # - собираем новый словарь соответствия старых и новых значений:
                to_rename_old_columns_name[column_name_old] = new_column_name
            except KeyError:

                if display_log:
                    print(
                        f"⚠️ Наименование колонки [{column_name_old}] не соответствует шаблону, "
                        f"возможно содержит пробелы или другие символы!\n"
                        f"Будет выполнен поиск по подстроке."
                    )

                # Перебираем ключи в шаблоне:
                for key, value in new_columns.items():

                    # Поиск по подстроке.
                    bool_ = self.check_line_for_inclusions(
                        string_pattern=key,
                        line=clean_column_name_old
                    )

                    if bool_:
                        to_rename_old_columns_name[column_name_old] = value  # new_column_name
                        break

                else:

                    if display_log:
                        print(
                            f"⚠️ Имена всех колонок в DataFrame: [{old_columns_name}]."
                        )

                    raise RenameColumnDFError(
                        f"Не удалось выполнить переименование колонки [{column_name_old}] DataFrame. "
                        f"Причины: ожидаемые имена колонок не найдены, вероятно, срез по DataFrame выполнен с ошибкой "
                        f"(не соответствует ожидаемому диапазону)."
                    )

        # ------------------------------------------- 2. Переименовываем колонку в требуемое имя.
        return df.rename(columns=to_rename_old_columns_name)  # , inplace=True

    @staticmethod
    def get_index_line_for_inclusions(string_pattern: str, df: DataFrame, borders: dict | None = None) -> int | None:
        """
            Поиск индекса строки через поиск по подстроке в DataFrame по всем ячейкам, начиная с указанной строки.

            : param borders: Все границы, кроме нижней, с учетом валидаций и смещений.
                Предотвращает поиск выше верхнего предела, во избежание получения некорректного нижнего индекса.
        """

        # todo Сделать возможность поиска нижней границы начиная после индекса верхней, а не с начала DF!

        if borders:  # todo Сделать флаг, что отключает эту логику (даст возможность искать по всему DF)
            # Ищем только в части DataFrame, ограниченным значениями borders:
            search_df = df.iloc[
                        borders['index_top']: None,
                        borders['index_left']: borders['index_right'],
                        ]
        else:
            search_df = df

        # Очистка данных от управляющих символов:
        search_df = DataFrameSlicer.clean_df_on_escape_value(search_df)

        # Преобразуем DataFrame в Series и ищем подстроку:
        stacked = search_df.astype(str).stack()
        mask = stacked.str.contains(string_pattern, case=False, na=False, regex=True)

        if not mask.any():
            raise SearchIndexDfError(
                f'❌ Поиск индекса строки по подстроке [{string_pattern}] '
                f'в DataFrame (документе) завершился неудачей!'
            )

        # Возвращаем индекс первой строки, где найдена подстрока:
        return stacked[mask].index[0][0]

    @staticmethod
    def _calculate_value(base_value: int | None, offset: int | None) -> int | None:
        """
            Вычисляет значение с учетом смещения, корректно обрабатывая значения по умолчанию - int | None.

            Замена вместо:

            # Учет смещений (учитываются значения по умолчанию None):
            valid_range_params: dict = {
                'index_top':
                    top_line + top_offset
                    if top_line is not None and top_offset is not None
                    else top_line or top_offset,

                'column_left':
                    left_column + left_offset
                    if left_column is not None and left_offset is not None
                    else left_column or left_offset,

                'column_right':
                    right_column + right_offset
                    if right_column is not None and right_offset is not None
                    else right_column or right_offset,

                'index_bottom':
                    bottom_line + bottom_offset
                    if bottom_line is not None and bottom_offset is not None
                    else bottom_line or bottom_offset,
            }

            # 2
            if base_value is None:
                return offset

            if offset is None:
                return base_value

            return base_value + offset

            # 3
            if base_value is not None and offset is not None:
                return base_value + offset
            else:
                if base_value is not None and base_value >= 0:
                    return base_value
                else:
                    return offset

        """

        return base_value + offset if base_value is not None and offset is not None else base_value or offset

    def get_params_for_iloc(self, file_df: DataFrame, range_inst: RangeBorders) -> dict:
        """
            Подготовка параметров среза данных DataFrame по указанным параметрам границ

            Параметры валидации:

            1. Исходные границы не могут быть < 0, нижняя и правая == 0.
            2. После применения offset верхняя граница и левая не могут быть меньше 0.
            2. Сумма верхнего индекса и нижнего (левого и правого) не могут быть <= 0
            (если по умолчанию None для противоположной границы, проверяем только левую или верхнюю).

            # Сначала ищем истинный (с поправкой) индекс верхнего предела, после ищем низ по подстроке, применяем офсет.


            :param range_inst: Диапазон среза.
            :param file_df: Содержание документа в DataFrame.
            :return: Уточненные параметры среза
        """

        # index_frame = file_df.index

        _top_offset = range_inst.top_offset
        _bottom_offset = range_inst.bottom_offset
        _left_offset = range_inst.left_offset
        _right_offset = range_inst.right_offset

        _left_column = range_inst.left_column
        _right_column = range_inst.right_column
        _top_line = range_inst.top_line
        _bottom_line = range_inst.bottom_line

        # 1. ====================================================== Вычисление top_line:
        # Поиск индекса по подстроке, если передана строка:
        raw_index_top = self.get_index_line_for_inclusions(
            string_pattern=_top_line,
            df=file_df
        ) if range_inst.check_is_str_top_line() else _top_line

        # 1. ---------------------------------- Коррекция:
        index_top = self._calculate_value(raw_index_top, _top_offset)

        # 2. ---------------------------------- Валидация:
        if index_top is not None and index_top < 0:
            raise ValueIndexError(
                self.LOG_BLANK.format('index_top', index_top) +
                f'Верхняя граница не может быть меньше 0.\n'
                f'Вычисленные параметры [index_top: {index_top}]'
            )

        # 2. ====================================================== Вычисление left_column:
        # 1. ---------------------------------- Коррекция:
        index_left = self._calculate_value(_left_column, _left_offset)

        # 2. ---------------------------------- Валидация:
        if index_left is not None and index_left < 0:
            raise ValueIndexError(
                self.LOG_BLANK.format('index_left', index_left) +
                f'Левая граница не может быть меньше 0.\n'
                f'Вычисленные параметры [index_left: {index_left}]'
            )

        # 3. ====================================================== Вычисление right_column:
        # 1. ---------------------------------- Коррекция:
        index_right = self._calculate_value(_right_column, _right_offset)

        # 2. ---------------------------------- Валидация:
        if index_right is not None:
            _tmp_index_left = 0 if index_left is None else index_left

            # Преобразуем отрицательный индекс в абсолютный относительно конца колонок:
            total_columns = len(file_df.columns)
            _tmp_index_right = total_columns + index_right  # -1 становится total_columns-1

            if _tmp_index_right <= _tmp_index_left:
                raise ValueIndexError(
                    self.LOG_BLANK.format('index_right', index_right) +
                    f'Правая граница не может быть меньше или равна 0.\n'
                    f'Вычисленные параметры [index_left: {_tmp_index_left} // index_right: {_tmp_index_right}]'
                )

        # ================== Упаковка валидных результатов (зависимость для корректного вычисления нижней границы)
        valid_indexes: dict = {
            'index_top': index_top,
            'index_left': index_left,
            'index_right': index_right,
        }
        # ==================

        # 4. ====================================================== Вычисление bottom_line:
        # Дополнительно передаются границы среза выше полученные, что бы обеспечить поиск подстроки \
        # в заданных границах, иначе - поиск по всему DataFrame, что может повлиять на корректность \
        # определения индексов:
        raw_bottom_line = self.get_index_line_for_inclusions(
            string_pattern=_bottom_line,
            df=file_df,
            borders=valid_indexes
        ) if range_inst.check_is_str_bottom_line() else _bottom_line

        # 1. ---------------------------------- Коррекция:
        index_bottom = self._calculate_value(raw_bottom_line, _bottom_offset)

        # 2. ---------------------------------- Валидация:
        if index_bottom is not None:
            _tmp_index_top = 0 if index_top is None else index_top

            # Преобразуем отрицательный индекс в абсолютный относительно конца DataFrame
            total_rows = len(file_df)
            _tmp_index_bottom = total_rows + index_bottom  # -1 становится total_rows-1

            if _tmp_index_bottom <= _tmp_index_top:
                raise ValueIndexError(
                    self.LOG_BLANK.format('index_bottom', index_bottom) +
                    f'Нижняя граница не может быть меньше нижней или равной 0.\n'
                    f'Вычисленные параметры [index_top: {_tmp_index_top} // index_bottom: {_tmp_index_bottom}]'
                )

        valid_indexes['index_bottom'] = index_bottom

        return valid_indexes

    def _get_valid_rows_for_delete_core(self, df: DataFrame, total_rows: int, rows_for_delete: int) -> int:
        """
            Основная логика проверки допустимости границ индексов строк.
            :return: Возвращает истинный индекс на основе относительного.
        """

        if total_rows < abs(rows_for_delete):  # Нулевой индекс можно удалять, равенство допустимо.
            raise ValueIndexError(
                self.LOG_BLANK.format('rows_for_delete', rows_for_delete) +
                f'Количество строк в DataFrame [{total_rows}] меньше указанного индекса. '
            )

        return df.index[rows_for_delete]

    def get_valid_rows_for_delete(
            self,
            df: DataFrame,
            range_inst: RangeBorders
    ) -> int | list[int]:
        """
            Проверка допустимости значений индексов строк заданных к удалению.

            Индексы строк задаются порядковым номером после извлечения из основного DataFrame и являются относительными.
            Это сделано для того, что бы не пришлось выполнять сброс индекса, если он вдруг нужен, а так же для того
            что бы проверить допустимые значения, привязываясь к существующим индексам.
        """

        rows_for_delete = range_inst.rows_for_delete

        if rows_for_delete is not None:

            # total_columns = len(df.columns)
            total_rows = len(df)
            row_indexes = df.index.values

            if isinstance(rows_for_delete, int):
                _indexes = self._get_valid_rows_for_delete_core(df, total_rows, rows_for_delete)
            else:  # -> list
                _indexes = [
                    self._get_valid_rows_for_delete_core(df, total_rows, _row_index)
                    for _row_index in rows_for_delete
                ]

            if range_inst.display_log:
                print(
                    ColorPrintPatterns.BACK_LIGHTBLACK +
                    f'Относительные индексы df (rows_for_delete): [{rows_for_delete}]'
                )
                print(ColorPrintPatterns.BACK_LIGHTBLACK + f'Истинные индексы df: [{row_indexes}]')
                print(ColorPrintPatterns.BACK_LIGHTBLACK + f'Истинные индексы df под удаление: [{_indexes}]')

            return _indexes

    def get_transform_df(
            self,
            file_df: DataFrame,
            range_inst: RangeBorders,
    ) -> DataFrame | Series:
        """
            Применение трансформаций в соответствии с конфигом.
        """

        # ---------------------------------------------------
        # result = result.index.drop() ? Для расширения...

        # Флаг удаления нулевых колонок:
        if range_inst.drop_null_columns:
            file_df = self.drop_nan_columns_df(df=file_df, display_log=range_inst.display_log)

        # Флаг удаления нулевых строк:
        if range_inst.drop_null_rows:

            # Заменяем строковые 'NaN':
            # file_df = file_df.replace([
            #     'NaN', 'nan', 'N/A', 'NA', '#Н/Д'
            #     'null', '', ' ', 'None', 'NaT',
            #     'NULL', '(пусто)'
            # ], None)  # , inplace=True

            file_df = file_df.dropna(how='all')  # Удаляем строки, где ВСЕ значения NaN:

            if range_inst.display_log:
                print('Пустой DataFrame!') if file_df.empty else print(f'Размер DataFrame {file_df.shape}!')

        # Если переданы значения для удаления строк:
        if range_inst.rows_for_delete is not None:

            rows_for_delete = self.get_valid_rows_for_delete(df=file_df, range_inst=range_inst)
            file_df = file_df.drop(rows_for_delete, axis=0)

            # Новые имена для переименования колонок (если не переданы - останутся старые):
        if range_inst.new_column_names:
            file_df = self.check_name_column_and_rename(
                df=file_df,
                new_columns=range_inst.new_column_names,
                display_log=range_inst.display_log
            )

        # Флаг сброса индексов (Обязательно последним в цепочке преобразований):
        if range_inst.reset_index:
            file_df = file_df.reset_index(drop=True)

        return file_df

    def get_array_data(
            self,
            file_df: DataFrame | Series,
            range_inst: RangeBorders,
            num: int | None = None,
    ) -> DataFrame | Series:
        """
            Получение массива данных из DataFrame по указанным границам (выполнение среза по данных
            Выполнение среза исходя из указанных границ:
            Верхняя граница всегда имеется по умолчанию.


            df.iloc[строки, столбцы]


            # Несколько ячеек
            df.iloc[1:3, 0:2]  # подматрица строк 1-2, столбцы 0-1

            # Все строки, первые 3 столбца
            df.iloc[:, :3]

            # Последние 2 строки, все столбцы
            df.iloc[-2:, :]

            # Каждая вторая строка
            df.iloc[::2, :]


            # Состав полей:
            valid_range_params: dict = {
                'name': range_inst.name,
                'index_top': top_line + top_offset,
                'column_left': left_column + left_offset,
                'column_right': right_column + right_offset,
                'index_bottom': bottom_line + bottom_offset,
            }

            :param range_inst: Диапазон среза.
            :param file_df: Содержание документа в DataFrame.
            :param num: Порядковый номер self.patterns (список диапазонов на извлечения).
        """

        num_variants: str = f', №[{num}].' if num else ''

        try:
            range_params: dict = self.get_params_for_iloc(file_df=file_df, range_inst=range_inst)

            if range_inst.display_log:
                print('valid_indexes', range_params)

        except (SearchIndexDfError, ValueIndexError) as e:
            raise RangeDFError(
                f'❌ Ошибка, переданы невалидные параметры диапазона для извлечения данных в DataFrame! '
                f'Имя диапазона [{range_inst.name}]'
                f'{num_variants}.'
                f'Подробности [{e}]'
            )

        result_tmp: DataFrame | Series = file_df.iloc[
                                         range_params['index_top']: range_params['index_bottom'],
                                         range_params['index_left']: range_params['index_right'],
                                         ]
        # print('Индекс', range_params)
        # print(f'Исходный DataFrame:')
        # print(file_df)
        if result_tmp.empty:
            # print('Когда неверный индекс', range_params)
            # todo {'index_top': 26, 'index_left': None, 'index_right': None, 'index_bottom': 25}
            #  обработать выброс ошибки если index_top': 26, 'index_bottom': 25!

            # print(f'Исходный DataFrame:')
            # print(file_df)
            raise RangeDFError(
                f"❌ Не удалось извлечь данные из документа по текстовым меткам - получен пустой DataFrame."
                f"Диапазон [{range_inst.name}]."
            )

        result: DataFrame | Series = self.correct_headers_and_index_df(df=result_tmp)

        return self.get_transform_df(file_df=result, range_inst=range_inst)
