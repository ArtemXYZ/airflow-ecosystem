"""
    Модуль создания подключения к Mail.
"""

# ---------------------------- Базовые:
import poplib

# ---------------------------- Сторонние:


# ---------------------------- Локальные:
from src.connections_interface.connection_base import ConnectionBase


# ======================================================================================================================
class MailPOP3Connection(ConnectionBase):
    """
        Универсальный конструктор подключений к Mail, реализация которого позволяет обеспечить совместимость
        при работе как в среде Airflow, так и вне ее.
        Совместим с дочерними классами унаследованными с шаблона "ConfigBase" (единый интерфейс во всех инструментах).
    """

    def get_connect(self):
        """
            Получаем объект подключения.
        """

        if not self.config:
            raise ValueError(f'❌ Ошибка: пустой конфиг! Значение: [{self.config}]')

        try:

            pop_conn = poplib.POP3(self.config['HOST'], self.config['PORT'])
            # Светит логин и пароль при подключении:
            # pop_conn.set_debuglevel(3)
            pop_conn.user(self.config['LOGIN'])
            pop_conn.pass_(self.config['PASSWORD'])

            return pop_conn

        except Exception as e:
            raise Exception(f"❌ Произошла неожиданная ошибка при подключении к почтовому ящику: [{e}]")

