"""
    Менеджер запросов (на базе requests) к корпоративному "локальному облаку"
    основанному на работе протокола WebDAV.
"""


# ---------------------------- Базовые:
from xml.etree import ElementTree as ET
from urllib.parse import unquote  # , urlparse

# ---------------------------- Сторонние:
from requests.auth import HTTPBasicAuth

# -------------------------------- Локальные модули
from src.requests_adapter.requests_adapter import RequestAdapter
from src.validators.validator import Validator


# ======================================================================================================================
class WebDAVCustomClient:
    """
        Менеджер запросов (на базе requests) к корпоративному "локальному облаку"
        основанному на работе протокола WebDAV.

        WebDAV — протокол, который превращает сервер в сетевое хранилище.
        Он работает через обычный HTTP, легко настраивается и поддерживается почти всеми платформами.

        * Справка:

            WebDAV — это как бы локальный доступ к облачному хранилищу, только без специального софта и к своему
            личному. Работает поверх обычного HTTP или HTTPS, а выглядит как обычный сетевой диск.
    """

    def __init__(
            self,
            webdav_hostname,
            username,
            password,
            base_folder,
            base_path,
    ):

        self.username = username
        self.password = password

        # Базовый путь, корень:
        self.base_path = base_path
        # + папка
        self.base_folder = base_folder

        # Базовый URL вашего WebDAV сервера
        self.webdav_hostname = webdav_hostname
        # self._minio_engine = minio_engine

        # Полный путь к папке:
        self._full_path_for_folder = f"{self.webdav_hostname}{self.base_path}{self.base_folder}"
        # print(self._full_path_for_folder)
        # Базовый путь к папке:
        # self._base_path = f"{self.webdav_hostname}{self.base_path}"

        # Результат сканирования указанной директории на наличие файлов:
        self._tree_all_files_and_folders: list = []

        # --------------------------------
        self.auth = HTTPBasicAuth(self.username, self.password)
        self.request_container = RequestAdapter()

        # # Инструмент для работы в МИНИО:
        # self.request_container = MinIOManager(minio_connection=self._minio_engine)

        # Валидация аргументов:
        self._valid = Validator()

    @staticmethod
    def validation_path(path) -> str:
        """
            Проверяет переданную строку на наличие закрывающего слеша ('/').

            Работаем без "os" модуля, тк это не директория, а http строка.
            :return: Всегда возвращает путь с закрывающим слешем, даже если он не был передан в пути.
        """

        end_char = path.split('/')[-1]

        # Если нет закрывающего слеша:
        if end_char != '':
            return path + '/'

        else:
            return path

    @property
    def valid_full_path_for_folder(self) -> str:
        """
            Проверяет переданную строку на наличие закрывающего слеша ('/') для базового пути.

            :return: Всегда возвращает путь с закрывающим слешем, даже если он не был передан в пути.
        """

        return self.validation_path(self._full_path_for_folder)

    @staticmethod
    def _get_folder_and_file_name(path: str) -> tuple:
        """
             Извлекаем (парсим в xml-ответе) имена папок и имена файлов в указанной директории.

                * Декодирует строку типа '/dav/files/obrabotka/%20%d0%a0%d0%be%d0%b7%d0%bd%d0%b8%d1%86%d0%b0/',
                получая чистое имя папки или файла.

                * Особенность: первый результат в структуре ответа всегда имя корневой папки. Необходимо обрабатывать!

            :param path: '/dav/files/obrabotka/%20%d0%a0%d0%be%d0%b7%d0%bd%d0%b8%d1%86%d0%b0/'
            :return: %20%d0%a0%d0%be%d0%b7%d0%bd%d0%b8%d1%86%d0%b0 -> 'Имя папки + файла в кортеже'
        """

        # Декодируем URL-encoded строку:
        decoded_path = unquote(path)
        # print(decoded_path)
        # Разбиваем по '/' строку с полученным путем:
        split_decoded_path = decoded_path.split('/')
        # print(split_decoded_path)
        # ------------------------------------ 1. Отделяем файлы:

        # Извлекаем последний элемент пути (%20%d0%a0%d0%be%d0%b7%d0%bd%d0%b8%d1%86%d0%b0) - имя файла:
        file_name = split_decoded_path[-1]
        # print(file_name)

        # ------------------------------------ 2. Отделяем папки:

        # Извлекаем последний элемент пути (/ПАПКА/) - имя папки:
        folder_name = split_decoded_path[-2]
        # print(folder_name)

        return folder_name, file_name

    def _pars_xml(self, byte_file: bytes, origin_path: str) -> dict:
        """
            Разбирает ответ от сервера из xml.

            :param byte_file: Ответ от сервера в байтах
            :param origin_path: Исходная директория, где осуществляется поиск.
            :return: Список имен файлов.
        """

        result_folder_name = set()

        # Сохраняем только имена файлов.
        result_file_name = set()

        # Сохраняем все доступные метаданные файлов.
        result_file_metadata = []

        # Итерации специально считаются с 0 (enumerate(), start=0):),
        # т.к. в ответах всегда +1 (базовая папка, которая пропускается)
        iteration_count = 0

        # 0. ------------------------------------------------------------- Подготовка доп. данных:
        # 0.1. ---------------------------------- Разбиваем по '/' строку с базовым путем, директорию поиска:
        split_origin_path = origin_path.split('/')

        # 0.2. ---------------------------------- Отделяем папку базовой директории:
        # Извлекаем последний элемент пути (/ПАПКА/) - имя папки:
        origin_folder_name_tmp = split_origin_path[-1]

        # 0.2.1 ---------------------------------- Правильно извлекаем имя папки (в различных сценариях):
        # Если в базовом пути имеется '/' на конце, тогда:
        if origin_folder_name_tmp == '':
            origin_folder_name_tmp = split_origin_path[-2]

        # Иначе
        origin_folder_name = origin_folder_name_tmp if origin_folder_name_tmp != '' else split_origin_path[-2]

        # ------------------------------------------------------ Итерируем по структуре ответа:

        # Парсим XML ответ
        root = ET.fromstring(byte_file)

        for numb, response in enumerate(root.findall('{DAV:}response'), start=0):

            # 1. ------------------------------------------------------------- Извлечение данных:

            # 1.1. ---------------------------------- Извлекаем путь с именем:
            # 'path_file': '/remote.php/dav/files/obrabotka/%20%d0%a0%d0%be%d0%b7%d0%bd%d0%b8%d1%86%d0%b0/'
            href = response.find('{DAV:}href').text

            # 1.1. ---------------------------------- Извлекаем свойства объекта:
            _prop_stat = response.find('{DAV:}propstat')
            _property = _prop_stat.find('{DAV:}prop')

            # 1.1.0. ------------------------------------
            _size = _property.find('{DAV:}getcontentlength')
            size = int(_size.text) if _size is not None else 0

            # 1.1.1. ---------------------------------- last_modified
            _last_modified = _property.find('{DAV:}getlastmodified')
            last_modified = _last_modified.text if _last_modified is not None else None
            # print(last_modified, 'last_modified')

            # Бесполезно:
            # _is_collection = _property.find('{DAV:}iscollection')
            # is_collection = _is_collection.text if _is_collection is not None else None

            # 1.1.2. ---------------------------------- file_id:
            # FileID (для Nextcloud/OwnCloud)
            _file_id = _property.find('{http://owncloud.org/ns}fileid')
            file_id = _file_id.text if _file_id is not None else None
            # print(file_id, 'file_id')

            # 1.1.3. ---------------------------------- Универсальный идентификатор/хеш файла для WebDAV:
            _hash = _property.find('{DAV:}getetag')
            hash_id = _hash.text.strip('"') if _hash is not None else None  # Удаляем кавычки вокруг ETag
            # print(hash, 'hash_id')

            # 2. ------------------------------------------------------------- Обработка данных:

            # 2.1. ---------------------------------- Декодируем URL-encoded строку:
            folder_and_file_names = self._get_folder_and_file_name(href)

            folder_name, file_name = folder_and_file_names
            # print(folder_and_file_names)

            # 2.2. ---------------------------------- Фильтрация мусорных данных и сохранение валидных данных:

            # Пропускаем корневую папку:
            if folder_name != '':
                # Сохраняем в set только имя папки:
                result_folder_name.add(folder_name)

            # Пропускаем, если нет имени файла:
            if file_name != '':
                # Сохраняем в set только имя файла:
                result_file_name.add(file_name)
                result_file_metadata.append(
                    {
                        'id': str(file_id),
                        'hash_id': str(hash_id),
                        'file_name': file_name,
                        'size': str(size),
                        'last_modified': last_modified,
                    }
                )

            # Сохраняем номер итерации (для результата итогового):
            iteration_count = numb
        # print(result_folder_name)
        # Удаляем мусорное значение (в ответе возвращается корневая папка, а не содержание):
        result_folder_name.discard(origin_folder_name)
        # print(result_folder_name)

        # 3. ------------------------------------------------------------- Формирование результата:

        # Результат для указанной директории:
        iter_files_and_folders = {
            'files_count': iteration_count,  # int
            'origin_path': origin_path,  # str
            'origin_folder': origin_folder_name,  # str
            'folder_names': list(result_folder_name),
            'files_metadata': result_file_metadata,  # list[dict]
            'file_names': list(result_file_name),
        }

        # print(f'Промежуточный результат: {iter_files_and_folders}')

        return iter_files_and_folders

    def get_dict_lists_folders_and_files(self, path: str | None = None) -> dict:
        """
            Получить список файлов и папок в указанной директории.
            :param path: Путь для поиска.
            :return: Словарь с данными по имеющимся вложенным папкам и файлами (указывается в кортеже с размером).
        """

        # Обработка пути (добавляет слеш, если нет на конце пути):
        url_for_getting_data = self.validation_path(path) if path else self.valid_full_path_for_folder

        _headers = {
            'Depth': '1',
            'Content-Type': 'application/xml'
        }

        # # Тело запроса для получения списка файлов (не трогать структуру - ломает запрос)
        # propfind_body = """<?xml version="1.0" encoding="utf-8" ?>
        #     <d:propfind xmlns:d="DAV:">
        #         <d:prop>
        #             <d:displayname/>
        #             <d:getcontentlength/>
        #             <d:getlastmodified/>
        #             <d:iscollection/>
        #         </d:prop>
        #     </d:propfind>"""

        # Тело запроса для получения списка файлов с уникальными ID (Nextcloud/OwnCloud)
        propfind_body = """<?xml version="1.0" encoding="utf-8" ?>
            <d:propfind xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">
                <d:prop>
                    <d:displayname/>
                    <d:getcontentlength/>
                    <d:getlastmodified/>
                    <d:iscollection/>
                    <oc:fileid/> 
                    <d:getetag/> 
                </d:prop>
            </d:propfind>"""

        response = self.request_container.execute_propfind(
            url=url_for_getting_data,
            auth_params=self.auth,
            data=propfind_body,
            verify=False,
            headers=_headers
        )

        return self._pars_xml(response, origin_path=url_for_getting_data)

    def get_all_file_names_in_directory(self, path_folder: str | None = None):
        """
            Рекурсивное извлечение всех имеющихся файлов в указанной директории, включая во вложенных папках.
            :param path_folder: Путь для поиска.
            :return:
        """

        # 1. Первичное извлечение данных (если не указан путь, то из базовой папки):
        dict_lists_folders_and_files = self.get_dict_lists_folders_and_files(path_folder)

        # Указывает на базовую папку:
        # origin_folder = dict_lists_folders_and_files['origin_folder']

        # Указывает на наличие вложенных папок:
        folder_names: list = dict_lists_folders_and_files['folder_names']

        # Указывает на базовую директорию:
        origin_path: list = dict_lists_folders_and_files['origin_path']

        # files_count: int = dict_lists_folders_and_files['files_count']

        # Указывает на наличие файлов в корне директории:
        # file_names: list = dict_lists_folders_and_files['file_names']

        # ---------------------------------- 1. Если нет вложенных папок:
        if not folder_names:

            # Добавляем в результат как есть:
            self._tree_all_files_and_folders.append(dict_lists_folders_and_files)
            return self._tree_all_files_and_folders

        # ---------------------------------- 2. Если есть вложенные папки:
        else:

            # Добавляем данные текущей директории (файлы):
            self._tree_all_files_and_folders.append(dict_lists_folders_and_files)

            # Добавляем данные по вложенным папкам:
            for numb, folder_name in enumerate(folder_names):

                # Прописываем полный путь со вложенными папками:
                path_child_folder_name = origin_path + folder_name
                # print(f'2.2 +++. {path_child_folder_name}')

                # Либо полный путь к папке либо ничего (авто: базовая папка переданная при инициализации):
                self.get_all_file_names_in_directory(path_folder=path_child_folder_name)

        return self._tree_all_files_and_folders

    def download_byte_file(self, path_file: str, file_size: int) -> bytes:
        """
            Скачать файл с WebDAV сервера.
            :param file_size:
            :param path_file: Путь к файлу на сервере вида "https://cloud.cdu.local/remote.php/dav/files/obrabotka/"
        """

        self._valid.validator(path_file, str)

        if int(file_size) >= 500000:
            print(f'    ⚠️ Сработал ограничитель по размеру файла:  [{file_size}]!')
            pass

        response = self.request_container.execute_get(
            url=path_file,
            mode='bytes',
            auth_params=self.auth,
            # stream=True
            verify=False,
        )

        return response
