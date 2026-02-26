"""
    Бизнес логика обработки файлов, приходящих на WebDAV хранилище.
"""

import json
import os

# from src.beauty_printer.structure_printer import PPrintInit
from src.minio_manager.minio_manager import MinIOManager
from src.webdav.custom_client import WebDAVCustomClient
from src.xl_converter.converter import XlConverterCore
from src.minio_manager.minio_engine import MinioConnection


# ======================================================================================================================
class WebDAVFileHandler:
    """
        Обработчик поступивших файлов от организаций в корпоративное локальное облако
        основанному на работе протокола WebDAV.

        Позволяет определять новые файлы, скачивать и загружать в хранилище МИНИО.
    """

    def __init__(
            self,
            minio_config,  # : ConfigBase
            webdav_config,  # : ConfigBase
            path_folder_for_scan: str = None,  # 'ПАО_НК_РОСНЕФТЬ/ЦЕНЫ НПЗ'
            allowed_extensions: list | None = None,
            display: bool = False,
    ):
        self.display = display
        self.minio_config = minio_config
        self.webdav_config = webdav_config.get_config()

        # Целевой бакет для сохранения:
        self.bucket_name = self.minio_config.bucket_name
        self.path_folder_for_scan = path_folder_for_scan

        # По умолчанию разрешенные расширения файлов (остальные будут пропущены):
        self.allowed_extensions = allowed_extensions if allowed_extensions else ['xlsx', 'xls']

        # --------------------------------------------------------- 'XlConverter'
        # self.xl_converter = XlConverterCore()

        # --------------------------------------------------------- 'MINIO'
        # # Получает конфиг подключения к 'MINIO':
        # self._minio_conf = BaseHook.get_connection('MINIO_CONFIG')
        # self._minio_engine = self.get_minio_engine
        # # Инструмент для работы в МИНИО:
        # self.minio_manager = MinIOManager(minio_connection=self._minio_engine)

        self.minio_connection = MinioConnection(config=self.minio_config).get_connect()

        # Инициализация менеджера MinIO хранилища:
        self.minio_manager = MinIOManager(minio_connection=self.minio_connection)
        # ---------------------------------------------------------

        # --------------------------------------------------------- 'WEBDAV'
        # Получает конфиг подключения к 'WEBDAV':
        # self._webdav_conf = BaseHook.get_connection('WEBDAV_CONFIG')

        # Извлечение параметров конфига:
        self._webdav_host = self.webdav_config['HOST']
        self._username = self.webdav_config['LOGIN']
        self._password = self.webdav_config['PASSWORD']
        self._base_path = self.webdav_config['SCHEMA']
        #
        self.webdav_manager = WebDAVCustomClient(
            username=self._username,
            password=self._password,
            #
            webdav_hostname=self._webdav_host,
            base_path=self._base_path,  # '/remote.php/dav/files/obrabotka/'
            base_folder=self.path_folder_for_scan,  # 'ПАО_НК_РОСНЕФТЬ/ЦЕНЫ НПЗ'
        )
        # ---------------------------------------------------------

    # @property
    # def get_minio_engine(self):
    #
    #     # Автоматически преобразует JSON в dict (получаем доп параметры из экстра):
    #     extra_params = self._minio_conf.extra_dejson
    #
    #     # Для кастомных S3-совместимых хранилищ (MinIO и др.)
    #     host = extra_params.get('host')
    #     resource_name = extra_params.get('resource_name')  # не используется.
    #
    #     # Инициализируем подключения:
    #     return EngineMinIO(
    #         access_id=self._minio_conf.login,
    #         access_key=self._minio_conf.password,
    #         host_minio=host,
    #         resource_name=resource_name,
    #     ).get_engine

    @staticmethod
    def split_extension_file(file_name: str) -> tuple[str, str]:
        """
            Метод разделения из строки имени файла и его расширения.
            :param file_name: Имя файла с расширением.
            :return: Кортеж с именем файла и расширением.
        """

        # Разделяем путь и имя файла
        base_name = os.path.basename(file_name)

        # Разделяем имя файла и расширение
        name_part, ext = os.path.splitext(base_name)

        if not ext:
            raise ValueError(
                f'❌ Ошибка, имя файла [{file_name}] не содержит расширения [{ext}].'
            )

        return name_part, ext

    def check_extensions_by_file(self, file_name: str, extensions: list) -> bool:
        """
            Проверка разрешенных расширений файлов.

            :param extensions: Список расширений для проверки:
            :param file_name: Имя файла с расширением
            :return:
        """

        # Разделяем имя файла и расширение
        _, ext = self.split_extension_file(file_name)
        ext_final = ext.split('.')[1]

        return ext_final in extensions if extensions else False

    def add_payload_in_file_name(self, file_name: str, payload: str) -> str:
        """
            Метод добавления в имена новых файлов из облака webdav_manager перед сохранением в minio "метки"
            любых данных для идентификации.

            :param file_name: Имя файла с расширением.
            :param payload: Строка с полезной нагрузкой.
            :return: Обновленное имя.
        """

        try:
            # Разделяем имя файла и расширение
            name_part, ext = self.split_extension_file(file_name)

        except ValueError as e:
            raise ValueError(
                f'❌ Ошибка формирования тега: {e}'
            )

        # Формируем новое имя файла
        return f"{name_part}_{payload}{ext}"

    def replace_extensions(self, file_name: str, extensions_for_replace: str) -> str:
        """
            Метод замены расширения в имени файла.

            :param file_name: Имя файла с расширением.
            :param extensions_for_replace: Новое расширение файла.
            :return: Обновленное имя.
        """
        # Разделяем имя файла и расширение
        name_part, _ = self.split_extension_file(file_name)

        return f'{name_part}.{extensions_for_replace}'

    def execute_migration_new_files(self) -> None:
        """
            Метод скачивания новых файлов (проверка имеющихся в minio) из облака webdav_manager в minio
            :return: None, выполнено сохранение файлов в minio. todo
        """

        print(
            f'\n\n'
            '================================================================================='
            '=========================\n'
            f'🔰 ============================================ *** Старт переноса файлов из WEBDAV в MINIO ***\n'
            '================================================================================='
            '=========================\n'
            f'\n\n'
        )

        print(
            f'\n\n'
            f'♻️ ============================================ *** Старт сканирования директории  ***\n'
            f'\n\n'
        )
        # ------------------------------- 1. :
        # Получаем список всех папок и файлов в директории: todo делать генератором?
        result_file_names_in_path_dicts: list[dict] = self.webdav_manager.get_all_file_names_in_directory()
        # formating_data = PPrintInit().set_params().pformat(object=result_file_names_in_path_dicts)
        formating_data = json.dumps(result_file_names_in_path_dicts, indent=4, ensure_ascii=False)

        print(
            f'\n'
            f'📁 ============================================ ** Получен список всех папок и файлов в директории ** '
            # f'{result_file_names_in_path_dicts}'
            f'\n'
        )
        print(formating_data)
        print(f'\n')
        # Вывод в лог list[dict] с переносами и отступами:
        # beauty_code_for_log.pprint(result_file_names_in_path_dicts)

        # ------------------------------- 2. :
        # Перебираем полученные данные о содержащихся файлах и папках (включая вложенные) в указанной директории:
        for folder_report_dict in result_file_names_in_path_dicts:

            files_count: int = folder_report_dict['files_count']
            origin_path: str = folder_report_dict['origin_path']
            file_names: list[dict] = folder_report_dict['files_metadata']

            # ------------------------------- 2.0. Проверка на пустоту:
            if files_count <= 0:
                print(
                    f'\n\n'
                    f'⚠️ ------------------ В указанной директории  [{origin_path}] отсутствуют файлы: [{file_names}]'
                )
                continue

            # ------------------------------- 3. Перебираем полученные файлы:
            for numb, file_metadata_dict in enumerate(file_names, start=1):

                print(
                    f'\n'
                    f'============================================ * Старт обработки файла №_[{numb}] * '
                )

                # ------------------------------- 3.1. Распаковываем данные для файла:
                file_name = file_metadata_dict['file_name']
                size = file_metadata_dict['size']
                file_id = file_metadata_dict['id']
                hash_id = file_metadata_dict['hash_id']

                # ------------------------------- 3.2. Фильтруем по расширению файла:
                if not self.check_extensions_by_file(file_name=file_name, extensions=self.allowed_extensions):
                    print(
                        f'\n\n'
                        f'    ⚠️ Пропуск файла  [{file_name}] - недопустимое расширение: '
                        f'[{self.split_extension_file(file_name)[1]}]'
                    )
                    continue

                # ------------------------------- 3.2.1. Проверка на старый формат (True if xls):
                value_check_xls = self.check_extensions_by_file(file_name=file_name, extensions=['xls'])
                # print(
                #     f'\n'
                #     f'    ➕ 0. Проверка на старый формат (xls): [{value_check_xls}]'
                # )

                if value_check_xls:
                    # Заменяем в имени файла расширение на нужное
                    file_name_result = self.replace_extensions(file_name=file_name, extensions_for_replace='xlsx')
                    # print(
                    #     f'\n'
                    #     f'    ➕ 0.1. В имени файла произведена замена расширения xls -> xlsx : [{file_name_result}]'
                    # )
                else:
                    file_name_result = file_name

                # ------------------------------- 3.3. Преобразования:
                payload = f'id[{file_id}]_hash[{hash_id}]'
                # print(
                #     f'\n'
                #     f'    ➕ 1. Сформирован payload: {payload}'
                # )

                # Формирование итогового имени файла, которое будет
                # сравниваться и будет присваиваться новому файлу:
                result_file_name_for_check_in_minio = self.add_payload_in_file_name(
                    file_name=file_name_result,
                    payload=payload
                )
                # print(
                #     f'\n'
                #     f'    ➕ 2. Сформировано новое имя файла: {result_file_name_for_check_in_minio}'
                # )

                # ------------------------------- 3.4. Проверяем, есть ли файл в МИНИО:

                # print(
                #     f'\n'
                #     f'    ➖ 3.1. Проверка наличия файла [{result_file_name_for_check_in_minio}] в minio.'
                # )

                file_container = self.minio_manager.get_file_container(
                    bucket_name=self.bucket_name,
                    file_name=result_file_name_for_check_in_minio
                )

                file_exists: bool = self.minio_manager.check_file_exists(file_container)
                # print(
                #     f'\n'
                #     f'    ➕ наличие файла [{file_exists}].'
                # )

                # Если такой файл существует на сервере:
                if file_exists:
                    # print(
                    #     f'\n\n'
                    #     f'    ⏭️ Пропуск файла  [{result_file_name_for_check_in_minio}] - уже содержится в minio.'
                    # )
                    continue

                # ------------------------------- 3.5. Скачиваем файл:
                # Собираем путь к файлу:
                path_file = origin_path + file_name

                print(
                    f'\n'
                    f"    ➖ 4.1. Скачивание файла из WEBDAV: [{file_name}], [{path_file}]"
                )

                byte_file = self.webdav_manager.download_byte_file(path_file=path_file, file_size=size)

                print(
                    f'\n'
                    f"    ➕ 4.2 Файл скачен: {file_name}"
                )

                # ------------------------------- 3.6. Сохранение в МИНИО:

                print(
                    f'\n'
                    f"    ➖ 5.1. Загрузка файла в MINIO: [{result_file_name_for_check_in_minio}], [{path_file}]"
                )

                # ------------------------------- 3.6.1 Преобразуем файлы xls -> xlsx:
                if value_check_xls:
                    print(
                        f'\n'
                        f'    ➕ 5.1.1. Фйл в старом формате (xls). Выполняется конвертирование в xlsx:'
                    )

                    # result_byte_file = self.xl_converter.convert_xls_to_xlsx(byte_file_xl=byte_file)
                    result_byte_file = XlConverterCore(byte_file_xl=byte_file).convert_xls_to_xlsx()

                    print(
                        f'\n'
                        f'    ➕ 5.1.2. Конвертирование в xlsx завершено!'
                    )
                else:
                    result_byte_file = byte_file

                # -------------------------------
                # Удаляем ключ и значение, т.к. на латиницу ругается МИНИО.
                del file_metadata_dict['file_name']

                self.minio_manager.upload_file(
                    bucket_name=self.bucket_name,
                    file_name=result_file_name_for_check_in_minio,
                    byte_file=result_byte_file,
                    metadata=file_metadata_dict,
                    tag=str(hash_id)
                )

                print(
                    f'\n'
                    f'    ✔️ 5.2 Файл [{result_file_name_for_check_in_minio}] загружен!\n'
                    f'\n'
                    f'    Метаданные: {file_metadata_dict}'
                    f'\n'
                )

                # Вывод в лог list[dict] с переносами и отступами:
                # beauty_code_for_log.pprint(file_metadata_dict)

        print(
            f'\n\n'
            f'✅ Перенос файлов завершен.'
        )
