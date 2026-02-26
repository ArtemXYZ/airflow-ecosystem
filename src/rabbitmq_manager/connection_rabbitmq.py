"""
    Модуль содержит конструктор подключений к RabbitMQ.
"""

# ---------------------------- Сторонние:
import pika

# ---------------------------- Локальные:
from src.connections_interface.connection_base import ConnectionBase


# ======================================================================================================================
class ConnectionRabbitMQ(ConnectionBase):
    """
        Конструктор подключений к RabbitMQ.
    """

    # todo: где супер класс?

    def get_connect(self):
        """
            pass
        """

        connection_params = pika.ConnectionParameters(
            host=self.config['HOST'],
            port=self.config['PORT'],
            virtual_host=self.config['VHOST'],
            #
            credentials=pika.PlainCredentials(
                self.config['USER'],
                self.config['PASSWORD']
            ),
            # heartbeat=self.config['HEARTBEAT'],
            # blocked_connection_timeout=self.config['TIMEOUT']
        )

        return pika.BlockingConnection(connection_params)





# ======================================================================================================================
# class ConnectionRabbitMQ(ConnectionBase):
#     """
#         Конструктор подключений к RabbitMQ.
#     """
#
#     def __init__(self, config: ConfigBase):
#
#         # todo реализовать как метод в базовом классе, вызывать в get_connect
#         self.config: dict = config.get_config()
#
#         self.connection_params = pika.ConnectionParameters(
#             host=self.config['HOST'],
#             port=self.config['PORT'],
#             virtual_host=self.config['VHOST'],
#             #
#             credentials=pika.PlainCredentials(
#                 self.config['USER'],
#                 self.config['PASSWORD']
#             ),
#             # heartbeat=self.config['HEARTBEAT'],
#             # blocked_connection_timeout=self.config['TIMEOUT']
#         )
#
#     def get_connect(self):
#         return pika.BlockingConnection(self.connection_params)
