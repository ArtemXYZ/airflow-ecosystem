"""
    Модуль рассылки электронных писем.

    Использует email и smtplib (+ другие протоколы передачи при расширении модуля).
    Модуль email не умеет отправлять письма — он только формирует их структуру. smtplib - является основным
    отправителем в текущей реализации.
"""

# ---------------------------------- Airflow
# -------------------------------- Для отключения, если работаем локально:
from airflow.models.connection import Connection  # Тип данных конфигурации
from airflow.models import DagBag
from airflow.exceptions import AirflowFailException

import json

# Main
import smtplib

# Контейнер для составных сообщений (текст + файлы):
from email.mime.multipart import MIMEMultipart

# Типы вложений:
from email.mime.text import MIMEText
# from email.mime.image import MIMEImage

# Оформление атрибутов письма:
from email.header import Header
from email.mime.base import MIMEBase
from email import encoders

# -------------------------------- Сторонние библиотеки
# -------------------------------- Локальные модули
# -------------------------------- Для отключения, если работаем в Airflow:
from src.postman.mocks import ConfigMock    #, Connection, DagBag
from tools.validator import Validator

# ======================================================================================================================
# class Validator:
#     """
#         Класс содержит данные по книгам в виде списка.
#     """

#     def __init__(self):
#         pass

#     @staticmethod
#     def validator(value: any, *check_type: type[any]) -> None:
#         """
#             *** Функция валидации аргументов. ***
#         """

#         if not isinstance(value, check_type):
#             raise TypeError(f'Недопустимый тип данных: "{type(value).__name__}", для аргумента: "{value}".')


class SMTPManager:
    """
        Инструмент рассылки электронных писем через SMTP.
        Для работы с SMTP используется библиотека smtplib.

        * "SMTPLIB" выбран вместо SmtpHook исходя из:
            - Нужен полный контроль над SMTP (например, OAuth2);
            - Код должен работать вне Airflow;
            - SmtpHook - всего лишь обертка над smtplib.

        * Что такое SMTP?
            SMTP (Simple Mail Transfer Protocol) — это протокол для отправки электронной почты через интернет.
            SMTP управляет процессом доставки письма от отправителя к получателю, передавая сообщения от почтового
            клиента к серверу, а затем от сервера к серверу, пока письмо не достигнет получателя.

        * Особенности:
            Инструмент имеет "переключатель" (in_airflow_mod) для работы как и в среде Airflow, так и локально.
            В режиме "in_airflow_mode=True" принудительно выполняется проверка инициализации DAG + параметр "dag_id"
            ожидает обязательной передачи значения, тогда как при "in_airflow_mode=False" проверка не выполняется и
            не требуется обязательный аргумент "dag_id".
            Это защита от явления бесконтрольной рассылки в Airflow, которая происходит, если вдруг после тестов
            на локальной машине при переносе кода не были объявлены декораторы @task или @dag (Человеческий фактор).
            Если такой сценарий наступает, то происходит стихийная рассылка похожая на DDoS-атаку. Это происходит,
            потому что Airflow сканирует все имеющиеся DAGs с периодичностью в 2 минуты и если нет декораторов,
            то код выполняется "на месте" без учета интервалов.
            По этому, для ограничения таких сценариев создан данный механизм.

        * Логика верхне-уровневая:
            Инструмент принимает конфиг, как от Airflow, так и мок-конфиг (образец представлен в модуле) +
            другие аргументы. Логика встроена так, что базово подготавливается контейнер с сообщением со всеми
            атрибутами, а вложения уже добавляются к промежуточному контейнеру сообщения по требования пользователя
            в основном методе для отправки "push". Данный метод осуществляет сначала проверку на инициализацию DAG,
            далее следует стандартная инициализация клиента и других низкоуровневых настроек. Опционально добавляются
            зависимости и на конечном этапе происходит отправка.
            Метод "push" принимает различного типа вложения: через список кортежей, где в кортеже содержится байтовое
            представление файла и его атрибуты - имя файла и mime_type (list[tuple[bytes, str, str]] | None).
    """

    def __init__(
            self,

            # Конфиг подключения к SMTP + данные отправителя:
            smtp_config: ConfigMock | Connection,  # Обычный словарь | специализированный тип данных Airflow
            send_list: list,  # Список для рассылки

            # Необязательные:
            msg_text: str | None = None,  # Текст сообщения
            sender: str | None = None,  # Отправитель (по умолчанию берет из конфига).
            theme: str | None = None,
            in_copy: list = None,  # Список в поле "Копия"
            in_hidden_copy: list = None,  # Список в скрытую копию (не видна другим адресатам).

            # Служебные:
            dag_id: str | None = None,
            in_airflow_mode=True,
            # Флаг для работы, в том числе и за пределами Airflow.
    ):
        # Вспомогательные:
        self._dag_bag = DagBag()
        self._valid = Validator()
        # Инициализация пустого контейнера для составных сообщений (текст + файлы):
        self._msg_blank = MIMEMultipart('mixed')  # 'mixed' для поддержки файлов и HTML

        self._valid.validator(smtp_config, Connection | ConfigMock)
        self._valid.validator(sender, str | None)
        self._valid.validator(send_list, list)
        self._valid.validator(msg_text, str | None)
        self._valid.validator(theme, str | None)
        self._valid.validator(in_copy, list | None)
        self._valid.validator(in_hidden_copy, list | None)

        # Через интерфейс: Admin → Connections
        self.smtp_config = smtp_config  # <- BaseHook.get_connection("POSTMAN_CONFIG") передача аргумента
        # Email отправителя (From) — берётся из extra, если не указан иначе
        self.sender = self.sender = self._get_sender_from_connection_or_mock(sender)
        self.send_list = send_list
        self.msg_text = msg_text
        self.theme = theme
        self.in_copy = in_copy
        self.in_hidden_copy = in_hidden_copy
        self.dag_id = dag_id
        self.in_airflow_mode = in_airflow_mode

    def _check_init_task(self) -> None:
        """
            Проверяет, существует ли DAG с заданным dag_id в системе Airflow.
            Если DAG не найден, выбрасывает исключение AirflowFailException.

            Метод позволяет избежать стихийной рассылки сообщений, если вдруг будет осуществлен вызов функции
            с логикой рассылки без оборачивания ее в task (не объявлен декоратор task над исполняемой функцией).
            Такие прецеденты возникают из-за внутренней особенности Airflow:

                * если не будет таски - сработает немедленное срабатывание функции, а Airflow сканирует раз в 2 минуты
                существующие даги (авто обновление). Это вызовет бесконтрольную рассылку сообщений, что в результате
                переполнит почтовые ящики адресатов.


            :args
                dag_bag: Идентификатор DAG для проверки
                DagBag(): загружает все даги зарегистрированные в Airflow Scheduler.
                Его свойство dags содержит словарь всех DAG'ов в системе, где ключи — это dag_id.

            Функция проверяет, есть ли указанный dag_id в этом словаре.
            Если DAG с таким идентификатором отсутствует, выбрасывается исключение AirflowFailException.
        """

        # Обработка сценариев взаимодействия пользователя под разные режимы использования
        # (если используем в Airflow, то передача dag_id обязательна, если стационарно - нет).
        if self.dag_id is None and self.in_airflow_mode:
            raise TypeError(
                f'В режиме "in_airflow_mode=True", передача аргумента "dag_id" обязательна! '
                f'Получены значения: "dag_id" - {self.dag_id}; "in_airflow_mode" - {self.in_airflow_mode}.'
            )

        # Если включен режим "В Airflow":
        if self.in_airflow_mode:

            if self.dag_id not in self._dag_bag.dags:
                raise AirflowFailException(
                    f"Ошибка: DAG с идентификатором '{self.dag_id}' не зарегистрирован в очереди выполнения."
                )
            else:
                print(f"Проверка регистрации DAG в очереди [dag_id: '{self.dag_id}'] пройдена!")

    def _get_sender_from_connection_or_mock(self, sender: str | None) -> str:
        """
            Возвращает email отправителя, учитывая:
            - Если передан явный `sender` → используем его.
            - Иначе берёт `from_email` из `smtp_config.extra` (поддерживает и строку JSON, и словарь).
            
            Метод правильно обращается к свойству в зависимости от принадлежности конфига
            (либо это МОК, либо это конфиг Airflow, они отличаются по структуре данных).
            В Мок конфиге extra - это обычный словарь, а в Connection Airflow - это str:
            строка JSON! -> '{"from_email": "noreply@mycompany.com", "timeout": 60}'.
            
            Args:
                sender: Явно указанный email отправителя (может быть None).

            Returns:
                Email отправителя.

            Raises:
                ValueError: Если `sender` не указан и `from_email` не найден в конфиге.
        """
        
        if sender is not None:
            return sender

        extra = self.smtp_config.extra

        # Обрабатываем случай, когда extra — строка (Airflow Connection)
        if isinstance(extra, str):
            try:
                extra = json.loads(extra)
            except json.JSONDecodeError:
                extra = {}

        # Теперь extra точно dict-like (или пустой)
        from_email = extra.get("from_email")

        if not from_email:
            raise ValueError(
                "Не найден email отправителя! "
                "Укажите `sender` явно или добавьте `from_email` в конфиг."
            )

        return from_email

    @property
    def _get_final_send_list(self) -> list:
        """
             Формирование общего списка на рассылку с учетом копий и скрытых копий (в зависимости от их наличия).

            :return: Конечный список на рассылку с учетом копий и скрытых копий.
        """

        if self.in_copy:
            if self.in_hidden_copy:
                return self.send_list + (self.in_copy or []) + (self.in_hidden_copy or [])
            else:
                return self.send_list + (self.in_copy or [])
        else:
            return self.send_list

    def _create_base_message_container(self):
        """
            Подготовка основы контейнера с содержанием письма без вложений, только текст сообщения и др атрибуты.
        """

        # Добавляем отправителя:
        self._msg_blank['From'] = self.sender

        # Добавляем адресата:
        self._msg_blank['To'] = ', '.join(self.send_list)

        # Добавляем тему:
        if self.theme:
            self._msg_blank['Subject'] = Header(self.theme, 'utf-8')
        else:
            print(f'Не был добавлен заголовок "Тема письма"')

        # Заголовок "Cc" (Cc — Carbon Copy)  указывает, кому отправляются копии письма:
        if self.in_copy:
            # list = ['a', 'b', 'c'] -> 'a, b, c':
            self._msg_blank['Cc'] = ', '.join(self.in_copy)  # to_copy_mail_list
        else:
            print(f'Не был добавлен заголовок "Копии" (кому отправляются копии письма)')

        # Заголовок "Bcc" (Blind Carbon Copy).
        if self.in_hidden_copy:
            # Отправляет скрытую копию письма нескольким получателям (Получатели не видят друг друга).
            self._msg_blank['Bcc'] = ', '.join(self.in_hidden_copy)
        else:
            print(f'Не был добавлен заголовок "Скрытая копия письма"')

        # if self.msg_text:
        # todo выделить отдельно?
        text_part = MIMEText(self.msg_text, 'plain', 'utf-8')
        self._msg_blank.attach(text_part)

    def add_file(self, byte_file: bytes, filename: str, mime_type: str = 'application/octet-stream') -> None:
        """
            Добавление вложения (файла) в контейнер (макет) письма.
            :param byte_file: Файл в байтах
            :param filename: Имя файла, которое будет отображаться у получателя
            :param mime_type: MIME-тип файла (по умолчанию 'application/octet-stream') — тип по умолчанию \
                для бинарных файлов, когда точный тип неизвестен.

                ФАЙЛ:	MIME-ТИП:
                PDF	    application/pdf
                JPEG	image/jpeg
                TXT	    text/plain
                ZIP	    application/zip
                Excel	application/vnd.ms-excel

            :return: None
        """

        # Создаёт MIME-объект для вложения:
        # mime_type = "application/pdf" -> MIMEBase("application", "pdf")
        attachment = MIMEBase(*mime_type.split('/'))

        attachment.set_payload(byte_file)

        # Кодируем в base64:
        encoders.encode_base64(attachment)

        attachment.add_header(
            # Заголовок Content-Disposition говорит почтовому клиенту, как обрабатывать вложение:
            'Content-Disposition',
            # attachment — файл нужно скачать (а не показывать в теле письма).
            f'attachment; filename="{filename}"'
        )

        # Добавляем вложение в заготовленный базовый контейнер:
        self._msg_blank.attach(attachment)

    def push(self, attached_files: list[tuple[bytes, str, str]] | None = None) -> None:
        """
            Единый метод отправки сообщений любого типа (фото, файлы, текст и др.)
            Принимает готовый контейнер сообщения. Отвечает только за его отправку.

            Коды ошибок:
                421 - Service not available     - Сервер перегружен
                450 - Mailbox unavailable       - Ящик временно недоступен
                535 - Authentication failed     - Неверный логин/пароль
                550 - Permission denied         - Нет прав на отправку
                553 - Sender address rejected   - Неправильный email отправителя

        :return: None
        """

        # Защита от бесконтрольной рассылки (* см в описании класса):
        self._check_init_task()

        # Валидация типа данных прикрепленных файлов:
        self._valid.validator(attached_files, list | None)

        try:

            # Создаем базовый контейнер письма (с темой, текстом и заголовками)
            self._create_base_message_container()  # 

            # ------------------------------------- Инициализация клиента:
            # Подключение к серверу с таймаутом
            server = smtplib.SMTP(
                host=self.smtp_config.host,
                port=self.smtp_config.port,
                timeout=10  # Таймаут подключения 10 секунд
            )

            # Включаем подробное логирование
            # server.set_debuglevel(1)

            # ------------------------------------- Обработка вложений:
            # Добавляем вложения если они есть
            if attached_files:
                for file_bytes, filename, mime_type in attached_files:
                    self.add_file(file_bytes, filename, mime_type)

            # ------------------------------------- Отправка сообщения:
            server.sendmail(
                from_addr=self.sender,
                to_addrs=self._get_final_send_list,  # self.send_list
                msg=self._msg_blank.as_string()
            )
            print(f"✅ ПИСЬМО УСПЕШНО ОТПРАВЛЕНО НА {self.send_list}")

            server.quit()
            # print("🔌 Соединение с сервером закрыто")

        except smtplib.SMTPNotSupportedError as error:
            print(f"❌ Сервер не поддерживает требуемую функцию: {error}")
            raise
        except smtplib.SMTPAuthenticationError as error:
            print(f"❌ Ошибка аутентификации (код {error.smtp_code}): {error.smtp_error.decode('utf-8')}")
            raise
        except smtplib.SMTPResponseException as error:
            print(f"❌ Ошибка сервера (код {error.smtp_code}): {error.smtp_error.decode('utf-8')}")
            raise
        except smtplib.SMTPServerDisconnected as error:
            print(f"❌ Сервер неожиданно разорвал соединение: {error}")
            raise
        except Exception as error:
            print(f"❌ Ошибка: {error}")
            raise
