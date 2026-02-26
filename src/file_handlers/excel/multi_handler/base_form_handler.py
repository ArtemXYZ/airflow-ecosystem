"""
    Модуль содержит базовый класс для наследования под определение конкретной логики обработки на конкретную форму.
"""

# -------------------------------- Стандартные модули
from abc import ABC, abstractmethod

# -------------------------------- Сторонние библиотеки
from pandas import DataFrame
import pendulum
from sqlalchemy.engine.base import Connection
from src.file_handlers.excel.multi_handler.custom_errors import FormHandlerResultsSaveError
from src.repositories.ds_progect.planer_schem.received_forms.typical_db_queries import ReceivedFormsTypicalQueries


# -------------------------------- Локальные модули
# from src.file_handlers.excel.multi_handler.core import ExcelMultiFilesHandler


# from src.file_handlers.excel.multi_handler.custom_errors import CustomFormHandlerError
# from src.repositories.ds_progect.planer_schem.received_forms.typical_db_queries import ReceivedFormsTypicalQueries


# ======================================================================================================================
class FormHandlerBase(ABC):
    """
        Базовый класс для определения частной логики обработки под конкретную форму документа.
        "PARENT_SELF" - Ссылка на родительский класс (доступ ко всем атрибутам).
    """

    # def __init__(self):
    #     self.form_title = None
    #     self.parent_self = None
    #     self.df = None

    # @abstractmethod
    # def set_process(self, df: DataFrame, parent_self: ExcelMultiFilesHandler) -> any:
    #     """
    #         pass
    #     """
    #     pass
    #
    # def execute(self, df: DataFrame, parent_self: ExcelMultiFilesHandler, form_title: str):
    #     """
    #         Гласный исполнительный метод.
    #         Вызывает основную частную логику из set_process.
    #
    #         :param df: Лист эксель в DataFrame.
    #         :param parent_self: Родительский класс.
    #         :param form_title: Название формы из конфига.
    #     """
    #
    #     # Если не будет логики в классе, использующей эти атрибуты  - упразднить атрибуты и метод.
    #     self.df = df
    #     self.parent_self = parent_self
    #     self.form_title = form_title
    #
    #     return self.set_process(df=df, parent_self=parent_self)

    @staticmethod
    def now_date_time_tz():
        """
            Возвращает текущую дату и время с учётом часового пояса Москвы.
        """
        return pendulum.now(tz="Europe/Moscow")

    @abstractmethod
    def inject_custom_methods_for_save_data(self, data, conn: Connection, received_forms_report_row: dict) -> None:
        """
            Принимает внешнюю зависимость (частные реализации сохранения данных) и встраивает в общую конструкцию,
            оборачиваемую транзакцией.

            :param conn: Объект подключения к бд.
            :param received_forms_report_row: Данные об отчете внесенные в таблицу received_forms \
                (создается на каждый обработанный документ).
            :param data: Объект данных.
        """
        pass

    def save_errors(  # todo Перенести
            self,
            file_name: str,
            error: str,
            parent_self,  # todo: Убрать?
            reported_date,
            company_id: int,
            company_name: str,
            main_data_list_id: int,

    ) -> None:
        """
            Метод инкапсулирует логику сохранения ошибок, возникающих на уровне кастомных обработчиков целевых ячеек.
            Для данных ошибок в отличие от "save_errors_from_file_template", уже будет иметься некий набор полученных
            данных (okpo, company_name, ...), который позволит идентифицировать компанию приславшую файл по записи в
            бд.

            Для тестирования имеется флаг: self.testing_mode (выполни работу, если не режим тестирования)
        """

        if parent_self.testing_mode is False:

            received_forms_service = ReceivedFormsTypicalQueries(
                engine=parent_self.engine,
                main_data_list_id=main_data_list_id
            )

            received_forms_service.insert_report_data_with_transaction(
                error=error,
                file_name=file_name,
                # SQLAlchemy корректно конвертирует: Python datetime → PostgreSQL timestamp:
                reported=reported_date,  # Логическая дата
                loaded=self.now_date_time_tz(),  # Загружено
                received=self.now_date_time_tz(),
                company_id=company_id,  # self.COMPANY_ID
                company_name=company_name,  # self.COMPANY_NAME
                # Для ошибок всегда будет иметь значение:
                is_correct=False,
                use=False
            )

    def _save_if_success(
            self,
            data,
            file_name: str,
            parent_self,  # : ExcelMultiFilesHandler
            reported_date,
            company_id: int,
            company_name: str,
            main_data_list_id: int,
    ) -> None:
        """
            Метод инкапсулирует логику сохранения ошибок, возникающих на уровне кастомных обработчиков целевых ячеек.
            Для данных ошибок в отличие от "save_errors_from_file_template", уже будет иметься некий набор полученных
            данных (okpo, company_name, ...), который позволит идентифицировать компанию приславшую файл по записи в
            бд.
            Для тестирования имеется флаг: self.testing_mode (выполни работу, если не режим тестирования)
        """

        if parent_self.testing_mode is False:

            with parent_self.engine.begin() as conn:
                # Параметры для записи в received_forms:
                params_report_row: dict = {
                    'error': None,
                    'file_name': file_name,
                    # SQLAlchemy корректно конвертирует: Python datetime → PostgreSQL timestamp:
                    'reported': reported_date,  # Логическая
                    'loaded': self.now_date_time_tz(),
                    'received': self.now_date_time_tz(),
                    'company_id': company_id,  # self.COMPANY_ID
                    'company_name': company_name,  # self.COMPANY_NAME
                    # Без ошибок всегда будет иметь значение:
                    'is_correct': True,
                    'use': True
                }

                received_forms_service = ReceivedFormsTypicalQueries(
                    engine=parent_self.engine,
                    main_data_list_id=main_data_list_id
                )

                # Запись в received_forms:
                _id = received_forms_service.insert_report_data_without_transaction(
                    conn=conn, **params_report_row
                )

                params_report_row['id'] = _id

                # Принимает инъекцию дополнительных сохраняемых данных:
                self.inject_custom_methods_for_save_data(
                    data=data,
                    conn=conn,
                    received_forms_report_row=params_report_row,
                )

    def save_if_success(
            self,
            data,
            file_name: str,
            parent_self,  # : ExcelMultiFilesHandler
            reported_date,
            company_id: int,
            company_name: str,
            form_main_data_list_id: int,
    ) -> None:
        """
            Оборачивает основной метод для перехвата ошибок.
        """

        try:
            self._save_if_success(
                data,
                file_name,
                parent_self,
                reported_date,
                company_id,
                company_name,
                form_main_data_list_id
            )
        except Exception as e:
            raise FormHandlerResultsSaveError(
                f'❌ Ошибка сохранения результатов обработки файла [{file_name}] для формы: [{e}]'
            )  # todo !! Добавить в описание: лист и форму через выброс на верхние уровни.

    @abstractmethod
    def execute(
            self,
            data,
            parent_self,  # todo !! Убрать, проверить на нижних уровнях используется ли.
            form_title: str,
            file_name: str,
            form_main_data_list_id: int
    ):  # : ExcelMultiFilesHandler   -> self
        """
            Метод для переопределения частной логикой.
        """

        pass
