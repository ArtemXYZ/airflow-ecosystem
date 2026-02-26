"""
    Модуль рассылки сообщений в Airflow с помощью Телеграмм АПИ.
"""

# -------------------------------- Стандартные модули
# -------------------------------- Сторонние библиотеки
# -------------------------------- Локальные модули
from src.airflow.airflow_variables import AirflowVariablesExtractor
from src.telegram_dispatchers.tg_sendler_core import TelegramAPIClient


# ======================================================================================================================
class AirflowTelegramSendler:
    """
        Кастомный клиент для отправки сообщений и медиафайлов через Telegram Bot API в Airflow.
    """

    def __init__(self, token_name: str, td_id_name: str = None):
        self.token_name = token_name
        self._td_id_name = td_id_name
        self._bot_token = AirflowVariablesExtractor(self.token_name).get_value()
        self._td_id = AirflowVariablesExtractor(self._td_id_name).get_value()
        self.bot = TelegramAPIClient(bot_token=self._bot_token, default_chat_id=self._td_id)
