"""
    Модуль содержит интерфейс для дочерних классов-контейнеров логики обработки сообщения.
"""

from abc import ABC, abstractmethod

from pika.spec import BasicProperties


# ======================================================================================================================
class MessageHandlerBase(ABC):
    """
        Интерфейс для дочерних классов-контейнеров логики обработки сообщения.

        * properties:
            properties (pika.spec.BasicProperties) - свойства сообщения (заменено на _ в вашем коде):
            properties.content_type - MIME-тип (например, "application/json")
            properties.headers - дополнительные заголовки
            properties.message_id - ID сообщения
            properties.timestamp - время отправки
            body (bytes) - тело сообщения (бинарные данные)
    """

    # def __init__(self, msg: dict, properties):
    #     self.msg = msg
    #     self.properties = properties

    @abstractmethod
    def process_message(self, msg: dict, properties: BasicProperties):
        """
            Метод предназначен для вызова в дочернем классе для реализации частной логики обработки сообщений.
            Метод должен возвращать булево значение для случаев:
                1. False: Некорректное сообщение - будет удалено из очереди на уровне выше.
                2. True: Сообщение обработано - будет отправлено подтверждение на уровне выше.
                3. В остальных случаях (непредвиденных ошибках) - управление через их перехват на уровне выше.
            Основная логика обработки сообщения
        """
        pass
