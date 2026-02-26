"""
    Модуль содержит адаптер инструмента запросов HttpHook (from airflow.providers.http.hooks.http import HttpHook)
    приведенному к единому интерфейсу для возможности работы с различными движками.
    Это позволяет сделать работу универсальной, как в среде Airflow, так и вне.
"""

# -------------------------------- Стандартные модули
from airflow.providers.http.hooks.http import HttpHook

# -------------------------------- Сторонние библиотеки
# -------------------------------- Локальные модули
from src.postman.abc_request_container import RequestBase
from tools.validator import Validator
# from mocks import HttpHook


# ======================================================================================================================
class HttpHookContainer(RequestBase):
    """
        Адаптер запросов для работы через HttpHook в среде Airflow.
        Принимает экземпляр класса HttpHook, реализуя единый интерфейс методов CRUD, независимо от "движка"
        для совместимости с другими адаптерами.

        * Является "ConcreteCommand" (непосредственной унифицированной "командой") в цепочке взаимодействия.
        Т.е. реализация методов одинакова и стандартна в соответствии с шаблоном, а начинка ("движок") может быть любой.
    """

    def __init__(self, container: HttpHook):
        # Валидация аргументов:
        self._valid = Validator()
        self._valid.validator(container, HttpHook)

        # Инициализация HttpHook
        self._hook = container
        self._extra_options = {}  # Пример дополнительных настроек {'timeout': 60}

    def execute_get(
            self,
            url: str = None,
            params: dict = None,
            cookies: dict = None,
            mode: str = 'json'
    ) -> object | dict | bytes | str:
        """
            Выполняет GET-запрос через HttpHook Airflow.

            Args:
                url: URL endpoint для запроса
                params: Параметры запроса (query parameters)
                cookies: Куки для запроса (в HttpHook передаются через extra_options)
                mode: Формат возвращаемых данных ('json', 'text', 'bytes')

            Returns:
                Ответ сервера в указанном формате

            Raises:
                ValueError: При невалидном параметре mode
                Exception: При ошибках запроса
        """
        try:
            # Подготовка параметров для HttpHook
            extra_options = self._extra_options.copy()
            if cookies:
                extra_options['cookies'] = cookies

            # Выполнение запроса
            response = self._hook.run(
                endpoint=url,
                data=params,
                extra_options=extra_options
            )

            # Обработка ответа
            if response.status_code == 200:
                if mode == 'json':
                    return response.json()
                elif mode == 'text':
                    return response.text
                elif mode == 'bytes':
                    return response.content
                else:
                    raise ValueError(
                        f'Invalid mode: {mode}. Supported: "json", "text", "bytes"'
                    )
            else:
                response.raise_for_status()

        except Exception as e:
            raise Exception(f"Request failed: {str(e)}")

    def execute_post(
            self,
            url: str = None,
            data: dict = None,
            json: dict = None,
            cookies: dict = None,
            mode: str = 'json'
    ) -> object | dict | bytes | str:
        """
            Выполняет POST-запрос через HttpHook Airflow.

            Args:
                url: URL endpoint для запроса
                data: Данные для отправки в формате form-data
                json: Данные для отправки в формате JSON
                cookies: Куки для запроса
                mode: Формат возвращаемых данных ('json', 'text', 'bytes')

            Returns:
                Ответ сервера в указанном формате

            Raises:
                ValueError: При невалидном параметре mode
                Exception: При ошибках запроса
        """
        try:
            # Подготовка параметров
            extra_options = self._extra_options.copy()
            if cookies:
                extra_options['cookies'] = cookies

            # Определение типа контента
            if json:
                extra_options['headers'] = {'Content-Type': 'application/json'}
                payload = {'json': json}
            else:
                payload = {'data': data}

            # Выполнение запроса
            response = self._hook.run(
                endpoint=url,
                **payload,
                extra_options=extra_options
            )

            # Обработка ответа
            if response.status_code in (200, 201):
                if mode == 'json':
                    return response.json()
                elif mode == 'text':
                    return response.text
                elif mode == 'bytes':
                    return response.content
                else:
                    raise ValueError(
                        f'Invalid mode: {mode}. Supported: "json", "text", "bytes"'
                    )
            else:
                response.raise_for_status()

        except Exception as e:
            raise Exception(f"Request failed: {str(e)}")
