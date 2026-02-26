"""
    Модуль содержит шаблон интерфейса предназначенного для дочерних классов реализующих обертку "движка" запросов.
"""

from abc import ABC, abstractmethod


# ======================================================================================================================
class RequestBase(ABC):
    """
        Абстрактная реализация (шаблона, интерфейса в соответствии с паттерном "Command") для унифицирования классов
        предназначенных для выполнения запросов (приводит к единому интерфейсу методы в дочерних классах,
        декларируя строгое соответствие шаблону).

        * Является шаблоном "Command" в цепочке взаимодействия.
    """

    @abstractmethod
    async def execute_get(
            self,
            url: str,
            params: dict = None,
            cookies: dict = None,
            mode: str = 'json'
    ) -> object | dict | bytes | str:
        pass

    @abstractmethod
    async def execute_post(
            self,
            url: str,
            payload_data: dict = None,
            payload_json: dict = None,
            cookies: dict = None,
            mode: str = 'json'
    ) -> object | dict | bytes | str:
        pass
