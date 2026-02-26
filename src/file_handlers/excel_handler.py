"""
    Универсальный обработчик эксель файлов с отчетами.
"""

# -------------------------------- Стандартные модули
# -------------------------------- Сторонние библиотеки
import pendulum
from pandas import DataFrame
from sqlalchemy.engine import Engine
from sqlalchemy.engine.base import Connection

# -------------------------------- Локальные модули
from src.repositories.ds_progect.planer_schem.received_forms.typical_db_queries import ReceivedFormsTypicalQueries
from src.universal_excel_parser.excel_parser import ExcelWbParser  # ExcelSheetParser,
from src.universal_excel_parser.models import ParsingSheetProtocol
from src.xl_converter.converter import UnexpectedConvertLegacyFileExcelError
from src.minio_manager.minio_manager import MinIOManager
from src.minio_manager.minio_engine import MinioConnection
from src.universal_excel_parser.custom_errors import *
from src.sql_alchemy_tools.configs_db import AirflowConfigDBMaker, OutsideConfigDBMaker
from src.minio_manager.configs_minio import OutsideConfigMinIO, AirflowConfigMinIO
from src.sql_alchemy_tools.engine_maker import EngineDBMaker
from src.sql_alchemy_tools.decorators import TransactionalMethod
from src.file_handlers.injections_interface import InjectionBase
from src.beauty_printer.structure_printer import PPrintInit
# from src.beauty_printer.color_logger import ColorLogger
# from src.beauty_printer.color_patterns import ColorPrintPatterns
from src.universal_excel_parser.excel_sources import ExcelFileConverter

# from src.archivers.zip_tools import ByteZipHandler

# from src.sql_alchemy_tools.sql_executer import SQLExecuter

# try:
#     from src.beauty_printer.color_loggers.airflow_logger_factory import create_color_logger
# except ImportError:
#     from src.beauty_printer.color_loggers.outside_logger_factory import create_color_logger

    # print('Скрипт запущен вне среды Airflow! Вместо LoggingMixin (Airflow) импортирован модуль logging.')

# logger = create_color_logger()


# ======================================================================================================================
class ExcelFilesHandler:
    """
        Обработчик поступивших форм с данными от контр агентов.
        Класс обеспечивает обработку бизнес логики и является "слоем ДОМЕН" в общей архитектуре.

        Основная логика:

            1. Определение новых файлов в МИНИО.
            2. Обработка этих файлов, сохранение результатов в список словарей.
            3. Сохранение данных в бд.
    """

    REASON_PRINT = (
        "\n"
        "❌ -------------------------------------- Пропуск обработки файла: [{file_name}]!\n"
        "Причина: {error}"
        "\n"
    )

    REPORT_INSERT_LOG = (
        f"\n"
        f"➕ Выполнена запись в БД об обработке файла с описанием ошибки!"
    )

    EXCEL_EXTENSIONS = ['xls', 'xlsm', 'xlsx', 'xlsb']

    # todo Переместить все параметры в конфиг единый? Включить туда доп параметры различные?
    def __init__(
            self,
            protocols: list[ParsingSheetProtocol] | ParsingSheetProtocol,
            db_config: AirflowConfigDBMaker | OutsideConfigDBMaker,
            minio_config: OutsideConfigMinIO | AirflowConfigMinIO,
            main_data_list_id: int,
            injection_methods: InjectionBase = None,
            file_extensions_from_minio: list | None = None,
            testing_mode: bool = False,
    ):
        # ------------------------------------------ Инициализация переменных:
        self.protocols = protocols
        self.minio_config = minio_config
        self.db_config = db_config
        self.bucket_name = self.minio_config.bucket_name
        self.main_data_list_id = main_data_list_id
        self.injection_methods = injection_methods
        self.file_extensions_from_minio = self.EXCEL_EXTENSIONS \
            if file_extensions_from_minio is None else file_extensions_from_minio
        self.testing_mode = testing_mode

        # --------------------------------------------------------- 'MINIO'
        self.minio_connection = MinioConnection(config=self.minio_config).get_connect()

        # Инициализация менеджера MinIO хранилища:
        self.minio_manager = MinIOManager(minio_connection=self.minio_connection)

        # --------------------------------------------------------- 'DS_PROJECT_DB'
        # Создаем объект engine для подключения через SQLAlchemy к бд:
        self.engine: Engine = EngineDBMaker(config=self.db_config).get_engine()

        # Работа с таблицей received_forms (!жесткая связь кода согласно бизнес-процессов):
        self.received_forms_service = ReceivedFormsTypicalQueries(
            engine=self.engine,
            main_data_list_id=self.main_data_list_id
        )

        # Итоговые обработанные данные:
        self.result_parsing: dict = {}
        # self.warnings: list[dict] = []

    # ---------------------------------------------------------
    # ---------------------------------------------------------
    @staticmethod
    def now_date_time_tz():
        """
            Возвращает текущую дату и время с учётом часового пояса Москвы.
        """
        return pendulum.now(tz="Europe/Moscow")

    def current_month_end(self):
        """
            Возвращает первый день текущего месяца в виде строки "ГГГГ-ММ-ДД".
        """
        return self.now_date_time_tz().end_of('month').to_date_string()  # "2025-04-30"

    def current_date(self):
        """
            Возвращает текущую дату в формате "YYYY-MM-DD" (без времени).
        """
        return self.now_date_time_tz().to_date_string()  # "2025-04-11" (сегодня)

    def last_month_start(self):
        """
            Начало прошлого месяца (например, если сейчас апрель 2025 → март 2025-03-01) # "2025-03-01"
        """
        return self.now_date_time_tz().subtract(months=1).start_of("month").to_date_string()

    def extract_parsed_cell_data(self, title_key: str) -> any:
        """
            Извлечение необходимых данных из контейнера с собранными и провалидированными данными парсинга
            по ключу (по title).

            Структура данных:

                result_parsing = {
                    title: {   # Ключ для поиска в словаре.
                        'target_cell_name': target_cell_name,
                        'data': processed_data,
                    }
                }

            * Внимание, на пустые значения не выбрасывается ошибка! Это может быть ожидаемым значением,
            кроме того, различные этапы валидации были выполнены до извлечения.
            Если данные по какой-то, вдруг, причине будут не валидными, сработает контур отлова ошибок на уровне
            записи в бд.

            :param title_key: Ключ в словаре с результатами парсинга "result_parsing"
            (передается из атрибута title класса ParsingProtocol).
            :return: Искомые данные.
        """

        # Обращение в словаре по ключу (title в протоколе) к вложенному словарю с данными:
        result_parsing: dict = self.result_parsing.get(title_key)

        # Обращение во вложенном словаре по ключу 'data' непосредственно к самим данным парсинга:
        return result_parsing.get('data') if result_parsing else None

    def get_new_file_names(self) -> list[str] | None:
        """
            * Функция выполняет логику:
                1. проверку в бд Postgres на наличие имеющихся файлов.
                2. проверку в МИНИО хранилище облачном на наличие имеющихся файлов.
                3. Их разница равна новым файлам в облачном хранилище.

            :return: Список новых файлов
        """

        # 1. Получаем список имен имеющихся файлов:
        old_files_from_received_forms = self.received_forms_service.get_old_files_id_received_forms()

        # 2. Получаем список новых файлов:
        return self.minio_manager.get_new_file_names(
            bucket_name=self.bucket_name,
            file_extension=self.file_extensions_from_minio,
            old_file_names=old_files_from_received_forms
        )

    def save_warnings(self, con_db: Connection, rf_id: int) -> None:
        """
            Запись warnings.
        """

        print('\n\n')
        report_data: dict | None = self.extract_parsed_cell_data('report_data')

        warnings: list | None = report_data.get('warnings') if report_data else None
        print('! Получены варнинги:', warnings)

        print('\n\n')

        # Если есть warnings:
        # if self.warnings:
        if warnings:

            # DataFrame из warnings:
            warnings_df: DataFrame = DataFrame(warnings)

            # Присваиваем _id
            warnings_df['form_id'] = rf_id
            warnings_df['type'] = 11
            print('! warnings_df')
            print(warnings_df)

            # Запись в таблицу предупреждений:
            warnings_df.to_sql(name='warnings', schema='planer', con=con_db, if_exists='append', index=False)

    @TransactionalMethod
    def save_errors(self, conn: Connection, file_name: str, error: str) -> None:
        """
            Метод инкапсулирует логику сохранения ошибок, возникающих на уровне кастомных обработчиков целевых ячеек.
            Для данных ошибок в отличие от "save_errors_from_file_template", уже будет иметься некий набор полученных
            данных (okpo, company_name, ...), который позволит идентифицировать компанию приславшую файл по записи в
            бд.

            Для тестирования имеется флаг: self.testing_mode (выполни работу, если не режим тестирования)
        """

        # todo old save_errors_from_custom_cell_handler:  объединить описание с save_errors_from_file_template!

        if self.testing_mode is False:
            company_data: tuple | None = self.extract_parsed_cell_data('okpo')
            company_id: int = company_data[1] if company_data else None

            # Устарело с изменением логики.
            # self.received_forms_service.insert_report_data_with_transaction(
            #     error=error,
            #     file_name=file_name,
            #     # SQLAlchemy корректно конвертирует: Python datetime → PostgreSQL timestamp:
            #     reported=self.now_date_time_tz(),
            #     loaded=self.now_date_time_tz(),
            #     received=self.now_date_time_tz(),
            #     # Конкретно для случая, когда возникают ошибки в кастомных обработчиках:
            #     company_id=company_id,
            #     company_name=self.extract_parsed_cell_data('company_name'),
            #     # Для ошибок всегда будет иметь значение:
            #     is_correct=False,
            #     use=False
            # )

            # Параметры для записи в received_forms:
            params_report_row: dict = {
                'error': error,
                'file_name': file_name,
                # SQLAlchemy корректно конвертирует: Python datetime → PostgreSQL timestamp:
                'reported': self.extract_parsed_cell_data('report_date'),
                'loaded': self.now_date_time_tz(),
                'received': self.now_date_time_tz(),
                'company_id': company_id,
                'company_name': self.extract_parsed_cell_data('company_name'),
                # Для ошибок всегда будет иметь значение:
                'is_correct': False,
                'use': False
            }

            # Запись в received_forms:
            _id = self.received_forms_service.insert_report_data_without_transaction(conn=conn, **params_report_row)

            params_report_row['id'] = _id

            # здесь извлекаем warnings из ошибки
            # Запись warnings:
            self.save_warnings(con_db=conn, rf_id=_id)

    def inject_custom_methods_for_save_data(self, conn: Connection, received_forms_report_row: dict) -> None:
        """
            Принимает внешнюю зависимость (частные реализации сохранения данных) и встраивает в общую конструкцию,
            оборачиваемую транзакцией.
            Основная работа: вызывает метод содержащий логику сохранения данных в другие зависимые таблицы.

            :param conn: Объект подключения к бд.
            :param received_forms_report_row: Данные об отчете внесенные в таблицу received_forms \
                (создается на каждый обработанный документ).
        """

        if self.injection_methods is not None:
            self.injection_methods.implement(
                conn=conn,
                result_parsing=self.result_parsing,
                received_forms_report_row=received_forms_report_row
            )

    @TransactionalMethod
    def save_data_to_tables_if_success_processed(self, conn: Connection, file_name: str) -> None:
        """
            Принимает инъекцию дополнительных сохраняемых данных (методы \
            функции сохранения данных в другие зависимые таблицы, под конкретный тип документа).

            Для тестирования имеется флаг: self.testing_mode (выполни работу, если не режим тестирования)

            :param file_name: Имя файла подвергнутого обработке.
            :param conn: Подключение переданное из декоратора (при вызове метода conn не предается).
            :return: Выполнит insert запросы.
        """

        if self.testing_mode is False:
            # todo Необходимо скорректировать логику, так, что бы легко можно было изменять params_report_row,
            #  желательно при инжектировании, однако, сейчас это не возможно
            #  (запись в received_forms происходит до self.inject_ ...), кроме того,
            #  self.extract_parsed_cell_data('okpo') - это костыль (бизнес логика) - необходимо переработать
            #  для гибкой настройки.

            # Получить параметры из результатов парсинга:
            company_data: tuple | None = self.extract_parsed_cell_data('okpo')  # todo
            company_id: int = company_data[1] if company_data else None  # todo

            # Параметры для записи в received_forms:
            params_report_row: dict = {  # todo
                'error': None,
                'file_name': file_name,
                # SQLAlchemy корректно конвертирует: Python datetime → PostgreSQL timestamp:
                'reported': self.extract_parsed_cell_data('report_date'),
                'loaded': self.now_date_time_tz(),
                'received': self.now_date_time_tz(),
                'company_id': company_id,
                'company_name': self.extract_parsed_cell_data('company_name'),
                # Для ошибок всегда будет иметь значение:
                'is_correct': True,
                'use': True
            }

            # Запись в received_forms:
            _id = self.received_forms_service.insert_report_data_without_transaction(conn=conn, **params_report_row)

            params_report_row['id'] = _id

            # Запись warnings:   # тут сохраняем из результатов берем warnings
            self.save_warnings(con_db=conn, rf_id=_id)

            # Принимает инъекцию дополнительных сохраняемых данных:
            self.inject_custom_methods_for_save_data(
                conn=conn,
                received_forms_report_row=params_report_row,
            )

    def get_file_from_minio_by_name(self, file_name: str) -> bytes:
        """
            Извлечение файла из бакета МИНИО по имени.
        """

        file_container = self.minio_manager.get_file_container(
            file_name=file_name,
            bucket_name=self.bucket_name
        )

        return self.minio_manager.get_bytefile_from_minio(file_container=file_container)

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

    def _execute_parsing_file_core(self, file_name: str, xl_bytes_file: bytes) -> None:
        """
            Логика обработки файлов эксель.
        """

        excel_converter: ExcelFileConverter = self.get_init_excel_converter(
            file_name=file_name,
            xl_bytes_file=xl_bytes_file
        )

        wb_parser = ExcelWbParser(
            file_name=file_name,
            protocols=self.protocols,
            excel_converter=excel_converter,
            db_service=self.received_forms_service,
        )
        result_parsing: dict = wb_parser.execute_parsing_wb()

        # Контейнер для результатов обработки документа.
        self.result_parsing = self.result_parsing | result_parsing

    def execute_parsing_file_core_wrapper(self, file_name: str, xl_bytes_file: bytes) -> None:
        """
            Метод-обертка для корректной передачи полезных данных (спарсенных) из низших слоев на верхний (текущий).
            Логика:
                В случае ошибок на низшем (перехват ошибок, сохранение результатов в self.result_parsing,
                проброс ошибки выше).
        """

        # todo: переделать в декоратор единый!

        try:

            # Основная логика обработки эксель файлов:
            self._execute_parsing_file_core(file_name, xl_bytes_file)

        # Ловим только кастомные ошибки - у них гарантировано есть .data
        except BaseExcelParserError as e:
            # Сначала обновляем результаты в текущем классе
            # (запись ошибки завязана на self.result_parsing а не из непосредственно из ошибки):
            self.result_parsing = self.result_parsing | e.data
            # После обновляем контейнер ошибки полными данными:
            e.data = self.result_parsing
            raise e

        # Другие ошибки:  # todo: нужно ли это?
        except Exception as e:
            raise e

    def _execute_parsing_file(self, file_name: str) -> None:
        """
            Метод обработки одного файла.

            :param file_name: Имя файла.
            :return: None.
        """

        xl_bytes_file = self.get_file_from_minio_by_name(file_name=file_name)

        """
        Данный участок кода был предназначен для обработки архивов прямо из МИНИО минуя предварительную распаковку на 
        ранних этапах (перед загрузкой в МИНИО). Однако, данных подход ломает глобальную логику и может вызвать 
        в последующем ошибки: в одном архиве потенциально может находиться несколько эксель файлов, а в received_forms"
        запись будет только для одного файла - архива. 
        
        В связи с этим, решено оставить код для будущих потенциальных случаев, когда придется ломать глобальную логику 
        в силу бизнес процессов и нюансов, но в настоящем перенести процесс распаковки в другой даг 
        (этап получения данных) - это позволит оставить общий pipeline идемпотентным.
        
        # ------------------------------------------ feature
            def process_if_zip(self, bytefile: bytes, file_name: str) -> list[bytes]:
        
        #     Если файлы являются зип архивами.
        #     Выполняется логика проверки на принадлежность, распаковка и выборка файлов с требуемым расширением.
        

        zip_tool = ByteZipHandler(bytefile, file_extensions=self.EXCEL_EXTENSIONS)

        if zip_tool.is_zipfile:
            print(f'Начало обработки вложений в zip файле: [{file_name}]...')
            return zip_tool.get_files()
        else:
            return [bytefile]
        
        # todo: вставить конвертор зип
        xl_byte_files: list = self.process_if_zip(bytefile=xl_bytes_file, file_name=file_name)

        for xl_byte_file in xl_byte_files:
            # todo:кортеж с именем вложения и байты (опционально)
            # print(f'Начало обработки вложений в zip файле: [{file_name}]...')

            # Основная логика обработки эксель файлов:
            self._process_file_core(file_name, xl_byte_file)
        # ------------------------------------------
        """
        # Основная логика обработки эксель файлов:
        self.execute_parsing_file_core_wrapper(file_name, xl_bytes_file)

    # def process_file(self, file_name: str) -> None:
    #     """
    #         Логика обработки файла (верхне уровневая обертка).
    #
    #         :param file_name: Имя файла.
    #         :return: None.
    #     """

    def execute_parsing_file(self, new_file_names_list):
        """
            Процесс обработки одного файла.
        """

        for numb, file_name in enumerate(new_file_names_list, start=1):

            # Контейнер под список ошибок по содержанию документа -> запись в 1 поле в строке:
            error_string: str = ''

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

            try:

                # 1. ================================= Обработка файла (сбор данных) в -> self.result_parsing:
                self._execute_parsing_file(file_name=file_name)  # container_data=self.result_parsing,

            # ============================================ Обработка различных уровней ошибок:

            # I / [Уровень: критические ошибки (ошибки шаблона: смещение, содержание шаблона)]:
            # -> запись в planer.received_forms
            # Логика: дальнейшая обработка не имеет смысла, по этому запись реагирует на ближайшую ошибку!
            except (
                    VerificationTargetCellPositionError,
                    MarkersInspectionError,
                    UnexpectedConvertLegacyFileExcelError,
                    # -----------------------------------
                    AccessErrorToSheet,
                    # RenameColumnDFError
            ) as error:

                print(self.REASON_PRINT.format(file_name=file_name, error=error))
                self.save_errors(file_name=file_name, error=str(error))
                self.result_parsing.clear()
                print(self.REPORT_INSERT_LOG)
                continue

            # II / [Уровень: ошибки обработки содержания документа (валидация содержащихся данных)]:
            # -> запись в planer.warnings
            # Логика: дальнейшая обработка не имеет смысла, но необходим весь состав ошибок, \
            # запись всех ошибок по целевым ячейкам в 1-й строке в бд!
            except CustomCellHandlerError as error:

                # todo Разобраться, не валится с нарастающим итогом ошибки (избыточно)
                # Копим ошибки:
                error_string += f'//{error}'

                # Выводим в лог каждую полученную ошибку для файла:
                print(
                    f'\n'
                    f'{error}'
                )

            # # III / [Уровень: предупреждения]:
            # except CustomCellHandlerWarning as error:
            #     self.warnings: list[dict] = error.data.get('warnings', [])

            # ==========================================================================================================
            # Если есть ошибки по содержанию документа -> запись в бд:
            if len(error_string) > 0:
                print(
                    f"\n"
                    f"❌ -------------------------------------- Пропуск обработки файла: [{file_name}]!\n"
                    f"Причины — замечания по содержанию: {error_string}"
                    f"\n"
                )

                self.save_errors(file_name=file_name, error=str(error_string))
                self.result_parsing.clear()
                print(self.REPORT_INSERT_LOG)
                continue

            else:
                self.save_data_to_tables_if_success_processed(file_name=file_name)
                self.result_parsing.clear()
                print(
                    f"\n"
                    f"➕ Выполнена запись в БД об успешной обработке файла!"
                )

    @staticmethod
    def _check_new_file_names(new_files: list) -> tuple[bool, int]:
        """
            Проверка наличия новых файлов по количеству.
        """

        number_new_files = len(new_files)

        bool_value = False if number_new_files == 0 else True

        return bool_value, number_new_files

    def run(self) -> None:
        """
            Полный цикл обработки поступивших файлов.
            :return:
        """

        log_msg_get_files = (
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

        log_msg_start = (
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

        log_msg_no_files = (
                f'\n'
                '🟢 В MINIO нет новых файлов!'
            )

        # --------------------------------------------------------------------------------------------------------------
        print(log_msg_get_files)

        # 0. ------------------------------------ Получаем список новых файлов:
        new_file_names: list = self.get_new_file_names()  # new_file_names_list

        bool_value, number_new_files = self._check_new_file_names(new_file_names)

        # 1. ------------------------------------
        if bool_value:

            print(
                f'\n'
                f'📩 Получено новых файлов: {number_new_files}\n'
            )

            formating_data = PPrintInit().set_params().pformat(object=new_file_names)
            # logger.coloring_log_info(text=f'📁:\n{formating_data}', color=ColorPrintPatterns.BACK_CYAN)

            print(formating_data)

            print(log_msg_start)

            # Основная обработка:
            self.execute_parsing_file(new_file_names)

        # 2. ------------------------------------
        else:
            print(log_msg_no_files)

# ======================================================================================================================
