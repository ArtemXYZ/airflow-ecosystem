"""
    Модуль получения файлов через API.
"""


# -------------------------------- Стандартные модули

# -------------------------------- Сторонние библиотеки
import pendulum
# -------------------------------- Локальные модули
from src.postman.http_hook_container import HttpHookContainer
from tools.validator import Validator


# ======================================================================================================================

class APIFilesLoader:
    """
        Загрузчик различных файлов через API.

        Принимает адаптированный контейнер запросов (RequestContainer или HttpHookContainer)
        и предоставляет унифицированный интерфейс для выполнения запросов.

         * Является "Invoker"-ом (обработчиком унифицированных "команд") в цепочке взаимодействия (паттерн Command).
    """

    def __init__(
            self,
            request_container  #: RequestContainer
            # | HttpHookContainer   # todo сделать адаптер импортов
    ):
        """
            Инициализация загрузчика.

            Args:
                request_container: Адаптированный контейнер для выполнения запросов
                                  (должен реализовывать execute_get и execute_post)
        """

        # Служебные:
        self._valid = Validator()
        # self._valid.validator(request_container, RequestContainer | HttpHookContainer)

        # Основные:
        # Принимаем контейнер с инструментом запросов (адаптированный):
        self.request_container = request_container
        self.endpoint_get_excel_file = 'http://192.168.245.19:444/dispatcher_back/api/output/outputPyTemplates'

    # Служебные методы:

    @staticmethod
    def _format_date(current_date, date_type: str):
        """
            Форматирует текущую дату в указанный формат.

            :param date_type: Тип формата даты:
                - 'excel_display' - формат для отображения в Excel (DD.MM.YYYY)
                - 'db_storage' - формат для хранения в БД (YYYY-MM-DD)
            :return: Отформатированная строка с датой
            :raises ValueError: Если передан неподдерживаемый тип формата
        """

        # Выбираем формат в зависимости от типа:
        if date_type == 'excel_display':
            return current_date.format("DD.MM.YYYY")
        elif date_type == 'db_storage':
            return current_date.format("YYYY-MM-DD")
        else:
            raise ValueError('Тип формата даты должен быть "excel_display" или "db_storage"')

    # --------------------------------------- Методы CRUD:
    def get(
            self,
            url: str,
            params: dict = None,
            cookies: dict = None,
            mode: str = 'json'
    ) -> object | dict | bytes | str:
        """
            Выполняет POST-запрос через адаптированный контейнер.

            Args:
                url: URL endpoint
                params: : Параметры запроса (добавляются в URL как query-строки).
                cookies: Куки для запроса
                mode: Формат возвращаемых данных ('json', 'text', 'bytes')

            Returns:
                Ответ сервера в указанном формате
            Raises:
                ValueError: При невалидных параметрах
                Exception: При ошибках запроса
        """

        # Валидация аргументов:
        self._valid.validator(url, str)
        self._valid.validator(params, dict | None)
        self._valid.validator(cookies, dict | None)
        self._valid.validator(mode, str)

        # Вызов запроса:
        return self.request_container.execute_get(
            url=url,
            params=params,
            cookies=cookies,
            mode=mode
        )

    def post(
            self,
            url: str,
            payload_data: dict = None,
            payload_json: dict = None,
            cookies: dict = None,
            mode: str = 'json'
    ) -> object | dict | bytes | str:
        """
            Выполняет POST-запрос через адаптированный контейнер.

            Args:
                url: URL endpoint
                payload_data: Данные для отправки в формате form-data
                payload_json: Данные для отправки в формате JSON
                cookies: Куки для запроса
                mode: Формат возвращаемых данных ('json', 'text', 'bytes')

            Returns:
                Ответ сервера в указанном формате

            Raises:
                ValueError: При невалидных параметрах
                Exception: При ошибках запроса
        """

        # Валидация аргументов:
        self._valid.validator(url, str)
        self._valid.validator(payload_data, dict | None)
        self._valid.validator(payload_json, dict | None)
        self._valid.validator(cookies, dict | None)
        self._valid.validator(mode, str)

        # Вызов запроса:
        return self.request_container.execute_post(
            url=url,
            payload_data=payload_data,
            payload_json=payload_json,
            cookies=cookies,
            mode=mode
        )

    # --------------------------------------- Методы конкретных реализаций загрузок различных файлов:
    def get_excel_file(
            self,
            id_value: int,
            creator_value: str,
            report_date_in_db: str,
            report_date_in_excel: str
    ):
        """
            Возвращает "excel_file" в виде байт-строки.

            :param: id_value, Идентификатор отчёта из таблицы planer.flat_excel_reports
            :param: creator_value, # Создатель отчёта (отражается в xlsx файле)
            :param: report_on_date_delta,  # Дата, на которую сформирован отчёт (отражается в xlsx файле)
            :param: report_date, # Значение параметра "дата отчёта":

            :return:
        """

        # Макет payload:
        payload_data_value = {
            "reportCreationModels":
                [
                    # Пример запроса отчета на дату:
                    {
                        "id": id_value,
                        "creator": creator_value,

                        #  -> "08.04.2025" или "2025-04-08", db_storage excel_display
                        "reportOn": self._format_date(current_date=report_date_in_excel, date_type='excel_display'),
                        "params":
                            [
                                {
                                    "name": "reportdate",
                                    # Значение параметра "дата отчёта" (в базе данных):

                                    # -> "2025-04-08"
                                    "value": self._format_date(
                                        current_date=report_date_in_db,
                                        date_type='db_storage'
                                    ),
                                }
                            ]
                    },
                ],
            # без сохранения на диск:
            "destFolder": None,

            # Отчёт в виде byte (if True):
            "responseWithData": True
        }

        return self.post(
            url=self.endpoint_get_excel_file,
            payload_json=payload_data_value
        )
