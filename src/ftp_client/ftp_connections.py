"""
    Модуль содержит конструкторы FTP подключений.
"""

# ---------------------------- Базовые:
from ftplib import (
    FTP,
    FTP_TLS,  # Использование FTP_TLS (шифрованное соединение)
    error_perm,
)

# ---------------------------- Сторонние:
# ---------------------------- Локальные:
from src.connections_interface.connection_base import ConnectionBase
from src.ftp_client.custom_errors import *


# ======================================================================================================================
class FtpTlsConnection(ConnectionBase):
    """
        Универсальный конструктор FTP подключений, реализация которого позволяет обеспечить совместимость
        при работе как в среде Airflow, так и вне ее.
        Совместим с дочерними классами унаследованными с шаблона "ConfigBase" (единый интерфейс во всех инструментах).
        Защищенное соединение.
    """

    def get_connect(self):
        """
            Получаем объект подключения.
            Защищенное соединение.
        """

        if not self.config:
            raise ValueError(f'❌ Ошибка: пустой конфиг!')

        try:

            # return FTP_TLS(
            #     user=self.config['LOGIN'],
            #     passwd=self.config['PASSWORD'],
            #     # Дает ошибку. возможно из за этого синтаксиса
            #     # host=f"{self.config['HOST']}:{self.config.get('PORT', 21)}",
            #     host=self.config['HOST'],
            #     timeout=self.config['TIMEOUT'],
            # ).prot_p()

            ftps = FTP_TLS()

            # Подключаемся с указанием порта
            ftps.connect(
                host=self.config['HOST'],
                port=int(self.config.get('PORT', 21)),  # порт отдельно
                timeout=self.config['TIMEOUT']
            )

            # Логинимся
            ftps.login(
                user=self.config['LOGIN'],
                passwd=self.config['PASSWORD']
            )

            ftps.prot_p()
            return ftps

        except error_perm as e:
            # Ловим конкретно ошибку 530
            if '530' in str(e):
                raise NotFtpTlsConnectionError(
                    f"❌ Сервер не поддерживает TLS соединение или требует логин до TLS. "
                    f"Используй обычный FTP или добавь secure=False в login()."
                    f" Оригинальная ошибка : [{e}]"
                )

        except Exception as e:
            raise FtpTlsConnectionError(
                f"❌ Произошла неожиданная ошибка при попытке FTP подключения через FTP_TLS "
                f"(шифрованное соединение): [{e}]"
            )


class FtpConnection(ConnectionBase):
    """
        Универсальный конструктор FTP подключений, реализация которого позволяет обеспечить совместимость
        при работе как в среде Airflow, так и вне ее.
        Совместим с дочерними классами унаследованными с шаблона "ConfigBase" (единый интерфейс во всех инструментах).
        Обычное соединение (без шифрования).
    """

    def get_connect(self):
        """
            Получаем объект подключения.
            Обычное соединение (без шифрования).
        """

        if not self.config:
            raise ValueError(f'❌ Ошибка: пустой конфиг!')

        try:

            # return FTP(
            #     user=self.config['LOGIN'],
            #     passwd=self.config['PASSWORD'],
            #     host=f"{self.config['HOST']}:{self.config.get('PORT', 21)}",
            #     # host=self.config['HOST'],
            #     timeout=self.config['TIMEOUT'],
            # ).connect()

            ftp = FTP()
            ftp.connect(
                host=self.config['HOST'],
                port=int(self.config.get('PORT', 21)),
                timeout=self.config['TIMEOUT']
            )
            ftp.login(
                user=self.config['LOGIN'],
                passwd=self.config['PASSWORD']
            )
            return ftp

        except Exception as e:
            raise FtpConnectionError(
                f"❌ Произошла неожиданная ошибка при попытке FTP подключения через FTP: [{e}]"
            )
