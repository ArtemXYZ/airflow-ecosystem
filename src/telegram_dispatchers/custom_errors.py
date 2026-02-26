"""
    Кастомные ошибки.
"""


class NetworkError(Exception):
    """
        Ошибка сети при запросе к Telegram API.
    """
    pass


class BadRequestError(Exception):
    """
        Ошибка запроса к Telegram API.
    """
    pass


class TelegramAPIError(Exception):
    """
        Telegram API вернул ошибку.
    """
    pass


class JSONDecodeCustomError(Exception):
    """
        Ошибка декодирования JSON ответа от Telegram.
    """
    pass


class UnexpectedError(Exception):
    """
        Неожиданная ошибка при попытке запроса к Telegram API.
    """
    pass
