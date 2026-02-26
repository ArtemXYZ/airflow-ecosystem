"""
    Модуль содержит набор классов с различными методами валидации.
"""


class Validator:
    """
        Класс содержит набор различных методов валидации.
    """

    def __init__(self):
        pass

    @staticmethod
    def validator(value: any, *check_type: type[any]) -> None:
        """
            *** Функция валидации аргументов. ***
        """

        if not isinstance(value, check_type):
            raise TypeError(f'Недопустимый тип данных: "{type(value).__name__}", для аргумента: "{value}".')

    def __str__(self):
        return f'{self.__class__.__name__}: {self.__dict__}'

    def __repr__(self):
        return f'{self.__class__.__name__}: {self.__dict__}'
