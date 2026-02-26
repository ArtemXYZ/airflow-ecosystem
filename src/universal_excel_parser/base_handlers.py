"""
    Модуль содержит базовый класс для наследования под определение конкретной логики обработки на конкретную ячейку.
"""

# ---------------------------- Базовые:
from abc import ABC, abstractmethod

# ---------------------------- Сторонние:
# ---------------------------- Локальные:
from src.universal_excel_parser.custom_errors import (
    CustomCellHandlerError,
    ParsedCellDataNotFoundError,
    ParsingContainerEmptyError
)


# ======================================================================================================================
class CellHandlerBase(ABC):
    """
        Базовый класс (шаблон) для определения конкретной логики обработки под конкретную ячейку в дочернем классе.

        Подразумевается создание эксклюзивной логики в отдельном классе с единственным методом (стандартным),
        который будет передаваться в протокол дя дальнейшего вызова при чтении протокола.
    """

    def __init__(self):

        # ---------------------------- Дополнительные данные, используемые в обработчике

        # Данные полученные из документа в ходе обработки:
        self.processed_data: dict | None = None

        # Любые другие произвольные данные:
        self.args_data: tuple | None = None

        # Любые другие произвольные данные:
        self.kwargs_data: dict | None = None

    def add_data_to_result_parsing(self, target_cell_name: str, data: any, title_key: str) -> None:
        """
            Общая логика сохранения данных.
            Можно переопределить в дочерних классах при необходимости.

            # :param container_data: Словарь "result_parsing" передаваемый из верхнего уровня
            #     где хранятся общие результаты.
            :param target_cell_name: Ключ для словаря выходного значения (извлекается из атрибута title  \
                класса ParsingProtocol). Позволяет осуществлять поиск в результатах при их извлечении, \
                является алиасом для целевой ячейки, позволяя абстрагироваться от конкретного указания адреса ячейки \
                (адрес ячейки не несет логическую и смысловую нагрузку, тогда как имя дает точное понимание, \
                какой объект хранится в ячейке).
            :param data: Основные данные, полезная нагрузка, собранные данные.
            :param title_key: Ключ из атрибута title класса ParsingProtocol.
            :return: Добавляет вновь спарсенные данные в словарь "result_parsing" = "processed_data".
        """

        # Проверяем, не существует ли уже такой ключ
        if title_key in self.processed_data:
            print(f"⚠️  Внимание: ключ [{title_key}] уже существует и будет перезаписан")

        part = {
            title_key: {
                'target_cell_name': target_cell_name,
                'data': data,
            }
        }

        self.processed_data |= part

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

        # Если есть данные (! Важно: если это первая точка шага, то данных не будет):
        if self.processed_data:

            # Обращение в словаре по ключу (title в протоколе) к вложенному словарю с данными:
            data_container: dict = self.processed_data.get(title_key)

            if data_container:
                # Обращение к основным данным парсинга:
                return data_container.get('data')
            else:
                raise ParsedCellDataNotFoundError(
                    f'🔍 отсутствуют данные искомой ячейки [title in Protocol: {title_key}] '
                    f'в результатах парсинга документа, необходимых для работы обработчика'
                    )
        else:
            raise ParsingContainerEmptyError('🗑 контейнер с результатами парсинга документа пустой')

    @abstractmethod
    def set_process(self, cell_data: any) -> any:  # , data: dict | None = None
        """
            Метод для переопределения, должен содержать логику обработки для конкретной ячейки.
            :param cell_data: Данные ячейки, подлежащие обработке.
        """
        pass

    def execute(self, cell_data: any, cell_name: str, processed_data: dict | None = None, *args, **kwargs) -> any:
        """
            Основной метод исполнительный. Выполняет переданную логику из set_process.

            :param processed_data: Контейнер с данными получаемыми в ходе обработки ячеек, указанных в протоколе \
                (данные наполняются по мере обработки документа и наполненность зависит от того на каком шаге \
                обработки парсер, то есть если необходимо использовать данные на первом шаге, то в контейнере \
                не будет данных, а на втором уже будут содержаться). \
                Другими словами - это искомые данные, которые могут быть использованы в кастомных обработчиках,  \
                например для выполнения запросов с уже полученными данными, например даты или др.
            :param cell_name: Имя ячейки, для которой передан метод.
            :param cell_data: Содержание ячейки.
            :param args: Дополнительные параметры.
            :param kwargs: Дополнительные параметры.

            :return: Значение в соответствии с логикой в "set_process".
        """

        self.processed_data = processed_data
        self.args_data = args
        self.kwargs_data = kwargs

        try:

            return self.set_process(cell_data)  # , processed_data

        except CustomCellHandlerError as e:
            raise CustomCellHandlerError(
                f'⛔️ Данные целевой ячейки [{cell_name}] не прошли обработку: [{e}]'
            )

        except (ParsedCellDataNotFoundError, ParsingContainerEmptyError) as e:
            raise CustomCellHandlerError(
                f'⛔️ Невозможно выполнить обработку целевой ячейки [{cell_name}]: [{e}]'
            )

        except Exception as e:
            raise Exception(
                f'⛔️ Непредвиденная ошибка в кастомном обработчике целевой ячейки [{cell_name}]: [{e}]'
            ) from e  # Проброс полного трейсбека

