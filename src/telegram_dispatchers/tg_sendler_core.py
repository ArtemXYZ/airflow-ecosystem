"""
    Модуль рассылки сообщений в Airflow с помощью Телеграмм АПИ.
"""


# -------------------------------- Стандартные модули
from io import BytesIO

# -------------------------------- Сторонние библиотеки
import requests
import json

# -------------------------------- Локальные модули
from src.telegram_dispatchers.custom_errors import *


# ======================================================================================================================
class TelegramAPIClient:
    """
        Кастомный клиент для отправки сообщений и медиафайлов через Telegram Bot API.
        Не требует установки сторонних библиотек кроме `requests`.

        :param bot_token: Токен вашего Telegram бота (получить у @BotFather)
        :param default_chat_id: ID чата по умолчанию (можно указать позже в методах)
        :param parse_mode: Форматирование подписи ('HTML' или 'MarkdownV2')
    """

    def __init__(
            self,
            bot_token: str,
            default_chat_id: str = None,
            parse_mode: str = 'HTML'
    ):
        self.bot_token = bot_token
        self._base_url = f"https://api.telegram.org/bot{self.bot_token}"
        self.default_chat_id = default_chat_id
        self.parse_mode = parse_mode
        # Устанавливаем заголовки для JSON
        # self.headers = {"Content-Type": "application/json"}

    def _make_request(self, method: str, data: dict = None, files: dict = None) -> dict:  # files: dict = None
        """
            Базовый метод для выполнения запросов к Telegram API.

            :param method: Название метода API (e.g., 'sendMessage', 'sendDocument').
            :param data: Данные для отправки (form-data).
            :param files: Файлы для отправки (для методов загрузки)
            :return: Ответ от API в виде словаря.
            :raises TelegramAPIError: Если запрос не удался или API вернул ошибку.
        """

        response_tmp = None
        url = f"{self._base_url}/{method}"

        try:
            response = requests.post(url=url, data=data, timeout=60, files=files)  # headers=self.headers,
            # Для доступа в except:
            response_tmp = response
            response.raise_for_status()  # Выбрасывает исключение для кодов 4xx/5xx
            result = response.json()
            print(result)

        except requests.exceptions.RequestException as e:
            result = response_tmp.json()
            # raise NetworkError(f"❌ Ошибка сети при запросе к Telegram API: {e}")
            raise BadRequestError(f"❌ Ошибка запроса к Telegram API: {e}.\nMessage: {result}")

        except json.JSONDecodeError as e:
            raise JSONDecodeCustomError(f"❌ Ошибка декодирования JSON ответа от Telegram: {e}")

        except Exception as e:
            raise UnexpectedError(f"❌ Неожиданная ошибка при попытке запроса к Telegram API: {e}")

        # # Telegram API всегда возвращает JSON с полем 'ok'
        # if not result.get('ok'):
        #     error_description = result.get('description', 'Неизвестная ошибка')
        #     raise TelegramAPIError(f"❌ Telegram API вернул ошибку: {error_description}")

        return result

    def send_message(
        self,
        msg: str,
        chat_id: int = None,
        disable_web_page_preview: bool = True,
        **kwargs
    ) -> dict:
        """
            Отправка текстового сообщения.

            :param msg: Текст сообщения.
            :param chat_id: ID чата. Если не указан, используется default_chat_id.
            :param disable_web_page_preview: Отключить предпросмотр ссылок.
            :param kwargs: Добавление любых других параметров (e.g., reply_to_message_id).
            :return: Результат запроса к API.
        """

        effective_chat_id = chat_id or self.default_chat_id
        if not effective_chat_id:
            raise ValueError("Не указан chat_id для отправки сообщения")

        payload = {
            'chat_id': effective_chat_id,
            'text': msg,
            'parse_mode': self.parse_mode,
            'disable_web_page_preview': disable_web_page_preview,
        }

        # Добавляем любые другие переданные параметры (e.g., reply_to_message_id)
        payload.update(kwargs)
        return self._make_request('sendMessage', data=payload)

    def send_document(
        self,
        document: str | BytesIO,
        caption: str = None,
        chat_id: int = None,
        filename: str = None,
        **kwargs
    ) -> dict:
        """
            Отправка документа (любой файл).

            Документация: `https://core.telegram.org/bots/api#senddocument`

            :param document: Путь к файлу (str) или файлоподобный объект.
            :param caption: Подпись к документу.
            :param chat_id: ID чата. Если не указан, используется default_chat_id.
            :param filename: Имя файла (полезно, если передается file-like объект).
            :param kwargs: Добавление любых других параметров (e.g., reply_to_message_id).
            :return: Результат запроса к API.
        """

        effective_chat_id = chat_id or self.default_chat_id
        if not effective_chat_id:
            raise ValueError("❌ Не указан chat_id для отправки документа")

        # ---------------------------- Определяем, как передан файл: как путь или как объект:
        # Передан путь к файлу
        if isinstance(document, str):

            with open(document, 'rb') as file_obj:
                # files = {'document': file_obj}
                files = {'document': (filename or document.split('/')[-1], file_obj)}

        # Передан файлоподобный объект:
        elif isinstance(document, BytesIO):

            # Варианты при наличии или отсутствии переданного аргумента `filename`:
            if filename is None:
                # Передан файлоподобный объект: автоматически определяет имя файла и content-type.
                files = {'document': document}
            else:
                files = {'document': (filename, document)}  # 'Емкости_ПНПО.xlsx'

        else:
            raise ValueError(f'❌ Ошибка! Передан недопустимый тип аргумента `filename`: [{type(filename)}]')
        # ----------------------------

        payload = {
            'chat_id': effective_chat_id,
            'caption': caption,
            'parse_mode': self.parse_mode,
        }
        payload.update(kwargs)
        return self._make_request('sendDocument', data=payload, files=files)

    def send_photo(
        self,
        photo: str | BytesIO,
        caption: str = None,
        chat_id: int = None,
        # filename: str = None,
        **kwargs
    ) -> dict:
        """
            Отправка изображения.

            Документация: `https://core.telegram.org/bots/api#sendphoto`

            :param photo: Путь к файлу изображения (str) или файлоподобный объект.
            :param caption: Подпись к фото.
            :param chat_id: ID чата. Если не указан, используется default_chat_id.
            :param kwargs: Добавление любых других параметров (e.g., reply_to_message_id).
            :return: Результат запроса к API.
        """

        # Логика аналогична send_document
        effective_chat_id = chat_id or self.default_chat_id
        if not effective_chat_id:
            raise ValueError("❌ Не указан chat_id для отправки фото")

        if isinstance(photo, str):
            with open(photo, 'rb') as file_obj:
                files = {'photo': file_obj}
        else:
            files = {'photo': photo}

        payload = {
            'chat_id': effective_chat_id,
            'caption': caption,
            'parse_mode': self.parse_mode,
        }
        payload.update(kwargs)
        return self._make_request('sendDocument', data=payload, files=files)
