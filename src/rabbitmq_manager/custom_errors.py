"""
    Набор кастомных исключений для управления логикой при обработке сообщений из очереди.
    В RabbitmqManager уже имеется логика перехвата данных ошибок.
    Импортируйте данные объекты, если необходимо реализовать проверки в дочернем классе MessageHandlerBase.
"""


# ======================================================================================================================
class ValueKeyError(Exception):
    pass


class EmptyMessageError(Exception):
    pass


class NotJsonError(Exception):
    pass


class SuccessFalseError(Exception):
    pass
