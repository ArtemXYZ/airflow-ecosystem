"""
    Параметры границ среза.
"""

# ---------------------------- Базовые:
# ---------------------------- Сторонние:
# ---------------------------- Локальные:
from src.validators.validator import Validator


# ======================================================================================================================
class RangeBorders:
    """
        Параметры границ среза.

        Класс описывает свойства используемые в дальнейшей обработке, для удобного и гибкого извлечения
        целевых участков DataFrame.

        Справочно:
            Pandas понимает None в iloc как:
                None в начале среза = "от начала"
                None в конце среза = "до конца"
                None:None = "весь диапазон"

        :param reset_index: Флаг сброса индексов.
        :param drop_null_columns: Флаг удаления нулевых колонок.
        :param drop_null_rows: Флаг удаления нулевых строк.
        :param new_column_names: Новые имена для переименования колонок (если не переданы - останутся старые).
        :param display_log: Флаг для вывода промежуточной информации о преобразованиях.

        Next version:
            add:
                - param postfix_drop_rows: Удаление строк через явные параметры после
                    (выполняется после всех авто преобразований).
                - param postfix_drop_columns: Аналогично.
    """

    def __init__(
            self,
            # ----------------------------------
            name: str,
            # ----------------------------------
            top_line: str | int,
            top_offset: int | None = None,
            # ----------------------------------
            left_column: int | None = None,
            left_offset: int | None = None,
            # ----------------------------------
            right_column: int | None = None,
            right_offset: int | None = None,
            # ----------------------------------
            bottom_line: str | int | None = None,
            bottom_offset: int | None = None,
            # ----------------------------------
            reset_index: bool = False,
            drop_null_columns: bool = False,
            drop_null_rows: bool = False,
            # ----------------------------------
            rows_for_delete: int | list[int] | None = None,
            # columns_for_delete: int | list[int] | None = None,
            # ----------------------------------
            new_column_names: dict | None = None,
            # ----------------------------------
            display_log: bool = False,
    ):
        self.validr = Validator()

        self.name = name
        # ---------------------------------- Borders & Offsets:

        # ---------------------------------- Start Range
        self.top_line = top_line if not self.validr.validator(top_line, str | int) else ...
        self.top_offset = top_offset if not self.validr.validator(top_offset, int | None) else ...
        # ----------------------------------
        self.left_column = left_column if not self.validr.validator(left_column, int | None) else ...
        self.left_offset = left_offset if not self.validr.validator(left_offset, int | None) else ...

        # ---------------------------------- End Range
        self.right_column = right_column if not self.validr.validator(right_column, int | None) else ...
        self.right_offset = right_offset if not self.validr.validator(right_offset, int | None) else ...
        # ----------------------------------
        self.bottom_line = bottom_line if not self.validr.validator(bottom_line, str | int | None) else ...
        self.bottom_offset = bottom_offset if not self.validr.validator(bottom_offset, int | None) else ...

        # ---------------------------------- Flags
        self.reset_index = reset_index if not self.validr.validator(reset_index, bool) else ...

        self.drop_null_columns = drop_null_columns \
            if not self.validr.validator(drop_null_columns, bool) else ...

        self.drop_null_rows = drop_null_rows if not self.validr.validator(drop_null_rows, bool) else ...
        self.display_log = display_log if not self.validr.validator(display_log, bool) else ...

        # ---------------------------------- Transform
        self.rows_for_delete = rows_for_delete \
            if not self.validr.validator(rows_for_delete,  int | list | None) else ...

        self.new_column_names = new_column_names \
            if not self.validr.validator(new_column_names,  dict | None) else ...

    def check_is_str_top_line(self) -> bool:
        """
            Указывает на тип переданной границы - строка, вместо индекса строки.
            Это означает, что необходимо выполнить поиск индекса строки по
            переданному значению (поиск по подстроке во всем документе).
        """

        return isinstance(self.top_line, str)

    def check_is_str_bottom_line(self) -> bool:
        """
            Указывает на тип переданной границы - строка, вместо индекса строки.
            Это означает, что необходимо выполнить поиск индекса строки по
            переданному значению (поиск по подстроке во всем документе).
        """

        return isinstance(self.bottom_line, str)

    # @property
    # def borders_is_str(self) -> bool | None:
    #     """
    #         Проверяет заданы ли границы массива текстовыми метками.
    #         Если обозначены текстом, означает, что необходимо выполнять поиск индекса строки по подстроке.
    #         Класс явно передает свойство о том, что хотя бы одна из границ: верхняя или нижняя  \
    #         не заданы явно индексом и подлежат определению через поиск переданного текста в подстроке
    #         по всему документу.
    #     """
    #
    #     return self.check_is_str_top_line() or self.check_is_str_bottom_line()
    #
