"""
    Конфигурация RabbitMQ.

    ***  Параметры:

        * PORT: 5672
            Порт подключения к RabbitMQ
            Когда нужен: Если RabbitMQ работает на нестандартном порту
            По умолчанию: 5672 (можно не указывать)
            Если нет: Будет использован порт 5672

        * VHOST: '/'
            Виртуальный хост (логическое разделение внутри RabbitMQ)
            Когда нужен: Если у вас созданы виртуальные хосты (не дефолтный '/')
            По умолчанию: '/' (можно не указывать)
            Если нет: Будет использован корневой vhost

        * EXCHANGE: 'app_exchange'
            Название обменника (exchange)
            Когда нужен: Если используется не дефолтный обменник (не прямое подключение к очереди)
            Если нет: Сообщения будут отправляться напрямую в очередь (default exchange)

        * ROUTING_KEY: 'app.routing.key'
            Ключ маршрутизации
            Когда нужен: Если используется exchange с типом direct/topic/headers
            Если нет: Для default exchange не требуется

        * HEARTBEAT: 600
            Интервал heartbeat-проверки соединения (в секундах)
            Когда нужен: Для долгих обработчиков сообщений или нестабильных соединений
            По умолчанию: Обычно 580-600 (можно не указывать)
            Если нет: RabbitMQ сам определит оптимальное значение

        * TIMEOUT: 5
            Таймаут блокировки соединения (в секундах)
            Когда нужен: Для обработки ситуаций, когда RabbitMQ недоступен
            По умолчанию: None (можно не указывать)
            Если нет: Будет ждать бесконечно при проблемах с сетью
            Ваш случай (только приём сообщений)
"""

import os
from dotenv import find_dotenv, load_dotenv  # Для переменных окружения

from src.config_interface.config_base import ConfigBase

# ---------------------------- Airflow
from airflow.hooks.base import BaseHook

# ======================================================================================================================
load_dotenv(find_dotenv())  # Загружаем переменную окружения


# ======================================================================================================================
class OutsideConfigRabbitMQ(ConfigBase):  # ConfigMakerRabbitmqLocal LocalRabbitMQConfig
    """
        Параметры подключения к Rabbitmq для работы локально.
    """

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к Rabbitmq.
        """

        return {
            'HOST': os.environ.get('CONFIG_RMQ_HOST'),
            'PORT': os.environ.get('CONFIG_RMQ_PORT'),
            'USER': os.environ.get('CONFIG_RMQ_USER'),
            'PASSWORD': os.environ.get('CONFIG_RMQ_PASSWORD'),
            'VHOST': os.environ.get('CONFIG_RMQ_VHOST'),
            'QUEUE': os.environ.get('CONFIG_RMQ_QUEUE_NAME'),
            #
            # 'EXCHANGE': os.environ.get('CONFIG_RMQ_EXCHANGE'),
            # 'ROUTING_KEY': os.environ.get('CONFIG_RMQ_ROUTING_KEY'),
            'HEARTBEAT': 600,
            'TIMEOUT': 5
        }


class AirflowConfigRabbitMQ(ConfigBase):
    """
        Параметры подключения к Rabbitmq для работы в среде Airflow.
    """

    def get_config(self) -> dict:
        """
            Переопределение базового метода.
            :return: Конфигурация подключения к Rabbitmq.
            
            # Автоматически преобразует JSON в dict (получаем доп параметры из экстра):
            # config_mq = json_config_neftregion_mq.extra_dejson
        """

        config_mq: dict = {}

        # Получение конфига подключения к 'RABBITMQ':
        json_config_mq = BaseHook.get_connection('CONFIG_RABBITMQ')

        # Извлечение параметров подключения
        config_mq['HOST'] = json_config_mq.host
        config_mq['PORT'] = json_config_mq.port or 5672  # Значение по умолчанию
        config_mq['USER'] = json_config_mq.login
        config_mq['PASSWORD'] = json_config_mq.password
        # из Extra или '/' по умолчанию 
        config_mq['VHOST'] = json_config_mq.extra_dejson.get('VHOST', '/')  
        config_mq['HEARTBEAT'] = 600
        config_mq['TIMEOUT'] = 5

        return config_mq

# ======================================================================================================================
#
# # 1. Получаем имя очереди из переменной окружения в Airflow.
# try:
#     queue_name: str = Variable.get("NEFTREGION_QUEUE_NAME")  # , default_var=
# except KeyError:
#     raise AirflowException("Переменная NEFTREGION_QUEUE_NAME не найдена в Airflow Variables!")
