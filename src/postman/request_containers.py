"""
    Модуль содержит адаптер инструмента запросов requests приведенному к единому интерфейсу для возможности работы
    с различными движками. Это позволяет сделать работу универсальной, как в среде Airflow, так и вне.
"""

# -------------------------------- Стандартные модули
# -------------------------------- Сторонние библиотеки
import requests
from requests import Session

# -------------------------------- Локальные модули
from src.postman.abc_request_container import RequestBase
from tools.validator import Validator


# ======================================================================================================================
class RequestContainer(RequestBase):
    """
        Адаптер запросов для работы через requests, без использования обертки Airflow.
        Принимает экземпляр сессии библиотеки requests, реализуя единый интерфейс методов CRUD, независимо от "движка"
        для совместимости с другими адаптерами.

        * Является "ConcreteCommand" (непосредственной унифицированной "командой") в цепочке взаимодействия.
        Т.е. реализация методов одинакова и стандартна в соответствии с шаблоном, а начинка ("движок") может быть любой.
    """

    def __init__(self):

        # Принимаем контейнер с "движком" для запросов:
        self._session_container: Session = requests.Session()  # Экземпляр сессии:

        # Валидация аргументов:
        self._valid = Validator()
        # self._valid.validator(self._session_container, Session)

    def execute_get(
            self,
            url: str,
            params: dict = None,
            cookies: dict = None,
            mode: str = 'json'
    ) -> object | dict | bytes | str:
        """
            Выполняет GET-запрос к указанному URL.

                Args:
                    url (str): URL endpoint для запроса (обязательный).
                    params (dict): Параметры запроса (добавляются в URL как query-строки).
                    cookies (dict): Куки для добавления в сессию.
                    mode (str): Формат возвращаемых данных. Допустимые значения:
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

        if not url:
            raise ValueError("URL не может быть пустым")

        # Устанавливаем куки в сессии (если были переданы):
        if cookies:
            self._session_container.cookies.update(cookies)
        try:
            # Выполнение запроса с сессией
            response = self._session_container.get(url=url, headers=self._session_container.headers, params=params)

            # Проверка кода ответа
            if response.status_code == 200:
                if mode == 'json':
                    data: dict = response.json()  # Ответ в формате JSON
                elif mode == 'text':
                    data: str = response.text
                elif mode == 'bytes':
                    data: bytes = response.content
                else:
                    raise ValueError(
                        f'Ошибка параметра "mode": полученное значение {mode} не валидно.'
                        f'Допустимые значения: "json" (по умолчанию), "text", "bytes".'
                    )
            else:
                # Обработка некорректных HTTP ответов
                raise requests.exceptions.HTTPError(f"Ошибка HTTP: {response.status_code} - {response.text}")

        # Перехватываем любые ошибки, включая сетевые и прочие исключения
        except Exception:
            raise  # Передача исключения на верхний уровень для обработки
        return data

    def execute_post(
            self,
            url: str,
            payload_data: dict = None,
            payload_json: dict = None,
            cookies: dict = None,
            mode: str = 'json'
    ) -> object | dict | bytes | str:
        """
            Выполняет POST-запрос с указанными параметрами.

            Args:
                url: URL endpoint (обязательный)
                payload_data: Данные для отправки в формате form-data (application/x-www-form-urlencoded) для
                payload_json: Данные для отправки в формате JSON (application/json)
                cookies: Куки для добавления в запрос
                mode: Формат возвращаемых данных ('json', 'text', 'bytes')

            Returns:
                Ответ сервера в указанном формате

            Raises:
                ValueError: При невалидных параметрах
                requests.HTTPError: При ошибках HTTP
                Exception: Другие ошибки запроса

            Note:
                Используйте либо data, либо json, но не оба одновременно!


            * 1. Разница между data и json в requests:

                **  payload_data:
                    Отправляет как application/x-www-form-urlencoded
                    Используется для обычных HTML форм
                    Пример: {'key1': 'value1', 'key2': 'value2'}

                ** payload_json:
                    Отправляет как application/json
                    Автоматически сериализует dict в JSON
                    Пример: {'param': {'nested': True}}

            * 2. Когда что использовать:

                ** payload_data:

                    Стандартные формы (login/password)
                    Legacy API
                    Когда сервер ожидает form-data

                ** payload_json:

                    Современные REST API
                    Сложные структуры данных
                    Когда сервер явно требует JSON


            # Для form-data:
                execute_post(url, data={'key': 'value'})

            # Для JSON:
                execute_post(url, json={'nested': {'data': True}})
        """

        if not url:
            raise ValueError("URL обязателен для запроса")

        if payload_data and payload_json:
            raise ValueError("Используйте либо data, либо json, но не оба параметра одновременно")

        # Устанавливаем куки в сессии (если были переданы)
        if cookies:
            self._session_container.cookies.update(cookies)

        try:
            # Выполнение POST запроса
            response = self._session_container.post(
                url=url,
                headers=self._session_container.headers,
                data=payload_data,  # Для form-data
                json=payload_json,  # Для JSON
            )

            # Проверка кода ответа
            # В отличие от 200 (OK), который просто подтверждает успешный запрос, 201 явно указывает,
            # что был создан новый объект.
            if response.status_code in (200, 201):
                if mode == 'json':
                    return_data: dict = response.json()
                elif mode == 'text':
                    return_data: str = response.text
                elif mode == 'bytes':
                    return_data: bytes = response.content
                else:
                    raise ValueError(
                        f'Ошибка параметра "mode": полученное значение {mode} не валидно. '
                        f'Допустимые значения: "json" (по умолчанию), "text", "bytes".'
                    )
            else:
                raise requests.exceptions.HTTPError(
                    f"Ошибка HTTP: {response.status_code} - {response.text}"
                )

        except Exception:
            raise  # Передача исключения на верхний уровень

        return return_data
