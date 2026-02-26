"""
    Кастомные обработчики ячеек эксель файлов (часто применяемые, общие для стандартных проверок в документах)
"""

# ---------------------------- Базовые:
import re
from datetime import datetime
from dateutil import parser

# ---------------------------- Сторонние:
import pendulum

from src.repositories.ds_progect.planer_schem.received_forms.typical_db_queries import ReceivedFormsTypicalQueries
# ---------------------------- Локальные:
from src.universal_excel_parser.base_handlers import CellHandlerBase
from src.universal_excel_parser.custom_errors import CustomCellHandlerError


# ======================================================================================================================
class FloatConvertor:
    """
        Обработчик значений в bool.
    """

    @staticmethod
    def convert(value, round_to_number: int = 2) -> float | None:
        """
            Проверяет и преобразует значение во float.
            :param value: Любое значение для преобразования
            :param round_to_number: Количество знаков после запятой после округления.
        """

        if isinstance(value, float):
            return value

        elif isinstance(value, str):
            try:
                return round(float(value.replace(",", ".")), round_to_number)
            except ValueError:
                return None

        elif isinstance(value, int):
            try:
                return round(float(value), round_to_number)
            except ValueError:
                return None


class BoolConvertor:
    """
        Обработчик значений в bool.
    """

    def __init__(
            self,
            value,
            true_mask: list = None,
            false_mask: list = None
    ):

        self.value = value
        self.true_mask = ['да', 'yes', 'true', '1', 'y', '+', 'истина', ] if true_mask is None else true_mask
        self.false_mask = [
            'нет', 'no', 'false', '0', 'n', '-', 'ложь', 'nan', 'none', 'null', ''
        ] if false_mask is None else false_mask

    def check_bool(self) -> bool:
        return isinstance(self.value, bool)

    def convert(self) -> bool:
        """
            Проверяет и преобразует текст в булево значение.
            Поддерживает: строки ('Да/Нет'), числа (1/0), булевы значения, None.

            :return: Соответствующее "BOOL" значение.
            :raises ValueError: Если значение не может быть преобразовано
        """

        if self.check_bool():
            return self.value

        elif self.value is None:  # todo ?
            # Принудительное приведение к bool:
            print('Значение is None, будет возвращено False')
            return False

        else:
            str_value = str(self.value).lower().strip()

            if str_value in self.true_mask:
                return True

            elif str_value in self.false_mask:
                return False

            else:
                clean_line: str = TextCleaner.clean_up_line_except_letters_numbers(self.value)
                try:
                    return bool(clean_line)
                except (ValueError, TypeError):
                    raise CustomCellHandlerError(f'Не удалось преобразовать [{self.value}] в булево значение')


    # @staticmethod
    # def _convert(value) -> bool: # todo Удалить после проверки, что больше нигде не используется
    #     """
    #         Проверяет и преобразует текст в булево значение.
    #         Поддерживает: строки ('Да/Нет'), числа (1/0), булевы значения, None.
    #
    #         :param value: Любое значение для преобразования
    #         :return: Соответствующее "BOOL" значение.
    #         :raises ValueError: Если значение не может быть преобразовано
    #     """
    #
    #     if isinstance(value, bool):
    #         return value
    #
    #     if value is None:
    #         return False
    #
    #     str_value = str(value).lower().strip()
    #
    #     true_values = ['да', 'yes', 'true', '1', 'y', '+']
    #     false_values = ['нет', 'no', 'false', '0', 'n', '-']
    #
    #     if str_value in true_values:
    #         return True
    #     elif str_value in false_values:
    #         return False
    #
    #     try:
    #         num = float(value)
    #         return bool(num)
    #     except (ValueError, TypeError):
    #         print(f'Не удалось преобразовать [{value}] в булево значение, возвращено "False"')
    #         return False


class TextCleaner:
    """
        Очистка строки от мусорных символов:
    """

    def __init__(self):
        pass

    @staticmethod
    def clean_up_line_except_letters_numbers(line: any) -> str:
        """
            Метод очистки строки от символов (удаляем всё, кроме букв и цифр `\W` = `[^a-zA-Z0-9]`).

            :param line: Исходная входная строка.
            :return: Очищенная и исправленная строка.
        """

        return re.sub(r'[\W]+', '', str(line))

    def clean_up_line_nan_none(self, line):
        """
            Метод очистки строки от символов (удаляем всё, кроме букв и цифр) + удаляем нет|nan|none вхождения.
            :param line: Исходная входная строка.
            :return: Очищенная и исправленная строка.

            Old: cleaned = re.sub(r'[\s\-―*_]+', '', str(line).lower())  # удаляем все указанные символы
        """

        # Удаляем всё, кроме букв и цифр `\W` = `[^a-zA-Z0-9]`
        cleaned_tmp = self.clean_up_line_except_letters_numbers(line)

        # удаляем варианты "нет", "nan" и "None"
        cleaned = re.sub(r'\b(нет|nan|none)\b', '', cleaned_tmp, flags=re.IGNORECASE)

        return cleaned

    def check_line_empty(self, line) -> bool:
        """
            Метод проверки строки на пустоту, учитывая различные символы вместо реальных значений.
            :param line: Входная строка.
            :return: True or False.
        """

        return False if len(self.clean_up_line_nan_none(line)) == 0 else True


class IntConvertor:
    """
         Обработчик для ячейки содержащей период отчета ['D6'].
    """

    @staticmethod
    def convert(value: str | int) -> int | None:
        """
            Осуществляет приведение содержимого ячейки "str" в "int".

            :param value: Строка вида "1231244265".
            :return: Преобразованная строка в int, готовая к сохранению или None.
        """

        if isinstance(value, int):
            return value

        elif isinstance(value, str):
            try:
                return int(value.strip().replace(",", "."))
            except ValueError:
                return None

        elif isinstance(value, float):
            return value if value.is_integer() else None


class FindNanTextHandler(CellHandlerBase, TextCleaner):
    """
        Обработчик для ячеек с текстовой информацией. Осуществляет проверку на пустоту с учетом пустых данных,
        включая мусорные символы вместо требуемых значений.
    """

    def __init__(self):
        super().__init__()

    # Переопределяем метод:
    def set_process(self, cell_data):  # , title: str | None = None
        """
            Обработка содержимого ячейки.

            :param cell_data: Данные ячейки, подлежащие обработке.
            # :param title: Название данных, например номер пункта в документе .
            :return: Исходные данные, если пройдена проверка.
        """

        # in_point = f'в пункте {title}' if title else ''
        # in_point = title if title else ''

        if not cell_data or not self.check_line_empty(cell_data):
            raise CustomCellHandlerError(
                f'Не заполнено обязательное поле. '
                f'Причины: ячейка пустая или содержит символы '
                f'("_", "-", "―", "*", "нет", "nan", "none" и другие) '
                f'вместо необходимых данных.'
            )

        return cell_data


class CompanyNameHandlerByNNP(CellHandlerBase):
    """
        Обработчик для ячеек с текстовой информацией. Осуществляет проверку на пустоту с учетом пустых данных,
        включая мусорные символы вместо требуемых значений.
    """

    def __init__(self):
        super().__init__()
        self.find_nan_text_handler = FindNanTextHandler()

    def get_report_date(self):
        """
            Получаем данные из документа, предварительно полученные обработчиком для обработки (связанные данные)

            example = {
                'report_date': {'target_cell_name': 'D6', 'data': '2025-05-01'},
                'employee_full_name': {'target_cell_name': 'C11', 'data': 'Старцева Елена Николаевна'},
                'employee_post': {'target_cell_name': 'C12', 'data': 'Начальник управления логистики'},
                'employee_phone_number': {'target_cell_name': 'C13', 'data': '8-861-200-**-72'},
                'employee_email': {'target_cell_name': 'E13', 'data': '*****va@i-npz.ru'}
            }

            :return:
        """

        # Если есть данные (! Важно: если это первая точка шага, то данных не будет):
        if self.processed_data:

            # Обращаемся к title, к конкретному названию шага:
            report_date_container = self.processed_data.get('report_date')

            if report_date_container:

                # 1. Получение значение company_name:
                processed_data: str = report_date_container.get('data')

                return processed_data

            else:
                raise ValueError(
                    '⛔️ Невозможно выполнить проверку, в документе отсутствуют данные необходимые '
                    'для дальнейшей обработки.'
                )
        else:
            raise ValueError('⛔️ Невозможно выполнить обработку данных, отсутствуют связанные данные.')

    # Переопределяем метод:
    def set_process(self, cell_data):
        """
            Обработка содержимого ячейки.

            :param cell_data: Данные ячейки, подлежащие обработке.
            :return:
        """

        # Получаем инициализированный экземпляр класса для выполнения запросов к бд из класса верхнего уровня:
        db_manage = self.kwargs_data.get('db_manage')
        file_name_value = self.kwargs_data.get('file_name')

        # -------------------------------------------- Обработка:
        company_name_value = self.find_nan_text_handler.set_process(cell_data)
        company_name_value = company_name_value.strip()
        report_date_value = self.get_report_date()

        # Выполнение запроса, БД DS_PROJECT:
        result_query = db_manage.check_report_company_name(
            report_date_value,
            company_name_value,
            file_name_value,
        )

        # Если в бд уже есть запись - значит:
        if result_query:
            raise CustomCellHandlerError(
                f'⛔️ Сработала защита от дублирования данных! В базе данных уже есть запись для данной компании '
                f'[{company_name_value}] о получении файла [{file_name_value}] на дату [{report_date_value}]'
            )

        return cell_data


class MonthReportHandler(CellHandlerBase):
    """
        f
    """

    MONTHS = {
        'январь': '01',
        'февраль': '02',
        'март': '03',
        'апрель': '04',
        'май': '05',
        'июнь': '06',
        'июль': '07',
        'август': '08',
        'сентябрь': '09',
        'октябрь': '10',
        'ноябрь': '11',
        'декабрь': '12'
    }

    def get_month_from_report_period(self, month_raw: str) -> str:
        """
            Конвертирует строку с месяцем 'MM' в порядковый номер месяца.

            :param month_raw: Поле месяц из графы "ПЕРИОД ОТЧЕТА" из документа эксель, например "апрель".
            :return 'MM'
        """

        # Входной месяц строка из документа:
        clean_month = month_raw.strip().lower()

        month_int = None

        for month in self.MONTHS.keys():
            # Сопоставление входящего месяца с эталоном в словаре месяцев, через поиск по подстроке:
            if month in clean_month:
                month_int = self.MONTHS[month]
                break

        if month_int is None:
            raise CustomCellHandlerError(
                f'\n'
                f'ошибка обработки графы "ПЕРИОД ОТЧЕТА", не удалось распознать месяц отчета, '
                f'исходное значение в документе: [{month_raw}]'
            )

        print(
            f'\n'
            f'Преобразованное значение месяца из графы "ПЕРИОДА ОТЧЕТА": [{month_int}], '
            f'исходное значение в документе [{month_raw}]'
        )

        return month_int

    def set_process(self, cell_data) -> str | None:
        """
            Обработка содержимого ячейки.
            :param cell_data: Данные ячейки, подлежащие обработке.
        """

        # month_str -> int
        return self.get_month_from_report_period(str(cell_data))


class YearAndFullReportPeriodHandler(CellHandlerBase):
    """
        Обработка года из даты периода отчета.
        Валидация всей даты периода отчета.
        # Период отчета: report_date_year + report_date_month = report_date
    """

    def __init__(self, key_month: str = 'report_date_month'):

        super().__init__()  # Получаем из базового класса атрибуты, где хранятся результаты парсинга и дб клиент.

        self.key_month = key_month

        # Возвращает текущую дату и время с учётом часового пояса Москвы.
        self.now_date_time_tz = pendulum.now(tz="Europe/Moscow")

        # Начало текущего месяца:
        self.current_month_start = self.now_date_time_tz.start_of('month').to_date_string()  # "2024-06-01"

        # Начало прошлого месяца (например, если сейчас апрель 2025 → март 2025-03-01): # "2025-03-01"
        self.last_month_start = self.now_date_time_tz.subtract(months=1).start_of("month").to_date_string()

    @staticmethod
    def get_year_from_report_period(year_raw: str) -> int:
        """
            Обработка года из даты периода отчета
        """

        try:
            return int(year_raw.replace(" г.", "").replace(".0", "").strip())
        except Exception as error_pars:
            raise CustomCellHandlerError(
                f'\n'
                f'ошибка обработки графы "ПЕРИОД ОТЧЕТА", не удалось распознать год в дате отчета: [{year_raw}]. '
                f'Оригинальная ошибка: [{error_pars}]'
            )

    def get_logic_date(self, report_date: str) -> str:
        """
            Вычисление логической даты периода отчета.

            :param report_date: Дата периода отчета в формате 'YYYY-MM-DD'
        """

        # Если дата отчёта совпадает с текущим месяцем:
        if report_date == self.current_month_start:
            # Берём прошлый месяц
            report_date = self.last_month_start

        print(
            f'\n'
            f'Логическое значение "ПЕРИОДА ОТЧЕТА": [{report_date}]'
        )

        return report_date

    def set_process(self, cell_data) -> str:
        """
            Переопределение базового метода.
        """

        # Извлечение из результатов парсинга значения ячейки "месяц" графы "ПЕРИОД ОТЧЕТА":
        report_date_month = self.extract_parsed_cell_data(self.key_month)

        # Извлечение из документа значения ячейки "год" графы "ПЕРИОД ОТЧЕТА":
        year: int = self.get_year_from_report_period(year_raw=str(cell_data))

        # Собираем части даты в строку:
        report_date: str = f'{year}-{report_date_month}-01'

        # logic_report_date
        return self.get_logic_date(report_date=report_date)


class CompanyNameHandler(CellHandlerBase):
    """
        Обработчик для ячеек с текстовой информацией. Осуществляет проверку на пустоту с учетом пустых данных,
        включая мусорные символы вместо требуемых значений.
    """

    # todo переписать запрос талице нового отчета
    CHECK_REPORT_COMPANY_NAME = f"""
        SELECT
            dr.company_name
        FROM
            nnp.data_respondents as dr
        INNER JOIN
            (
                SELECT
                    rf.id as id_received,
                    rf.file_name
                FROM
                    planer.received_forms as rf
                WHERE
                    rf.file_name = :file_name_value
                AND
                    main_data_list_id = 5
            ) as rf_file_name
            --
        ON dr.received_forms_id = rf_file_name.id_received
        WHERE
            dr.report_date = :report_date_value
        AND
            dr.company_name = :company_name_value
    """

    def __init__(self):
        super().__init__()
        self.find_nan_text_handler = FindNanTextHandler()

    def set_process(self, cell_data):
        """
            Обработка содержимого ячейки.

            :param cell_data: Данные ячейки, подлежащие обработке.
            :return:
        """

        # Получаем инициализированный экземпляр класса для выполнения запросов к бд из класса верхнего уровня:
        db_service: ReceivedFormsTypicalQueries = self.kwargs_data.get('db_service')
        file_name_value = self.kwargs_data.get('file_name')

        # -------------------------------------------- Обработка:
        company_name_value: str = self.find_nan_text_handler.set_process(cell_data).strip()
        report_date_value = self.extract_parsed_cell_data(title_key='report_date')

        # Выполнение запроса к БД:
        result_query = db_service.sql_executer.reader(
            sql=self.CHECK_REPORT_COMPANY_NAME,
            mode='tuple_list',
            report_date_value=report_date_value,
            company_name_value=company_name_value,
            file_name_value=file_name_value
        )

        # Если в бд уже есть запись - значит:
        if result_query:
            raise CustomCellHandlerError(
                f'⛔️ Сработала защита от дублирования данных! В базе данных уже есть запись для данной компании '
                f'[{company_name_value}] о получении файла [{file_name_value}] на дату [{report_date_value}]'
            )

        return cell_data


class ReportPeriodHandlerByNNP(CellHandlerBase):
    """
        Обработчик для ячейки содержащей период отчета.
    """

    # Словарь для замены русских названий месяцев
    MONTHS = {
        'январь': '1',
        'февраль': '2',
        'март': '3',
        'апрель': '4',
        'май': '5',
        'июнь': '6',
        'июль': '7',
        'август': '8',
        'сентябрь': '9',
        'октябрь': '10',
        'ноябрь': '11',
        'декабрь': '12'
    }

    def __init__(self):
        super().__init__()

        # Возвращает текущую дату и время с учётом часового пояса Москвы.
        self.now_date_time_tz = pendulum.now(tz="Europe/Moscow")

        # Начало текущего месяца:
        self.current_month_start = self.now_date_time_tz.start_of('month').to_date_string()  # "2024-06-01"

        # Начало прошлого месяца (например, если сейчас апрель 2025 → март 2025-03-01): # "2025-03-01"
        self.last_month_start = self.now_date_time_tz.subtract(months=1).start_of("month").to_date_string()

    def convert_to_date(self, date_str: str) -> str:
        """
            Конвертирует строку с датой в формат 'YYYY-MM-DD'.
            Читает даже строку формата 03.2025
            Возвращает None при ошибке распознавания даты.
            :param date_str: Период отчета из документа эксель, например "апрель 2025"
            :return 'YYYY-MM-DD'
        """

        string = date_str.strip()

        for month in self.MONTHS.keys():

            if month in string.lower():
                string = string.lower().replace(month, self.MONTHS[month])
                break
        try:
            string = string.replace(",", ', ').replace('г.', '')
            result = datetime.strptime(
                # parser.parse(string) вернет дату c типом данных даты:
                str(parser.parse(string, dayfirst=True)), '%Y-%m-%d %H:%M:%S'
            ).strftime('%Y-%m-%d')

            return result

        except Exception as error_pars:
            raise CustomCellHandlerError(
                f'\n'
                f'❌ Ошибка обработки даты, не удалось распознать "ПЕРИОД ОТЧЕТА": [{error_pars}]'
            )

    # todo  Добавить логику, валидности даты (не пропускает с предыдущего месяца)

    def set_process(self, cell_data) -> str | None:
        """
            Обработка содержимого ячейки.

            :param cell_data: Данные ячейки, подлежащие обработке: report_period = "ИЮНЬ 2024".
            :return: Преобразованная дата готовая к сохранению или None
        """

        print(
            f'\n'
            f'Старт конвертации "ПЕРИОДА ОТЧЕТА", входное значение: [{cell_data}]'
        )

        # todo  Тонкое место: либо добавить валидацию на пустоту, либо try добавить и логировать с raise.
        report_period = str(cell_data)[3][:-2] + "01"  # -> 01

        report_date = self.convert_to_date(report_period)  # -> 2025-06-01

        print(
            f'\n'
            f'Преобразованное значение "ПЕРИОДА ОТЧЕТА": [{report_date}]'
        )

        # Если дата отчёта совпадает с текущим месяцем:
        if report_date == self.current_month_start:
            # Берём прошлый месяц
            report_date = self.last_month_start

        print(
            f'\n'
            f'Логическое значение "ПЕРИОДА ОТЧЕТА": [{report_date}]'
        )

        return report_date


class OkpoHandler(CellHandlerBase):
    """
         Обработчик для ячейки содержащей ОКПО ['C18'].
    """

    SQL_CHECK_OKPO_FROM_COMPANIES = """
        SELECT
            id
        FROM
            public.companies
        WHERE
            okpo=:okpo_value
            and use is not False
    """

    def __init__(self):
        super().__init__()
        self.find_nan_text_handler = FindNanTextHandler()

    def set_process(self, cell_data):
        """
            Переопределяем метод.
            Обработка содержимого ячейки.

            :param cell_data: Данные ячейки, подлежащие обработке.
            :return:
        """

        # Получаем инициализированный экземпляр класса для выполнения запросов к бд из класса верхнего уровня:
        db_service: ReceivedFormsTypicalQueries = self.kwargs_data.get('db_service')
        # engine = db_service.engine
        file_name_value = self.kwargs_data.get('file_name')

        # -------------------------------------------- Обработка:
        okpo_value = self.find_nan_text_handler.set_process(cell_data)

        # Выполнение запроса get_id_company(okpo_value):
        id_company_value: list = db_service.sql_executer.reader(
            sql=self.SQL_CHECK_OKPO_FROM_COMPANIES,
            mode='list_str',
            okpo_value=str(okpo_value) if okpo_value else None,
        )

        if not id_company_value:
            raise CustomCellHandlerError(
                f'⛔️ Сработала защита для ОКПО [{okpo_value}], файл: [{file_name_value}]! '
                f'В базе данных отсутствуют данные для данной компании.'
            )

        else:
            # Если запись есть → возвращаем ID по значению ОКПО:
            # Возвращаю None для id_company_value, что бы в бд был не "None", а NaN!
            return str(okpo_value), str(id_company_value[0]) if id_company_value[0] else None


class IdHeadDivisionHandler(CellHandlerBase):
    """
         Обработчик для ячейки содержащей 1.5 Идентификатор головного/обособленного подразделения.
    """

    def __init__(self):
        super().__init__()
        self.find_nan_text_handler = FindNanTextHandler()

    # Переопределяем метод:
    def set_process(self, cell_data):
        """
            Обработка содержимого ячейки.

            :param cell_data: Данные ячейки, подлежащие обработке.
            :return:
        """

        if cell_data:
            return self.find_nan_text_handler.set_process(cell_data)

        return None


class FindNanTextToIntHandler(CellHandlerBase):
    """
         Обработчик для ячейки содержащей ОКПО.
    """

    def __init__(self):
        super().__init__()
        self.find_nan_text_handler = FindNanTextHandler()
        self.to_int_handler = IntConvertor()

    # Переопределяем метод:
    def set_process(self, cell_data):
        """
            Обработка содержимого ячейки.

            :param cell_data: Данные ячейки, подлежащие обработке.
            :return:
        """

        cell_data_str = self.find_nan_text_handler.set_process(cell_data)
        # Todo оменялась немного логика. проверить использование
        cell_value_int = self.to_int_handler.convert(cell_data_str)

        return cell_value_int


class BoolHandler(CellHandlerBase):
    """
        Обработчик значений в bool.
    """

    def set_process(self, cell_data):
        """
            Обработка содержимого ячейки.
            :param cell_data: Данные ячейки, подлежащие обработке.
            :return:
        """

        return BoolConvertor(cell_data).convert()


class SimpleCellHandler(CellHandlerBase):
    """
        Простой обработчик для любой ячейки (ничего не делает просто сохраняет исходные данные).
    """

    # Переопределяем метод:
    def set_process(self, cell_data):
        """
            Обработка содержимого ячейки.

            :param cell_data: Данные ячейки, подлежащие обработке.
            :return: Исходные данные.
        """

        print(f'🟢 Сработал тестовый SimpleCellHandler.')
        # Полученное значение в контекст [{input_context}]')

        return cell_data
