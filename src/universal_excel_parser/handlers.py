"""
    Модуль обработки маркеров документа (контурные точки для проверки рабочий области на предмет "съезда").
"""

# ---------------------------- Базовые:
from datetime import datetime
import re

# ---------------------------- Сторонние:
# from universal_excel_parser.excel_parser import ContourPoint

# -------------------------------- Локальные модули
from src.universal_excel_parser.custom_errors import MergedCellVerificationError


# ======================================================================================================================
class CellsHandlerCore:
    """
        Логика обработки и валидации ячейки в соответствии с шаблоном протокола.
    """

    def __init__(
            self,
            pattern: str | float | int | None | datetime,
            value_cell: str | float | int | None | datetime,
            cell_name: str,
            value_type: str,
            iter_number: int,
            is_merged: tuple[bool, bool] | None = None,  # todo !
    ):

        # todo Валидацию!!!

        self.pattern = pattern
        self.value_cell = value_cell
        self.cell_name = cell_name
        self.value_type = value_type
        self.is_merged = is_merged  # todo не до конца реализовано.
        self.iter_number = iter_number

        # Количество рекурсивных вызовов "self.check_cell()" (повторных попыток, после приведения типов данных):
        self.iteration_count: int = 0

        # ----------------------------------- Шаблоны логов:
        self.success_replace_type = (
            '\n'
            '            ✔️ Выполнено преобразование типа данных ячейки [{cell_name}] '
            'из {types},\n'  # "str" во "float"
            '               контроль: [{new_type}].'
        )

        self.success_search_by_inclusions = (
            '\n'
            f'            ✔️ Найдено соответствие шаблона и данных в ячейке [{cell_name}] через поиск в подстроке  '
            # 'из {types},\n'  # "str" во "float"
            # '               контроль: [{new_type}].'
        )

        self.error_replace_type = (
            '\n'
            '            ❌ Не удалось преобразовать значение ячейки [{cell_name}] с типом {types}:\n'
            '               {notes}.'
        )

    # -------------------------------------------------- Парсинг строк:

    @staticmethod
    def get_updated_log_pattern(log_pattern: str, keys: dict) -> str:
        """
            Универсальный метод вставки данных в заготовленные шаблоны.
            Позволяет передать опциональное количество параметров для выбранного шаблона.
            Избавляет от дублирования логов и позволяет сделать код расширяемым для дальнейших изменений.

            :param log_pattern: Шаблон лога.
            :param keys: Параметры для вставки.

            :return: Заполненный шаблон.
        """

        try:

            return log_pattern.format(**keys)

        except KeyError as e:
            raise KeyError(
                f"Недопустимый плейсхолдер в шаблоне лога. "
                f"Ключ '{e.args[0]}' отсутствует в переданных параметрах: {keys}. "
                f"Проверьте шаблон: '{log_pattern}'"
            )  # from e  from e — оставляет цепочку исключений для отладки.

        except ValueError as e:
            raise KeyError(f'Ошибка синтаксиса, шаблон битый: {e}')

    def search_by_inclusions(self, type_cell, value_cell, error_transcription):
        """
            Осуществляет поиск по подстроке и если есть совпадение выводит лог:
            :param error_transcription:
            :param type_cell:
            :param value_cell:
            :return:
        """

        # todo разный принцип: в первом случае преобразовываем а во втором зразу ищем соответствие \
        # пере придумать логику может быть сразу вытащить на верх?

        # Удаляет все последовательности пробельных символов (пробелы, табуляции, переносы строк и т.д.)

        if self.check_line_for_inclusions(self.pattern, value_cell):

            # Выводим лог об успехе:
            print(
                self.get_updated_log_pattern(
                    log_pattern=self.success_search_by_inclusions,
                    keys={'cell_name': self.cell_name}
                )
            )

            return True

        else:

            # Выводим лог об ошибке:
            print(
                self.get_updated_log_pattern(
                    log_pattern=self.error_replace_type,
                    keys={
                        'cell_name': self.cell_name,
                        'types': type_cell,
                        'notes': error_transcription,
                    }
                )
            )

            return False

    def validation_str_cell_for_pattern_float(self, value_cell_tmp: any):
        """
            Логика валидации, приведения ячейки со значением str к float.
        """

        migration_type = '"str" во "float"'

        try:

            # ---------------------- Логика обработки:

            print(
                '\n'
                '            🔻 Первый уровень обработки: прямая попытка -> to float'
            )

            # 1. Преобразуем в ожидаемый тип данных \
            # (здесь точно будет строка - проверка выше, None не возможно):
            new_value_cell = float(value_cell_tmp)

            # Выводим лог об успехе:
            print(
                self.get_updated_log_pattern(
                    log_pattern=self.success_replace_type,
                    keys={
                        'cell_name': self.cell_name,
                        'types': migration_type,
                        'new_type': type(new_value_cell),
                    }
                )
            )

        # Ошибка будет только если строка не числовая.
        except ValueError:

            print(
                '\n'
                '            🔻 Второй уровень обработки: попытка заменить запятые на точки и -> to float'
            )

            try:

                # 2/ Проверка на наличие запятых
                new_value_cell = float(value_cell_tmp.replace(",", "."))

                # Выводим лог об успехе:
                print(
                    self.get_updated_log_pattern(
                        log_pattern=self.success_replace_type,
                        keys={
                            'cell_name': self.cell_name,
                            'types': migration_type,
                            'new_type': type(new_value_cell),
                        }
                    )
                )

            except ValueError:

                print(
                    '\n'
                    '            🔻 Третий уровень обработки: попытка поиска в подстроке.'
                )

                # попытка поиска в подстроке/ без вызова рекурсии:
                return self.search_by_inclusions(
                    type_cell=str(type(value_cell_tmp)),
                    value_cell=value_cell_tmp,
                    error_transcription='поиск по подстроке не дал результатов, ячейка не содержит искомого значения.'
                )

        # Повторный прогон после преобразования:
        # Вызываем сому себя с новым значением:
        return self.check_cell(value_cell=new_value_cell)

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

    # @staticmethod
    # def normalize_string(string):
    #     """
    #         Нормализует исходную строку (очищает, приводит к нижнему регистру).
    #
    #         :param: String, Входящая строка.
    #
    #         * Логика:
    #
    #             1. str(string) - преобразует входной объект s в строку (на случай, если это не строка)
    #             2. re.sub(r'\s+', ' ', ...) - заменяет все последовательности пробельных символов \
    #                 (пробелы, табуляции, переносы строк и т.д.) на одинарные пробелы;
    #             3 .strip() - удаляет пробелы в начале и конце строки;
    #             4. .lower() - приводит строку к нижнему регистру.
    #
    #         :return: Нормализованная (очищенная, приведенная к нижнему регистру) строка.
    #     """
    #
    #     return re.sub(r'\s+', ' ', str(string)).strip().lower()

    def get_log_is_merged_cells(self) -> None:
        """
            Выводит в лог информацию о свойстве: "объединенная ячейка".
        """

        # Выполняем проверку только, если параметры были переданы:
        if self.is_merged:

            # Распаковка кортежа со свойствами 1) из протокола, 2) из файла:
            property_is_merged, value_is_merged = self.is_merged

            # Если в протоколе было передано значение True (по умолчанию False):
            if property_is_merged is True:

                # property_is_merged всегда будет только тру, False не проверяется:
                if property_is_merged != value_is_merged:
                    raise MergedCellVerificationError(
                        '\n'
                        f'         ❌ Ячейка [{self.cell_name}] не прошла проверку на свойство "объединена"! '
                        f'Контроль: [ожидаемое значение: {property_is_merged}, получено: {value_is_merged}] '
                    )
            else:

                # Всегда выводим в лог, если ячейка объединенная:
                if value_is_merged is True:
                    print(
                        '\n'
                        f'         ⚠️ Объединенная ячейка [{self.cell_name}]!'
                    )

    def check_line_for_inclusions(self, string_pattern: str, line: str) -> bool:
        """
            Проверка искомой строки на наличие вхождений шаблона (слова, фразы)
            в объекте поиска.

            :param string_pattern: Шаблон для поиска.
            :param line: Текст для поиска.
            :return: True | False (результат поиска)
        """

        # Нормализуем только строку для поиска
        return self.del_punctuation_and_space(string_pattern) in self.del_punctuation_and_space(line)

    def check_cell(self, value_cell: str | float | int | None | datetime = None) -> bool:
        """
            Проверка ячейки:

            1. Пробуем на точное соответствие (жесткий критерий поиска).
            2. Если не удается, пробуем методы трансформации (**) типов данных,
            поиск в подстроке после очистки объекта поиска (содержания ячейки)

               ** Осуществляет определение типа паттерна и найденной ячейки,
               в зависимости от шаблона осуществляет приведение типа данных к требуемому.

            from openpyxl.cell.cell import TYPE_STRING, TYPE_NUMERIC, TYPE_BOOL, TYPE_ERROR

            В openpyxl типы данных ячеек (cell.data_type) возвращаются не как строки,
            а как константы класса openpyxl.cell.cell.TYPE_*.

            Вот как это выглядит на практике:

                Основные типы данных в openpyxl (cell.data_type):

                Тип данных в Excel	        cell.data_type 	    Соответствующий Python-тип (cell.value)

                Число (целое/дробное)	'n' (TYPE_NUMERIC)	    int или float
                Текст (строка)	        's' (TYPE_STRING)	    str
                Булево значение	        'b' (TYPE_BOOL)     	bool
                Дата/Время	            'n' (TYPE_NUMERIC, но значение — datetime)	datetime.datetime
                Формула	                'f' (TYPE_FORMULA)	    Зависит от результата формулы
                Пустая ячейка	        'n' или None	        None
                Ошибка	                'e' (TYPE_ERROR)	    str (например, "#N/A")

            * Совместимость с Excel

                В Excel нет чёткого разделения между int, float и datetime — всё хранится как числа.
                openpyxl отражает эту логику.

                Экономия ресурсов
                Проверка cell.data_type быстрее, чем вызов isinstance() для каждого возможного типа.

                Работа с формулами
                Если ячейка содержит формулу (data_type == 'f'), то value может быть любого типа.
                data_type помогает понять, что это формула, а не готовое значение.

            *** Особенности:

                Если в Excel 28.0 -> 's' (TYPE_STRING), str. Правильно 28,0 -> 'n' (TYPE_NUMERIC), int или float.
                Если в Excel 28,0 -> 'n' (TYPE_NUMERIC), int, а в протоколе 28.0, float -> будет несоответствие!
        """

        # Промежуточный контейнер для управления логикой на основе содержания полученной ячейки:
        value_cell_tmp = value_cell if value_cell else self.value_cell

        # Получаем тип шаблона (тип к которому стремимся привести полученное значение из ячейки):
        pattern_type = type(self.pattern)
        value_cell_tmp_type: str | float | int | None | datetime = type(value_cell_tmp)

        # Все пустые и битые ячейки - назначаем None
        # value_cell_error_or_empty = None

        #
        preprocessing = (
            f'\n'
            f'            🔻 ------------------------------------- Пред обработка '
            f'--------------------------------------'
        )

        # --------------------------------------------------------------------------------------------------------------
        # ____________________________ Объединена ли ячейка:
        self.get_log_is_merged_cells()

        # ____________________________ 0. Предварительные проверки на ошибки в ячейках и пустоты:
        # Ошибка (TYPE_ERROR):
        if self.value_type == 'e':  # Например, "#N/A" cell.data_type == TYPE_ERROR

            print(preprocessing)
            print(f"В ячейке [{self.cell_name}] ошибка Excel: [{self.value_cell}], заменено на None.\n")
            value_cell_tmp = None

        # Если получена пустая строка, присваиваем None
        elif self.value_type == 's' and len(self.value_cell) == 0:

            print(preprocessing)
            print(f"В ячейке [{self.cell_name}] пустая строка: [{self.value_cell}], заменено на None.\n")
            value_cell_tmp = None

        # Справедливо для  int | float
        elif self.value_type == 'n' and self.value_cell == 0:
            print(preprocessing)
            print(f"            ✔️ В ячейке [{self.cell_name}] значение 0: [{self.value_cell}], заменено на None.\n")
            value_cell_tmp = None

        # # todo Как обрабатывать (TYPE_FORMULA) , проработать проверку, добавить параметр игнорирования
        # elif value_type == 'f':
        #     # print(f"В ячейке [{cell_name}] значение 0: [{value_cell}], заменено на None.")
        #     value_cell_tmp = None

        # todo Как обрабатывать datetime?
        # Если в ячейке Excel указана дата (например, 06.05.2025), то в openpyxl она будет представлена как:
        # cell.value: datetime.datetime(2025, 5, 6, 0, 0) (объект datetime).
        # isinstance(value_cell_tmp, datetime):

        # todo Когда не известный тип данных, проработать проверку всех типов (cell.data_type):

        # # ____________________________ Если пройдена первичная проверка, приступаем к детальной:
        # else:  # todo Ломало логику

        # Выводим в консоль количество попыток, что бы было видно число рекурсий:
        if self.iteration_count > 0:
            print(
                '\n'
                f'            🔄 Повторная попытка № {self.iteration_count} сравнения преобразованного значения '
                f'с шаблоном [итерация: {self.iteration_count + 1}] >>>'
            )

        # # Контроль
        # print(f'2 [{self.pattern}]')
        # print(f'3 [{value_cell_tmp}]')
        # print(f'4 [{isinstance(value_cell_tmp, pattern_type)}]')

        # ____________________________ I. Первичная проверка на соответствие типов данных: _________________________
        # Проверка соответствия типа данных значения ячейки на соответствие типу данных искомого значения:
        if isinstance(value_cell_tmp, pattern_type) and self.pattern == value_cell_tmp:
            # print("   ✅ Совпадение типов и значений!")

            # Выводим сообщение об успехе, только для повторных итераций:
            if self.iteration_count > 0:
                print(
                    '\n'
                    f'                  ✔️ Успешно!\n'
                )

            # Обнуляем счетчик попыток:
            self.iteration_count = 0

            return True

        # ----------------------------------- II. Если типы данных не соответствуют: -------------------------------
        else:

            # Количество рекурсивных вызовов (повторных попыток, после приведения типов данных):
            self.iteration_count += 1

            # "Типы не совпадают"
            # Все пустые значения (ошибки, 0, 0.00, "") - были преобразованы и если в конфиге указывалось ожидаемое
            # None, то в этом блоке их не должно быть!
            # По этому обработка будет только: str | int | float | bool

            print(
                f'\n'
                f'        🔻 ------------------------------------------'
                f'-----------------------------------------------------'
                # f'        ||'
            )

            print(  # todo маркера или шага протокола (обыграть для универсальности)
                '\n'
                f"        ⛔️ Для маркера #{self.iter_number} в ячейке [{self.cell_name}] "
                f"выявлено несоответствие ожидаемого типа данных\n"
                f"           [в протоколе: {pattern_type}], получено: [значение: {value_cell_tmp}],\n"
                f"           [типы данных: {value_cell_tmp_type}, (cell.data_type: {self.value_type})].\n"
            )
            # print(f'\n')
            print(
                '\n'
                f"            🔻 ------------------------------ Попытка преобразования типов "
                f"-------------------------------"
            )

            # ------------------------------- 1. Если получили ячейку None, то пропуск:
            if value_cell_tmp is None:

                print(
                    f"                  ❌ Ячейка [{self.cell_name}] пустая, "
                    f"[в протоколе: {pattern_type}], получено: [None]."
                    # '            '
                )

                return False

            # ------------------------------- 2. Если получили ячейку str вместо:
            elif self.value_type == 's':

                # Шаблон задан int:
                if pattern_type == int:

                    migration_type = '"str" в int'

                    try:

                        # Преобразуем в ожидаемый тип данных \
                        # (здесь точно будет строка - проверка выше, None не возможно):
                        new_value_cell = int(value_cell_tmp)

                    except ValueError:

                        # попытка поиска в подстроке/ без вызова рекурсии:
                        return self.search_by_inclusions(
                            type_cell=migration_type,
                            value_cell=value_cell_tmp,
                            error_transcription='строка не числовая, значение не валидно.'
                        )

                    # Повторный прогон после преобразования:
                    # Вызываем сому себя с новым значением:
                    return self.check_cell(value_cell=new_value_cell)

                # Шаблон задан float:
                elif pattern_type == float:

                    # Логика обработки вариаций значений ячейки под тип данных шаблона:
                    return self.validation_str_cell_for_pattern_float(value_cell_tmp=value_cell_tmp)

                elif pattern_type == bool:

                    migration_type = '"str" в "bool"'

                    if value_cell_tmp.lower() == "true":
                        new_value_cell = True

                    elif value_cell_tmp.lower() == "false":
                        new_value_cell = False

                    # todo Поиск в подстроке ?
                    # elif pass:

                    else:

                        # Выводим лог об ошибке:
                        print(
                            self.get_updated_log_pattern(
                                log_pattern=self.success_replace_type,
                                keys={
                                    'cell_name': self.cell_name,
                                    'types': migration_type,
                                    'notes': 'строка не "True" и не "False", значение не валидно.'
                                }
                            )
                        )

                        return False

                    if new_value_cell is True or new_value_cell is False:
                        # Выводим лог об успехе:
                        print(
                            self.get_updated_log_pattern(
                                log_pattern=self.success_replace_type,
                                keys={
                                    'cell_name': self.cell_name,
                                    'types': migration_type,
                                    'new_type': type(new_value_cell),
                                }
                            )
                        )

                    # Повторный прогон после преобразования:
                    # Вызываем сому себя с новым значением:
                    return self.check_cell(value_cell=new_value_cell)

                # Если строки не равны по содержанию, ищем в подстроке:
                elif pattern_type == str:

                    # попытка поиска в подстроке/ без вызова рекурсии:
                    return self.search_by_inclusions(
                        type_cell=str(type(value_cell_tmp)),
                        value_cell=value_cell_tmp,
                        error_transcription=(
                            'поиск по подстроке не дал результатов, ячейка не содержит искомого значения.'
                        )
                    )

                # todo дататайм!
                # проверяем тип значения

                # Если ожидали None, но получили строку:
                # Сравнение с типом None,  is None - некорректно проверяет,
                elif pattern_type == type(None):

                    # if len(value_cell_tmp) != 0:  Проверяется выше при старте обработки

                    error_transcription = 'строка содержит данные, ожидался None.'

                    # Выводим лог об ошибке:
                    print(
                        self.get_updated_log_pattern(
                            log_pattern=self.error_replace_type,
                            keys={
                                'cell_name': self.cell_name,
                                'types': '"str" в "None"',
                                'notes': error_transcription,
                            }
                        )
                    )

                    return False

                else:
                    raise TypeError(f"❗️ Непредвиденный тип данных для value_type == 's'")

            # ------------------------------- 3. Если получили ячейку bool вместо:
            elif self.value_type == 'b':

                # Преобразовать возможно только текст:
                # Если в протоколе строка, а в ячейке буль ('False'- False):
                if pattern_type == str:

                    migration_type = 'из "bool" в "str"'

                    # Преобразуем в ожидаемый тип данных:
                    new_value_cell = str(value_cell_tmp)

                    # Выводим лог об успехе:
                    print(
                        self.get_updated_log_pattern(
                            log_pattern=self.success_replace_type,
                            keys={
                                'cell_name': self.cell_name,
                                'types': migration_type,
                                'new_type': type(new_value_cell),
                            }
                        )
                    )

                    # Повторный прогон после преобразования:
                    # Вызываем сому себя с новым значением:
                    return self.check_cell(value_cell=new_value_cell)

                # Другие сценарии не возможны:
                else:
                    raise TypeError(f"❗️ Непредвиденный тип данных для value_type == 'b'")

            # ------------------------- 4. Если получили ячейку TYPE_NUMERIC (int | float | datetime | None) вместо:
            elif self.value_type == 'n':

                # Если шаблон int, то несоответствие может быть только среди float | datetime:
                if pattern_type == int:

                    migration_type = 'из "float" в "int"'

                    if value_cell_tmp_type == float:
                        # Преобразуем в ожидаемый тип данных
                        new_value_cell = int(value_cell_tmp)

                        # Выводим лог об успехе:
                        print(
                            self.get_updated_log_pattern(
                                log_pattern=self.success_replace_type,
                                keys={
                                    'cell_name': self.cell_name,
                                    'types': migration_type,
                                    'new_type': type(new_value_cell),
                                }
                            )
                        )

                        # Повторный прогон после преобразования:
                        # Вызываем сому себя с новым значением:
                        return self.check_cell(value_cell=new_value_cell)

                    # todo datetime!
                    # elif value_cell_tmp_type == datetime:
                    #     ...

                # Если шаблон float, то несоответствие может быть только среди int | datetime:
                elif pattern_type == float:

                    migration_type = 'из "int" во "float'

                    if value_cell_tmp_type == int:
                        # Преобразуем в ожидаемый тип данных
                        new_value_cell = float(value_cell_tmp)

                        # Выводим лог об успехе:
                        print(
                            self.get_updated_log_pattern(
                                log_pattern=self.success_replace_type,
                                keys={
                                    'cell_name': self.cell_name,
                                    'types': migration_type,
                                    'new_type': type(new_value_cell),
                                }
                            )
                        )

                        # Повторный прогон после преобразования:
                        # Вызываем сому себя с новым значением:
                        return self.check_cell(value_cell=new_value_cell)

                    # todo datetime!
                    # elif value_cell_tmp_type == datetime:
                    #     ..

                # todo datetime! Возможен ли будет шаблон шаблон datetime? преобразование на входе?
                # Если шаблон datetime, то несоответствие может быть только среди int | datetime:
                # elif pattern_type == datetime:
                #     ...

                # Ожидаем шаблон:
                elif pattern_type == str:

                    migration_type = 'из "int" в "str"'

                    if value_cell_tmp_type == int:

                        # Преобразуем в ожидаемый тип данных
                        new_value_cell = str(value_cell_tmp)

                        # Выводим лог об успехе:
                        print(
                            self.get_updated_log_pattern(
                                log_pattern=self.success_replace_type,
                                keys={
                                    'cell_name': self.cell_name,
                                    'types': migration_type,
                                    'new_type': type(new_value_cell),
                                }
                            )
                        )

                        # Повторный прогон после преобразования:
                        # Вызываем сому себя с новым значением:
                        return self.check_cell(value_cell=new_value_cell)

                    else:
                        raise TypeError(
                            f"Непредвиденный тип данных для value_type == 'n' "
                            f"/ pattern_type = str / value_cell_tmp_type = int"
                        )

                # Другие сценарии не возможны (Проверка типов на входе в протоколе):
                else:
                    raise TypeError(f"Непредвиденный тип данных для value_type == 'n'")
            else:
                raise TypeError(f'❗️ Непредвиденный тип данных value_type')
