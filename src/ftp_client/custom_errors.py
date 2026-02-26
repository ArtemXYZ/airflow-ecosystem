"""
    Кастомные исключения.
"""


# ======================================================================================================================
class NotFtpTlsConnectionError(Exception):
    """
        f"❌ Сервер не поддерживает TLS соединение или требует логин до TLS. "
        f"Используй обычный FTP или добавь secure=False в login()."
        f" Оригинальная ошибка : [{e}]"
    """
    pass


class FtpTlsConnectionError(Exception):
    """
        f"❌ Произошла неожиданная ошибка при попытке FTP подключения через FTP_TLS "
        f"(шифрованное соединение): [{e}]"
    """
    pass


class FtpConnectionError(Exception):
    pass


class GetFilesInDirError(Exception):
    pass


class SaveFileInDirError(Exception):
    pass
