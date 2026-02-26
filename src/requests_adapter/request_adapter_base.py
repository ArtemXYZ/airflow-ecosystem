"""
    Модуль содержит базовый класс-адаптер инструмента запросов requests.
"""

# -------------------------------- Стандартные модули
# -------------------------------- Сторонние библиотеки
import io
from abc import ABC, abstractmethod

import requests
from requests import Session

# -------------------------------- Локальные модули


# ======================================================================================================================
class RequestAdapterBase(ABC):
    """
        Базовый класс для формирования функций реализующих конкретные методы CRUD на базе requests и альтернативные.
        Доступные базовые методы содержат пред установки, обеспечивающими верхний уровень логики (лог на ошибки и тд.).
        В дочерних классах требуется определить только метод и его альтернативы (встречается в ряде других библиотек).
    """

    @property
    def session(self) -> Session:
        return requests.Session()  # Экземпляр сессии:

    def execute_core(
            self,
            method_value: str,
            url: str,
            params: dict = None,
            headers: dict = None,
            cookies: dict = None,
            auth_params=None,
            stream=False,
            verify=False,  # True, verify=False - Отключить предупреждение InsecureRequestWarning!
            data=None,
            files=None,
            timeout=None,
            allow_redirects=True,
            proxies=None,
            hooks=None,
            cert=None,
            json=None,
            mode: str = 'json'
    ) -> object | dict | bytes | str:
        """
            Выполняет ?-запрос к указанному URL.

            :param headers:
            :param json:
            :param cert:
            :param hooks:
            :param proxies:
            :param allow_redirects:
            :param timeout:
            :param files:
            :param data:
            :param method_value:
            :param verify:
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

        if not url:
            raise ValueError("⛔️ URL не может быть пустым!")

        # Устанавливаем куки в сессии (если были переданы):
        if cookies:
            self.session.cookies.update(cookies)
        try:
            # Выполнение запроса с сессией
            response = self.session.request(

                # Передаем конкретный метод:
                method=method_value,  # todo валидацию

                # Другие параметры:
                url=url,
                headers=headers if headers else self.session.headers,
                params=params,
                auth=auth_params,
                stream=stream,
                verify=verify,
                data=data,
                files=files,
                timeout=timeout,
                allow_redirects=allow_redirects,
                proxies=proxies,
                hooks=hooks,
                cert=cert,
                json=json,

                # Для расширения:
            )

            # todo - # Автоопределение больших файлов сделать и включение этого параметра.
            # # Если указан параметр чтения частями:
            # if stream:
            #
            #     for chunk in response.iter_content(chunk_size=8192):
            #         if chunk:
            #             pass

            # with io.BytesIO(response) as f:
            #     f.write(chunk)

            # Проверка кода ответа:
            # todo сделать динамическую подгрузку разрешенных кодов
            if response.status_code in (200, 201, 207):  # WebDAV может возвращать 207 Multi-Status
                if mode == 'json':
                    data: dict = response.json()  # Ответ в формате JSON
                elif mode == 'text':
                    data: str = response.text
                elif mode == 'bytes':
                    data: bytes = response.content
                else:
                    raise ValueError(
                        f'❌ Ошибка параметра "mode": полученное значение {mode} не валидно.'
                        f'Допустимые значения: "json" (по умолчанию), "text", "bytes".'
                    )
            else:
                # Обработка некорректных HTTP ответов
                raise requests.exceptions.HTTPError(f"🆘 Ошибка HTTP: [{response.status_code} - {response.text}]")

        # Перехватываем любые ошибки, включая сетевые и прочие исключения
        except Exception as e:
            # Передача исключения на верхний уровень для обработки
            raise Exception(
                f"🆘 Неожиданная ошибка возникшая при выполнении запроса: [{e}]")
        return data
