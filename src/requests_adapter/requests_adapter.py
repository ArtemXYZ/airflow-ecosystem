"""
    Модуль содержит адаптер инструмента запросов requests. Доступны: "GET", "PROPFIND".
    Модуль расширяем. Для добавления нового метода (стандартного (CRUD) или экзотического, такого, как  "PROPFIND"),
    необходимо обернуть в создаваемом методе базовый "execute_core".
"""

# -------------------------------- Стандартные модули
# -------------------------------- Сторонние библиотеки
# -------------------------------- Локальные модули
from src.requests_adapter.request_adapter_base import RequestAdapterBase
from src.validators.validator import Validator


# ======================================================================================================================
class RequestAdapter(RequestAdapterBase):
    """
        Адаптер запросов для работы через requests.
        Для добавления нового метода (стандартного (CRUD) или экзотического, такого, как  "PROPFIND"),
        необходимо обернуть в создаваемом методе базовый "execute_core".
    """

    def __init__(self):
        super().__init__()

        # Валидация аргументов:
        self._valid = Validator()

    def execute_get(
            self,
            url: str,
            params: dict = None,
            headers: dict = None,
            cookies: dict = None,
            verify=True,
            auth_params=None,
            stream=False,
            mode: str = 'json'
    ) -> object | dict | bytes | str:
        """
            Выполняет GET-запрос к указанному URL.

            :param headers:
            :param verify:
            :param method:
            :param url: URL endpoint для запроса (обязательный).
            :param params: Параметры запроса (добавляются в URL как query-строки).
            :param cookies: Куки для добавления в сессию.
            :param stream: Для больших файлов.
            :param auth_params: Параметры аутентификации.
            :param mode: Формат возвращаемых данных. Допустимые значения:
                - 'json' (по умолчанию) – ответ парсится как JSON.
                - 'text' – возвращается сырой текст.
                - 'bytes' – возвращаются байты.

            Returns:
                Ответ сервера в указанном формате (dict, str или bytes).

            Raises:
                ValueError: Если передан недопустимый `mode`.
                requests.exceptions.HTTPError: Если сервер вернул код ошибки (не 200).
                Exception: Любые другие ошибки запроса (например, сетевые проблемы).
            """

        return self.execute_core(
            method_value='GET',
            url=url,
            params=params,
            headers=headers,
            cookies=cookies,
            auth_params=auth_params,
            stream=stream,
            verify=verify,
            mode=mode,
        )

    def execute_propfind(
            self,
            url: str,
            data,
            verify=True,
            params: dict = None,
            headers: dict = None,
            cookies: dict = None,
            auth_params=None,
            stream=False,
    ) -> object | dict | bytes | str:
        """
            Выполняет GET-запрос к указанному URL.

            :param headers:
            :param verify:
            :param data:
            :param method:
            :param url: URL endpoint для запроса (обязательный).
            :param params: Параметры запроса (добавляются в URL как query-строки).
            :param cookies: Куки для добавления в сессию.
            :param stream: Для больших файлов.
            :param auth_params: Параметры аутентификации.
            :param mode: Формат возвращаемых данных. Допустимые значения:
                - 'json' (по умолчанию) – ответ парсится как JSON.
                - 'text' – возвращается сырой текст.
                - 'bytes' – возвращаются байты.

            Returns:
                Ответ сервера в указанном формате (dict, str или bytes).

            Raises:
                ValueError: Если передан недопустимый `mode`.
                requests.exceptions.HTTPError: Если сервер вернул код ошибки (не 200).
                Exception: Любые другие ошибки запроса (например, сетевые проблемы).
            """

        return self.execute_core(
            method_value='PROPFIND',
            url=url,
            params=params,
            headers=headers,
            cookies=cookies,
            auth_params=auth_params,
            stream=stream,
            mode='bytes',
            data=data,
            verify=verify,
        )
