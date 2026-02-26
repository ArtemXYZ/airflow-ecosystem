"""
    Модуль содержит логику обработки документа эксель.
"""

# ---------------------------- Базовые:
from datetime import datetime

# ---------------------------- Сторонние:
from src.validators.validator import Validator
from src.universal_excel_parser.base_handlers import CellHandlerBase


# ======================================================================================================================
# todo Переделать позже на пайдентик модель
class ContourPoint:
    """
        Класс является контейнером инструкций для поиска контурной точки в документе.
        Такая точка является маркером соответствия макета изначально заданной формы.
        В ходе обработки файла на первом этапе осуществляется поиск контурных точек, что обеспечивает валидацию макета
        на предмет "съезда" с заданных позиций ключевых полей.
    """

    def __init__(
            self,

            # Координаты искомой ячейки в документе (например, "A1"):
            target_cell_name: str,

            # Шаблон для проверки на соответствие (например, "период отчета"):
            pattern: str | int | float | None | datetime,

            # Проверка на свойство "объединенная ячейка":
            is_merged: bool = False,
    ):
        # Инструмент валидации:
        self.valid: Validator = Validator()

        # Валидация:
        self.valid.validator(target_cell_name, str)
        self.valid.validator(pattern, str | int | float | None | datetime)

        # Параметры:
        self.target_cell_name = target_cell_name
        self.pattern = pattern
        self.is_merged = is_merged

    def __str__(self):
        return f'{self.__class__.__name__}: {self.__dict__}'

    def __repr__(self):
        return f'{self.__class__.__name__}: {self.__dict__}'


class StepPoint:
    """
        Класс является контейнером инструкций для одного "шага" обработки файла.

        Задаёт шаблон отдельного шага при парсинге excel-документа, через набор обязательных параметров.
        Каждый такой отдельный шаг выполняет функцию директивы (конкретного набора инструкций по действию):
        что и где обрабатывать, как обрабатывать, чем обрабатывать (способы и методы обработки),
        как обрабатывать ошибку, какое сообщение выводить в интерпретацию ошибки и др.
        Совокупность таких шагов - есть протокол парсинга.
    """

    def __init__(
            self,

            # Координаты искомой ячейки в документе (например, "A1"):
            target_cell_name: str,  # Или колонку column

            # 1-й параметр смежная слева или справа (left_or_right):
            lr_marker: ContourPoint,  # todo -> None

            # 2-й параметр смежная сверху или снизу (top_or_bottom):
            tb_marker: ContourPoint,   # todo -> None

            # Метод обработки (ссылка на метод для обработки конкретной ячейки):
            method: CellHandlerBase,

            # Текстовый идентификатор (шага обработки):
            title: str = None,
    ):
        # Инструмент валидации:
        self.valid: Validator = Validator()

        # Валидация:

        self.valid.validator(target_cell_name, str)
        self.valid.validator(lr_marker, ContourPoint)
        self.valid.validator(tb_marker, ContourPoint)
        self.valid.validator(method, CellHandlerBase)
        self.valid.validator(title, str)

        # Параметры:

        self.target_cell_name = target_cell_name

        self.lr_marker = lr_marker
        self.tb_marker = tb_marker

        self.method = method
        self.title = title
        
        # self.error_msg = error_msg

        # # Контейнер параметров для 1-го шага обработки документа при парсинге документа:
        # self.command_container: dict = {
        #     'mode': self.mode,
        #     'source': self.source,
        #     'pattern': self.pattern,
        #     'method': self.method,
        #     # 'error_msg': self.error_msg
        # }

    # def __str__(self):
    #     # f' {vars()}'
    #
    #     return self.command_container
    #
    # def __repr__(self) -> str:
    #     return f'{self.__class__.__name__}. Протокол парсинга: {self.command_container}'

    def __str__(self):
        return f'{self.__class__.__name__}: {self.__dict__}'

    def __repr__(self):
        return f'{self.__class__.__name__}: {self.__dict__}'


class ParsingSheetProtocol:  # todo создать WbProtocol
    """
        Класс является контейнером совокупности инструкций, "шагов" по обработке файла, реализуя протокол обработки.
        Протокол декларирует порядок, способы и методы обработки (см. подробнее в описании ParsingCommand).
        Парсер интерпретирует их в инструкции, что позволяет использовать универсальное ядро обработки,
        а частную логику задавать индивидуально для каждого проекта.

        :param steps: I. Список контурных точек для проверки на первом этапе.
        :param markers: II. Список шагов обработки документа.
        :param sheet_name: III. Указание конкретного листа, если не указан то будет обработан # todo !?
    """

    def __init__(
            self,
            steps: list[StepPoint],  # = None
            markers: list[ContourPoint] = None,
            sheet_name: str | None = None,
    ):

        self.valid: Validator = Validator()
        self.valid.validator(markers, list | None)
        self.valid.validator(steps, list)
        self.valid.validator(sheet_name, str | None)

        self.markers = [] if markers is None else markers
        self.steps = steps
        self.sheet_name = sheet_name

        self.protocol_data = {
            "markers": self.markers,
            "steps": self.steps,
            "sheet_name": self.sheet_name,
        }

    # todo добавить методы добавления или удаления параметров протокола

    def __str__(self):
        return f'Протокол парсинга: {self.protocol_data}'

    def __repr__(self):
        return f'{self.__class__.__name__}. Протокол парсинга: {self.protocol_data}'
