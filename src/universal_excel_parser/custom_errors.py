"""
    Кастомные исключения.
"""


# ======================================================================================================================
class BaseExcelParserError(Exception):
    def __init__(self, message, data: dict = None):
        super().__init__(message)
        self.data: dict = data or {}


class SheetNameError(BaseExcelParserError):
    """
        Ошибка! Неудачная попытка извлечения листа Эксель (Worksheet from openpyxl):
        соответствие по указанному имени листа не было найдено в Workbook.
    """
    pass


class CustomCellHandlerError(BaseExcelParserError):
    """
        Единая ошибка для всех кастомных обработчиков:

        Предназначена для перехвата именно ошибок обработки содержания документа,
        Такая логика позволяет четко идентифицировать причину ошибок и управлять поведением программы.
        В данном случае это используется для записи различного типа ошибок в разные таблицы.
    """
    pass


class CustomCellHandlerWarning(BaseExcelParserError):
    """
        Ошибка - предупреждение:

        Предназначена для перехвата именно ошибок обработки содержания документа, которые пишутся в отдельную
        таблицу предупреждений, файл пропускается в приемку.
    """
    pass


class PositionCellByVerticalAxisError(BaseExcelParserError):
    """
        * Исключение:

            Контроль положения искомой ячейки по вертикальному маркеру не пройден:
            структура документа нарушена.
    """
    pass


class PositionCellByHorizontalAxisError(BaseExcelParserError):
    """
        * Исключение:

            Контроль положения искомой ячейки по горизонтальному маркеру не пройден:
            структура документа нарушена.
    """
    pass


class VerificationTargetCellPositionError(BaseExcelParserError):
    """
        Исключение для ErrorPositionCellByHorizontalAxis и ErrorPositionCellByVerticalAxis
    """
    pass


class SearchMarkerError(BaseExcelParserError):
    """
        Ошибка контроля (проверки) маркера смещения: (не найдена контурная точка).
    """
    pass


class MarkersInspectionError(BaseExcelParserError):
    """
        Ошибка контроля маркеров: (f'🆘 Проверка "маркеров смещения" не пройдена).
    """
    pass


class UnexpectedMarkersInspectionError(BaseExcelParserError):
    """
        Неожиданная ошибка в ходе контроля маркеров:
        (f'🆘 Проверка "маркеров смещения" завершилась непредвиденной ошибкой).
    """
    pass


class UnexpectedVerificationTargetCellPositionError(BaseExcelParserError):
    """
        Ошибка (f'🆘 Обработка документа в соответствии с протоколом завершилась непредвиденной ошибкой).
    """
    pass


class MergedCellVerificationError(BaseExcelParserError):
    """
        Ошибка (f'🆘 Ошибка проверки на свойство объединенной ячейки).
    """
    pass


class AccessErrorToSheet(BaseExcelParserError):
    """
        Ошибка (f'🆘 Ошибка доступа к данным в файле: лист защищен паролем.).
    """
    pass


class ParsedCellDataNotFoundError(BaseExcelParserError):
    """
        Ошибка (f'🆘 Ошибка извлечения данных ячейки из результатов парсинга документа.).
    """
    pass


class ParsingContainerEmptyError(BaseExcelParserError):
    """
        Ошибка (f'🆘 контейнер с результатами парсинга документа пустой.).
    """
    pass
