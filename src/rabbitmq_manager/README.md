# RabbitMQ Manager

Инструмент для работы с очередями RabbitMQ с поддержкой Airflow.

## 📌 Основные возможности

1. **Гибкое подключение** через интерфейс `ConnectionBase`


2. **Два режима работы на получение**:
   - `basic_get()` - для Airflow (одно сообщение за раз)
   - `basic_consume()` - для сервисов (непрерывное чтение)
   

3. **Общий режим работы на отправку**:
   - `start_basic_publish()` - для Airflow и для внешнего применения.


4. **Надежная отправка** сообщений с подтверждением


5. **Кастомизируемая обработка** через классы-обработчики


6. **Поддержка конфигурации** через переменные окружения и Airflow Connections


## 🛠 Установка и настройка

1. Установите зависимости:
```bash
pip install pika pendulum python-dotenv
```

## Настройте подключение (через .env или Airflow Connection):
    CONFIG_RMQ_HOST=your_host
    CONFIG_RMQ_PORT=5672
    CONFIG_RMQ_USER=user
    CONFIG_RMQ_PASSWORD=pass
    CONFIG_RMQ_VHOST=/
    CONFIG_RMQ_QUEUE_NAME=your_queue

## 🚀 Быстрый старт

1. Создание обработчика сообщений:

```python
from rabbitmq_manager.message_handler_base import MessageHandlerBase
from pika.spec import BasicProperties

class MyHandler(MessageHandlerBase):
    def process_message(self, msg: dict, properties: BasicProperties) -> bool:
        print(f"Обработка: {msg}")
        return True  # Подтвердить обработку
```

2. Локальное использование:

```python
from rabbitmq_manager import RabbitmqManager
from configs_rabbitmq import OutsideConfigRabbitMQ
from connections_rabbitmq import ConnectionRabbitMQ

config = OutsideConfigRabbitMQ()
connection = ConnectionRabbitMQ(config)
manager = RabbitmqManager(connection)

# Чтение сообщений
manager.start_basic_get("your_queue", MyHandler())

# Отправка сообщений
messages = [{"data": "example"}]
manager.start_basic_publish("your_queue", messages)
```

## 3. Использование в Airflow
```python
from airflow import DAG
from rabbitmq_manager import RabbitmqManager
from configs_rabbitmq import AirflowConfigRabbitMQ
from connections_rabbitmq import ConnectionRabbitMQ

def process_rabbitmq(**context):
    config = AirflowConfigRabbitMQ()
    connection = ConnectionRabbitMQ(config)
    manager = RabbitmqManager(connection)
    manager.start_basic_get("your_queue", MyHandler())

with DAG(...) as dag:
    PythonOperator(task_id="process_queue", python_callable=process_rabbitmq)
```

## 🏗 Структура проекта

    rabbitmq_manager/
    ├── __init__.py
    ├── rabbitmq_manager.py       # Основной класс для работы с очередями
    ├── message_handler_base.py   # Базовый класс обработчика
    ├── custom_errors.py          # Кастомные исключения
    ├── connections_rabbitmq.py   # Реализация подключения
    └── configs_rabbitmq.py       # Конфигурации для локального и Airflow

## 🔧 Детали реализации

Особенности для Airflow

    Идемпотентность: Повторные вызовы безопасны
    Короткие задачи: Нет бесконечных циклов
    Логирование: Подробный вывод статуса

Безопасность

    Ручное подтверждение сообщений (ack/nack)
    Обработка ошибок формата сообщений
    Поддержка TLS (через параметры подключения)

## 🐞 Обработка ошибок
Инструмент перехватывает следующие ошибки:

    EmptyMessageError - пустое сообщение
    ValueKeyError - отсутствие обязательных полей
    JSONDecodeError - невалидный JSON