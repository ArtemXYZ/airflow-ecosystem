"""
    Интерфейс инъекций зависимостей применяемых в ExcelFilesHandler.
"""

from abc import ABC, abstractmethod

from sqlalchemy.engine.base import Connection


# ======================================================================================================================
class InjectionBase(ABC):
    """
        Интерфейс для классов с пользовательскими реализациями инъекций зависимостей.
    """

    @staticmethod
    def extract_parsed_cell_data(result_parsing: dict, title_key: str) -> any:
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

            :param title_key: Ключ в словаре с результатами парсинга "result_parsing" \
                (передается из атрибута title класса ParsingProtocol).
            :param result_parsing: Извлеченные данные из целевых ячеек.
            :return: Искомые данные.
        """

        # Обращение в словаре по ключу (title в протоколе) к вложенному словарю с данными:
        date_container: dict = result_parsing.get(title_key)

        # Обращение во вложенном словаре по ключу 'data' непосредственно к самим данным парсинга:
        return date_container.get('data') if date_container else None

    @abstractmethod
    def implement(self, conn: Connection, result_parsing: dict, received_forms_report_row: dict):  # introduce
        """
            Переопределяемый метод под частную логику.

            :param conn: Подключение переданное из декоратора (при вызове метода conn не предается).
            :param result_parsing: Извлеченные данные из целевых ячеек.
            :param received_forms_report_row: Данные об отчете внесенные в таблицу received_forms \
                (создается на каждый обработанный документ).
        """
        pass
