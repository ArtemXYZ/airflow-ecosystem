"""
    Обработчик отчетов (форм для заполнения на базе эксель файлов) с различной структурой.

    Предназначен для обработки файлов с разнородной структурой (невозможно привязаться к одному виду).
    Формы имеют различную структуру: многие контрагенты - многие формы - многие типы продукции в одном файле.
    Все файлы от разных контрагентов приходят на единую почту и как следствие укладываются в единый бакет
    - "prices".
    Вследствие чего, обработка возможна только через конфигурацию, где указаны текстовые метки соответствующие
    определенной форме.

    Основная логика идентификации заключается в сличении указанного в конфигурации текстового маркера
    в подстроке документа.
"""

# ---------------------------- Базовые:

#  ---------------------------- Сторонние:
from openpyxl.workbook import Workbook
# from pandas import DataFrame
from sqlalchemy.engine import Engine
import pendulum
#  ---------------------------- Локальные:
from src.beauty_printer.structure_printer import PPrintInit
# from src.file_handlers.excel.multi_handler.base_form_handler import FormHandlerBase
from src.file_handlers.excel.multi_handler.config_model import FormsSearchingConfig, Form
# from src.file_handlers.excel.multi_handler.custom_errors import FormHandlerResultsSaveError
from src.file_handlers.excel.multi_handler.form_type_verificator import FormTypeVerificator
from src.file_handlers.excel.multi_handler.wb_handler_tools import WbHandlerTools
from src.minio_manager.minio_engine import MinioConnection
from src.minio_manager.minio_manager import MinIOManager
from src.repositories.ds_progect.planer_schem.received_forms.typical_db_queries import ReceivedFormsTypicalQueries
from src.sql_alchemy_tools.engine_maker import EngineDBMaker
from src.universal_excel_parser.custom_errors import AccessErrorToSheet
from src.universal_excel_parser.excel_sources import ExcelFileConverter


# ======================================================================================================================
class ExcelMultiFilesHandler:  # FormMarker
    """
        Обработчик недельных отчетов (форм для заполнения на базе эксель файлов).
        Формы имеют различную структуру: многие контрагенты - многие формы - многие типы продукции в одном файле.
        Все файлы от разных контрагентов приходят на единую почту и как следствие укладываются в единый бакет
        - "prices".
    """

    def __init__(
            self,
            config: FormsSearchingConfig,
            db_config,  # AirflowConfigDBMaker | OutsideConfigDBMaker,
            minio_config,  # : OutsideConfigMinIO | AirflowConfigMinIO,
            file_extensions_from_minio: list | None = None,
            testing_mode: bool = False,
            display: bool = False,
            # --------
            # main_data_list_id: int | list,
            # main_data_list_id_for_save: int,

    ):
        # ------------------------------------------ Инициализация переменных:
        self.display = display
        self.testing_mode = testing_mode
        #
        self.config = config
        # ------------------------------------------ Идентификаторы документов завязанных на один бакет:
        # Все остальные документы на других обработчиках:
        self.main_data_list_ids_other_documents = config.main_data_list_ids_other_documents
        # Айди под нераспознанные документы:
        self.main_data_list_id_for_unrecognized_documents = config.main_data_list_id_for_unrecognized_documents
        # Вычисляемые:
        # Все айди из конфига:
        self.main_data_list_ids_fom_config = [conf.main_data_list_id for conf in self.config]
        # Сумма айди для проверки в planer.received_forms:
        self.main_data_list_ids_for_check_in_minio = (
                self.main_data_list_ids_other_documents +
                self.main_data_list_ids_fom_config +
                [self.main_data_list_id_for_unrecognized_documents]
        )

        self.minio_config = minio_config
        self.db_config = db_config
        self.bucket_name = self.minio_config.bucket_name

        self.file_extensions_from_minio = ['xls', 'xlsm', 'xlsx', 'xlsb'] \
            if file_extensions_from_minio is None else file_extensions_from_minio

        # --------------------------------------------------------- 'MINIO'
        self.minio_connection = MinioConnection(config=self.minio_config).get_connect()

        # Инициализация менеджера MinIO хранилища:
        self.minio_manager = MinIOManager(minio_connection=self.minio_connection)

        # --------------------------------------------------------- 'DS_PROJECT_DB'
        # Создаем объект engine для подключения через SQLAlchemy к бд:
        self.engine: Engine = EngineDBMaker(config=self.db_config).get_engine()

    # ---------------------------------------------------- Методы обеспечения (вспомогательные):

    @staticmethod
    def now_date_time_tz():
        """
            Возвращает текущую дату и время с учётом часового пояса Москвы.
        """
        return pendulum.now(tz="Europe/Moscow")

    def print_log(self, msg: str) -> None:
        """
            Вывод в консоль лога, если self.display True/
        """

        if self.display:
            print(msg)

    def get_new_file_names(self) -> list[str] | None:
        """
            * Функция выполняет логику:
                1. проверку в бд Postgres на наличие имеющихся файлов.
                2. проверку в МИНИО хранилище облачном на наличие имеющихся файлов.
                3. Их разница равна новым файлам в облачном хранилище.

            :return: Список новых файлов
        """

        received_forms_service = ReceivedFormsTypicalQueries(
            engine=self.engine,
            main_data_list_id=self.main_data_list_ids_for_check_in_minio
        )

        # 1. Получаем список имен имеющихся файлов
        old_files_from_received_forms = received_forms_service.get_old_files_id_received_forms()

        # 2. Получаем список новых файлов:
        return self.minio_manager.get_new_file_names(
            bucket_name=self.bucket_name,
            file_extension=self.file_extensions_from_minio,
            old_file_names=old_files_from_received_forms
        )

    def get_file_from_minio_by_name(self, file_name: str) -> tuple[bytes, dict]:
        """
            Извлечение файла из бакета МИНИО по имени.
        """

        file_container = self.minio_manager.get_file_container(
            file_name=file_name,
            bucket_name=self.bucket_name
        )

        file = self.minio_manager.get_bytefile_from_minio(file_container=file_container)
        metadata = self.minio_manager.get_file_metadata(file_container=file_container)

        return file, metadata

    @staticmethod
    def get_init_excel_converter(xl_bytes_file: bytes, file_name: str) -> ExcelFileConverter:
        """
            Инициализация экземпляра конвертора для конкретного эксель файла.
            Подготовленный экземпляр предназначен для выполнения работ по конвертированию
            на более нижних уровнях логики:
                Справочно:
                    Получение файла эксель из байтов в openpyxl,
                    при необходимости выполняется конвертация из устаревших форматов в современные.
        """

        return ExcelFileConverter(xl_bytes_file, file_name)

    # ---------------------------------------------------- Методы обработки результатов:
    def save_errors(
            self,
            file_name: str,
            error: str,
            reported_date,
            company_id: int | None,
            company_name: str | None,
            # Должен попадать айди
            main_data_list_id: int,
    ) -> None:
        """
            Метод инкапсулирует логику сохранения ошибок, возникающих на уровне кастомных обработчиков целевых ячеек.
            Для данных ошибок в отличие от "save_errors_from_file_template", уже будет иметься некий набор полученных
            данных (okpo, company_name, ...), который позволит идентифицировать компанию приславшую файл по записи в
            бд.

            Для тестирования имеется флаг: self.testing_mode (выполни работу, если не режим тестирования)
        """

        if self.testing_mode is False:

            received_forms_service = ReceivedFormsTypicalQueries(
                engine=self.engine,
                main_data_list_id=main_data_list_id
            )

            received_forms_service.insert_report_data_with_transaction(
                error=error,
                file_name=file_name,
                # SQLAlchemy корректно конвертирует: Python datetime → PostgreSQL timestamp:
                reported=reported_date,  # Логическая дата
                loaded=self.now_date_time_tz(),  # Загружено
                received=self.now_date_time_tz(),
                company_id=company_id,
                company_name=company_name,
                # Для ошибок всегда будет иметь значение:
                is_correct=False,
                use=False
            )

    pass

    # ---------------------------------------------------- Метод обработки файлов:
    def _process_file(self, file_name: str) -> None:
        """
            Метод обработки одного файла.

            :param file_name: Имя файла.
            :return: None.
        """

        # ------------------ Эти параметры будут одинаковы для всех листов одной формы
        #                       (будут перезаписываться при итерациях):
        form_title = None
        handler = None
        main_data_list_id = None

        # ------------------ Данные за листы:
        sheets_data: dict = {}

        # ---------------------------------------------------------------------
        xl_bytes_file, metadata = self.get_file_from_minio_by_name(file_name=file_name)

        # Прокидываем метаданные файла в обработчик.
        sheets_data['metadata'] = metadata

        xl_wb: Workbook = self.get_init_excel_converter(
            file_name=file_name,
            xl_bytes_file=xl_bytes_file
        ).get_xl_workbook()

        # Обработка листов в книге:
        wb_handler = WbHandlerTools(xl_wb)

        for num, (df_sheet, sheet_name) in enumerate(wb_handler.get_next_df_sheet(), start=1):

            # Верификация листа в документе по типу формы эксель для заполнения:
            form_type_verificator = FormTypeVerificator(df=df_sheet, form_config=self.config, display=True)

            # Сканирование листа, идентификация формы:
            result_sheet_form: tuple[Form, str] | None = form_type_verificator.verification_form()

            # Если не было найдено соответствие формы - вернется None:
            if result_sheet_form is None:

                self.print_log(f"{num}. Пропуск обработки листа [{sheet_name}]")

            # Если форма идентифицирована:
            else:
                form, sheet_form_df_name = result_sheet_form

                # Присваиваем глобальным переменным в методе
                form_title = form.title
                handler = form.handler
                main_data_list_id = form.main_data_list_id

                tmp_sheets_data: dict = {sheet_form_df_name: df_sheet}
                sheets_data = sheets_data | tmp_sheets_data

        if handler:

            # ---------------------------------------
            try:
                # Полная обработка файла, согласно метода класса-обработчика:
                handler.execute(
                    data=sheets_data,
                    parent_self=self,
                    form_title=form_title,
                    file_name=file_name,
                    form_main_data_list_id=main_data_list_id,
                )
            except AccessErrorToSheet as e:
                e.data['form_main_data_list_id'] = main_data_list_id
                raise e

            except Exception as e:
                raise Exception(
                    f'⛔️ Невозможно выполнить обработку документа: [{file_name}]. '
                    f'Непредвиденная ошибка в кастомном обработчике формы [{form_title}]: [{e}]'
                ) from e

        else:
            self.print_log(f"⏭️ Пропуск обработки файла: [{file_name}]")

    def process_file(self, file_name: str) -> None:
        """
            Оборачивает основной метод для перехвата ошибок.
        """

        try:

            self._process_file(file_name)

        except AccessErrorToSheet as e:
            print(str(e))
            print('Пропуск файла.')
            # Пишем в received_forms ошибку.
            # self.save_errors(
            #     file_name=file_name,
            #     reported_date=None,
            #     company_id=None,
            #     company_name=None,
            #     error=str(e),
            #     # main_data_list_id=e.data['form_main_data_list_id']
            #     main_data_list_id=self.M
            # )

        # except (FormHandlerResultsSaveError,) as e:   # todo !!
        #     print(str(e))
        #     # Пишем в received_forms ошибку.
        #     self.save_errors(
        #         file_name=file_name,
        #         reported_date=None,
        #         company_id=None,  # todo !!
        #         company_name=None,  # todo !!
        #         error=str(e)
        #     )

    def run_pars(self):
        """
            Полный цикл обработки поступивших файлов.
            :return:
        """

        print(
            f'\n\n'
            '================================================================================='
            '=========================\n'
            '================================================================================='
            '=========================\n'
            f'♻️ ============================================ *** Старт получения списка новых файлов  *** >> >>\n'
            '================================================================================='
            '=========================\n'
            f'\n\n'
        )

        # 1. ------------------------------------ Получаем список новых файлов:
        new_file_names_list = self.get_new_file_names()

        print(new_file_names_list)

        # Сколько новых файлов?
        count_new_file_names = len(new_file_names_list)

        if count_new_file_names == 0:
            print(
                f'\n'
                '🟢 В MINIO нет новых файлов!'
            )

            return None

        print(
            f'\n'
            f'📩 Получено новых файлов: {count_new_file_names}\n'
        )

        formating_data = PPrintInit().set_params(compact=False).pformat(object=new_file_names_list)
        # logger.coloring_log_info(text=f'📁:\n{formating_data}', color=ColorPrintPatterns.BACK_CYAN)

        print(formating_data)

        # 2. ------------------------------------ :
        print(
            f'\n\n'
            '================================================================================='
            '=========================\n'
            '================================================================================='
            '=========================\n'
            f'♻️ ============================================ *** Старт обработки новых файлов  *** >> >>\n'
            '================================================================================='
            '=========================\n'
            f'\n\n'
        )

        for numb, file_name in enumerate(new_file_names_list, start=1):
            # # Контейнер под список ошибок по содержанию документа -> запись в 1 поле в строке:
            # error_string: str = ''

            print(
                f"\n"
                '🔰 =============================================================================='
                '=========================\n'
                f"\n"
                f"🔰 *** Старт обработки файла № [{numb}]: [{file_name}]"
                f"\n"
                '🔰 =============================================================================='
                '=========================\n'
            )

            # try:
            # 1. ================================= Обработка файла (сбор данных) в -> self.result_parsing:
            self.process_file(file_name=file_name)
            # Оставлено на случай, если нужно будет выводить в лог результат по листу.
            # self.print_log(f"Пропуск обработки файла [{file_name}]")
