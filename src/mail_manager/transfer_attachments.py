"""
    Хендлер для работы со входящими на почту на базе протокола POP3.
    Работает совместно с МИНИО, выполняя логику миграций.

    todo: разделить логику в последующих версиях. Сделать чистую архитектуру без зависимостей \
    (разделить логику клиента от логики взаимодействия с МИНИО).
"""

# ---------------------------- Базовые:
import poplib
import email
from email.message import Message
from typing import Generator
from email.utils import parseaddr
from email.header import decode_header
import datetime
from datetime import date
from email.utils import parsedate_to_datetime

# ---------------------------- Сторонние:
from sqlalchemy.engine import Engine

# ---------------------------- Локальные:
from src.sql_alchemy_tools.engine_maker import EngineDBMaker
from src.config_interface.config_base import ConfigBase
from src.minio_manager.minio_engine import MinioConnection
from src.minio_manager.minio_manager import MinIOManager
from src.xl_converter.converter import XlConverterCore
from src.mail_manager.custom_errors import ExtractDateMessageError, ExtractAttachmentMessageError
from src.mail_manager.mail_connection import MailPOP3Connection


# ======================================================================================================================
class TransferEmailAttachmentsToMinio:  # HandlerPOP3
    """
        Обработчик данных (файлов \ отчетов) о топливообеспечении ТЭЦ.
        Обеспечивает укладку файлов в МИНО, забирая их из почтового ящика "eo_daly_report@cdu.ru"
    """

    def __init__(
            self,
            minio_config,  #: OutsideConfigMinIO | AirflowConfigMinIO,
            config_mail: ConfigBase,
            # Опционально фильтр по списку дат (заберет все сообщения с датами указанными в списке):
            date_filter: list[date] = None,  # datetime.date todo преобразование в строку? на вход строка?
            excluded_senders: list[str] = None,
    ):

        # ---------------------------- Подключение к mail:
        self.config_mail = config_mail
        self.pop_conn = MailPOP3Connection(config=self.config_mail).get_connect()

        # ---------------------------- Объект подключения к MinIO:
        self.minio_config = minio_config
        self.bucket_name = self.minio_config.bucket_name
        self.minio_connection = MinioConnection(config=self.minio_config).get_connect()
        self.minio_manager = MinIOManager(minio_connection=self.minio_connection)

        # ----------------------------
        self.date_filter = date_filter
        # Фильтр по списку отправителей (исключаем указанных):
        self.excluded_senders = excluded_senders

    @staticmethod
    def _determine_xl_format(filename: str) -> bool:
        """
            Определитель старого формата Excel.

            Основная библиотека openpyxl читает все эксель расширения кроме .xls.

            * Для обработки .xls (старый формат Excel) нужно использовать движок pyxlsb
              (или xlrd (версию < 2.0 для поддержки .xls,в новых версиях xlrd удалил поддержку .xls)

            :return True, если определил, что файл старого формата.
        """

        # 1. Определяем расширение файла:
        return filename.lower().endswith('.xls')

    def get_xl_or_convert_xls_to_xlsx(self, xl_bytes: bytes, filename) -> bytes:
        """
            Получает лист из BytesIO Excel-файла, возвращает объект листа openpyxl.
        """

        if len(xl_bytes) == 0:
            raise ValueError(
                f"🆘 Ошибка, байтовый файл пуст: [{filename}]"
            )

        if not self._determine_xl_format(filename):
            return xl_bytes

        print(
            f'\n'
            f'    ➕ Фйл в старом формате (xls). Выполняется конвертирование в xlsx:'
        )

        # Форматирование: # Конвертор старого формата ".xls" в ".xlsx".
        xl_bytes = XlConverterCore(byte_file_xl=xl_bytes).convert_xls_to_xlsx(rtype_mode='bytes')

        print(
            f'\n'
            f'    ➕ Конвертирование в xlsx завершено!'
        )

        return xl_bytes

    def get_new_message_numbers(self, exclude_numbers: list[int] = None) -> list[int]:
        """
            Возвращает номера новых сообщений.
            Опционально позволяет исключить из выборки по last_known_num необходимые номера,
            например для получения разницы уже обработанных ранее.

                Этот метод list из класса POP3 библиотеки poplib в Python возвращает информацию о сообщениях
                на POP3-сервере.

                В случае ошибки (например, разрыв соединения или некорректный ответ сервера)
                выбрасывает исключение с описанием проблемы.

                В зависимости от аргумента which он может возвращать разные данные:
                Если which не указан (равен None):

                Метод выполняет команду LIST без параметров и возвращает список всех сообщений на сервере.
                Формат возвращаемых данных:

                python
                ['response', ['mesg_num octets', ...], octets]
                response — строка ответа от сервера (например, '+OK').
                ['mesg_num octets', ...] — список строк, где каждая строка содержит номер сообщения (mesg_num)
                и его размер в байтах (octets).

                    octets — общий размер всех сообщений (опционально, зависит от сервера).

                Пример вывода:

                python
                ['+OK', ['1 1024', '2 2048', '3 512'], 3584]
                Если указан аргумент which (номер сообщения):

                Метод выполняет команду LIST <номер_сообщения> и возвращает информацию только об этом сообщении.

                Формат возвращаемых данных — строка ответа от сервера (scan listing), например:

                python
                '+OK 1 1024'  # где 1 — номер сообщения, 1024 — его размер в байтах
                Если сообщение не существует, сервер может вернуть ошибку (например, -ERR).

            :return: Количество сообщений на почтовом ящике.
            :raises: RuntimeError, poplib.error_proto, poplib.error_net
        """

        try:

            _, messages, _ = self.pop_conn.list()
            current_numbers = [int(line.decode('utf-8').split()[0]) for line in messages]

            # Сортировка номеров:
            current_numbers.sort()

            return [num for num in current_numbers if num not in exclude_numbers] \
                if exclude_numbers else current_numbers

        except (IndexError, ValueError) as e:
            raise RuntimeError("Некорректный формат ответа от сервера") from e
        except poplib.error_proto as e:
            raise RuntimeError(f"Ошибка протокола POP3: {e}") from e
        except Exception as e:
            raise RuntimeError(f"Неизвестная ошибка: {e}") from e

    @staticmethod
    def get_message_date(message) -> tuple[date, datetime]:
        """
            Метод извлечения даты из сообщения.

            :param message:  Тело сообщения.
            :return: (date) Объект даты в локальном времени (без временной зоны).

            Справочно:
                str(msg_date)  # "2023-12-05"
                msg_date.isoformat()  # "2023-12-05"
                msg_date.strftime("%d.%m.%Y")  # "05.12.2023"
        """

        try:
            if "Date" not in message:
                raise ExtractDateMessageError("🆘 В письме отсутствует заголовок Date")

            datetime_value: datetime = parsedate_to_datetime(message["Date"])
            date_value: date = datetime_value.date()

            return date_value, datetime_value

        except (TypeError, ValueError) as e:
            raise ExtractDateMessageError(f"❌ Ошибка извлечения даты из сообщения: {e}") from e

    def get_next_attachment(self, message: email.message.Message) -> Generator:
        """
            Генератор для извлечения вложений из email-сообщения.

            :param message:  Объект email.message.Message
            :return yields:
                Словарь с информацией о вложении:
                    {
                        'filename': str,      # Декодированное имя файла
                        'size': int,         # Размер в байтах
                        'content_type': str,  # MIME-тип содержимого
                        'date': Optional[datetime]  # Дата из заголовка
                    }
        """

        try:
            # Перебор вложений в письме:
            for part in message.walk():

                if not (filename := part.get_filename()):
                    continue

                decoded, charset = decode_header(filename)[0]
                filename = decoded.decode(charset) if charset else str(decoded)
                content: bytes = part.get_payload(decode=True)  # Получение содержимого
                size = len(content)
                content_type = part.get_content_type()

                # Загружаем байтовое представление файла в инструмент форматирования, содержит кеш bytes_io:
                excel_file: bytes = self.get_xl_or_convert_xls_to_xlsx(
                    xl_bytes=content,
                    filename=filename,
                )

                yield filename, excel_file, size, content_type

        except Exception as e:
            raise ExtractAttachmentMessageError(f"❌ Ошибка извлечения вложения: [{e}] [{e.args}]")

    # @staticmethod
    # def get_message_text(message: Message) -> str | None:
    #     """
    #     Извлекает читаемый текст из email-сообщения. Извлекает со всеми тегами ненужными.
    #     Сырой метод. Необходим парсинг тегов все равно для очистки текста.
    #
    #     Args:
    #         message: Объект письма (email.message.Message)
    #
    #     Returns:
    #         str: Чистый текст письма или None, если текст не найден
    #     """
    #     # Пытаемся найти текстовую часть
    #     if message.is_multipart():
    #         for part in message.walk():
    #             content_type = part.get_content_type()
    #             content_disposition = str(part.get("Content-Disposition"))
    #
    #             # Пропускаем вложения
    #             if "attachment" in content_disposition:
    #                 continue
    #
    #             if content_type == "text/plain":
    #                 payload = part.get_payload(decode=True)
    #                 return payload.decode(part.get_content_charset() or 'utf-8', errors='replace')
    #
    #     # Для простых сообщений
    #     payload = message.get_payload(decode=True)
    #     if payload:
    #         return payload.decode(message.get_content_charset() or 'utf-8', errors='replace')
    #
    #     return None

    def get_next_msg(self) -> Generator:
        """
            Генератор для извлечения данных из письма.

            (b'\n'.join(lines).decode('utf-8')) - выполняет:

                1. b'\n'.join(lines) - Соединение бинарных строк
                lines - это список байтовых строк (list[bytes]), полученный из retr(),
                где каждая строка представляет часть письма (заголовки или тело).
                b'\n' - байтовая строка, содержащая символ переноса строки
                .join() объединяет все элементы lines, вставляя b'\n' между ними

            Пример:
                lines = [b'From: test@example.com', b'Subject: Hello', b'', b'Message text']
                joined = b'\n'.join(lines)
                # Результат: b'From: test@example.com\nSubject: Hello\n\nMessage text'
            Почему это важно для email:
                Сообщения в POP3 передаются построчно в байтовом формате
                Переносы строк (\n) разделяют заголовки и тело письма
                Декодирование необходимо для корректной работы с текстом (поиск, парсинг и т.д.)

            Альтернативный вариант (с обработкой ошибок):
                b'\n'.join(lines).decode('utf-8', errors='replace')
                Где errors='replace' подставит символ замены (�) при некорректных utf-8 символах.

            :return:
        """

        for msg_num in self.get_new_message_numbers():

            _, lines, _ = self.pop_conn.retr(msg_num)

            # Тело сообщения:
            message: Message = email.message_from_bytes(b"\n".join(lines))

            # Извлекаем чистый текст
            # text_content = self.get_message_text(message)

            # Дата из сообщения:
            date_msg, datetime_msg = self.get_message_date(message=message)

            _, sender = parseaddr(message["From"])

            # Фильтр по списку дат (забираем только по указанным датам):
            if self.date_filter is not None and date_msg not in self.date_filter:
                print(
                    f'\n'
                    f'      ⏭️ 📧 Пропуск сообщения номер [{msg_num}], дата [{date_msg}] '
                    f'по фильтру даты: [{date_msg}].\n'
                )

                continue

            # Пропускаем письмо, если отправитель указан в исключениях:
            if self.excluded_senders is not None and sender in self.excluded_senders:
                print(
                    f'\n'
                    f'      ⏭️ 📧 Пропуск сообщения номер [{msg_num}], дата [{date_msg}] '
                    f'по фильтру адресата: [{sender}].\n'
                )
                continue

            attachments_gen = self.get_next_attachment(message=message)

            # Получение содержимого письма:
            # message_texts = (b'\n'.join(lines).decode('utf-8', errors='replace'))

            yield msg_num, date_msg, datetime_msg, attachments_gen, sender  # , , message, sender text_content

    def reading_and_save_msg(self):
        """
            Обработка всех новых сообщений на почте
            :return:
        """

        print(
            f'\n'
            f'🔰 Старт обработки email сообщений...'
        )

        for next_msg in self.get_next_msg():
            msg_num, date_msg, datetime_msg, attachments_gen, sender = next_msg  # message,

            print(
                f'\n'
                f'  📧 Параметры сообщения: номер [{msg_num}], дата [{date_msg}].\n'
                # f'  ✉️ Текст:\n'
                # f'  [{message_texts}]'
            )

            print(
                f'\n'
                f'  📂 Старт обработки вложений...'
            )

            for numb, attachment in enumerate(attachments_gen):
                file_name, excel_file, size, content_type = attachment

                print(
                    f'\n'
                    f'      ➕ Вложение номер [{numb}] извлечено, размер [{size}], наименование файла [{file_name}].'
                    # f' content_type [{content_type}]'
                )

                # Загрузка в МИНИО
                self.minio_manager.upload_file(
                    bucket_name=self.bucket_name,
                    file_name=file_name,
                    byte_file=excel_file,
                    metadata={"email": sender, "datetime": datetime_msg.isoformat()},  # Преобразуем datetime в строк
                    # tag=str(pass)  # Нельзя Кириллицу и int!
                )

                # ------------------------------------------------------------

                print(
                    f'\n'
                    f'      ✔️ Файл сохранен в МИНИО'
                )

            print(
                f'\n'
                f'  📂 Все вложения успешно сохранены!'
            )

            # Удаление:
            self.pop_conn.dele(msg_num)  # Помечаем на удаление

            print(
                f'\n'
                f'  🗑 Сообщения: номер [{msg_num}] - удалено.'
            )

        # Важно: завершаем сессию с подтверждением удаления
        self.pop_conn.quit()

        print(
            f'\n'
            f'✅ Обработка сообщений завершена!'
        )
