# Telegram Dispatchers 

| инструменты оповещений |

    Пакет `Telegram Dispatchers` содержит набор модулей для работы с Telegram в Airflow.
    Модули предназначены для интеграции `Telegram` с `Apache Airflow`,
    предоставляющий функционал отправки уведомлений, 
    обработки ошибок и взаимодействия с `Telegram Bot API`.


## Структура проекта:

    src/telegram_dispatchers/
    ├── custom_errors.py          # Кастомные исключения
    ├── error_sendler.py          # Менеджер отправки уведомлений из Airflow
    ├── tg_sendler.py             # Высокоуровневый клиент для отправки сообщений
    ├── tg_sendler_core.py        # Базовый клиент Telegram API
    └── tokens.py                 # Утилиты для работы с токенами

## Краткое описание основных модулей:

- `tg_sendler.py` - Высокоуровневый клиент для отправки сообщений, документов и фото через Telegram API в Airflow.
    
        Является оберткой `tg_sendler_core` адаптированной под работу с методами Airflow (работает только с Airflow).


- `tg_sendler_core` - Основной клиент для отправки сообщений, документов и фото через Telegram API. 

        Содержит основную логику работы с Telegram API (работает вне Airflow).
  

- `error_sendler.py` - Обработчик ошибок и уведомлений об ошибках выполнения задач Airflow (работает только с Airflow).
        
        Содержит методы соответствующие стандартным методам передачи контекста ошибок в Airflow.


## Полное описание модулей:

### 1. `custom_errors.py`

    Содержит кастомные исключения для обработки ошибок взаимодействия с Telegram API.

#### Исключения:

* NetworkError - Ошибка сети при запросе к Telegram API
* BadRequestError - Ошибка запроса к Telegram API
* TelegramAPIError - Telegram API вернул ошибку
* JSONDecodeCustomError - Ошибка декодирования JSON ответа
* UnexpectedError - Неожиданная ошибка при запросе

### 2. `error_sendler.py`

    Основной модуль для отправки уведомлений из Airflow DAGs. 
    Содержит классы для обработки контекста выполнения задач и формирования сообщений.

**Ключевые классы:**

#### `class  ContextExtractor`

    Анализирует контекст выполнения Airflow и извлекает информацию для уведомлений.

**Методы:**

  * `error_message_maker()` - Формирует сообщение об ошибке
  * `retry_message_maker()` - Формирует сообщение о повторной попытке
  * `success_message_maker()` - Формирует сообщение об успешном выполнении


#### `class ErrorSendler`

    Менеджер отправки сообщений через Telegram бота.

**Методы:**

  * `error_send()` - Отправка уведомления об ошибке
  * `success_send()` - Отправка уведомления об успехе
  * `retry_send()` - Отправка уведомления о повторной попытке

**Готовые функции для callback'ов:**

  * `send_error(context)` - Для on_failure_callback
  * `send_success(context)` - Для on_success_callback
  * `send_retry(context)` - Для on_retry_callback

### 3. `tg_sendler_core.py`

    Базовый клиент для работы с Telegram Bot API. 
    Не требует установки дополнительных библиотек кроме requests.

#### `class TelegramAPIClient`:

**Основные методы:**

  * `send_message()` - Отправка текстовых сообщений
  * `send_document()` - Отправка документов (любых файлов)
  * `send_photo()` - Отправка изображений

**Особенности:**

  * Поддержка как путей к файлам, так и файлоподобных объектов (BytesIO)
  * HTML-форматирование сообщений
  * Обработка ошибок через кастомные исключения
  * Таймаут запросов 60 секунд

### 4. `tg_sendler.py`

    Высокоуровневая обертка для удобной работы с Telegram API в Airflow.

#### `class AirflowTelegramSendler`:

    Автоматическое извлечение токенов из Airflow Variables. Предустановленные параметры чата. 
    Упрощенный интерфейс для отправки сообщений.

### 5. `tokens.py`

    Утилиты для работы с токенами и переменными Airflow.

**Классы:**

#### `class BotTokenInit` - Извлечение токена бота из переменных Airflow.
#### `class AirflowVariablesExtractor` - Универсальный извлекатель переменных.


## Примеры использования:

2. Пример использования в DAG `ErrorSendler`:
```python
from src.telegram_dispatchers.error_sendler import send_error, send_success, send_retry

default_args = {
    'on_failure_callback': send_error,
    'on_success_callback': send_success,
    'on_retry_callback': send_retry,
}

with DAG('my_dag', default_args=default_args) as dag:
    # ваши задачи
```

3. Отправка сообщений с помощью `AirflowTelegramSendler`:
```python

from io import BytesIO
import pandas as pd
from pandas import DataFrame
from src.telegram_dispatchers.tg_sendler import AirflowTelegramSendler

# 1. Получение данных в DataFrame: 
sql_zm = """
    select * from zm05.zm05_new_capacity_v8_tonn
"""
report_file = pd.read_sql(sql=sql_zm, con=db_engine)


# 2. Конвертация DataFrame в Excel в памяти:
excel_buffer = BytesIO() # Создаем буфер
report_file.to_excel(excel_buffer, index=False, engine='openpyxl')
excel_buffer.seek(0)  # Важно: перематываем на начало!


# 3. Инициализация с именем переменной, содержащей токен:
bot = AirflowTelegramSendler(
    token_name='BOT_TOKEN_CDU_MAILING_KC',
    td_id_name='ID_CDU_MAILING_KC'
).bot

# 4. Отправка сообщения:
bot.send_document(
    document=report_file,
    caption=f'🟢 Ежедневный отчет "Емкости_ПНПО".\n\n'
            f'  ➖ Дата формирования скриптом [{formatted_date_now}]\n'
            f'  ➖ Дата в отчете [{report_date_in_file}]',
    filename=f'{formatted_date_now}_Емкости_ПНПО.xlsx '  # 26.08.2025
)
```

4. Аналогично с помощью `TelegramAPIClient`:
```python

from src.telegram_dispatchers.tg_sendler import TelegramAPIClient

client = TelegramAPIClient(bot_token="YOUR_TOKEN", default_chat_id='ID_GROUP')
client.send_message("Задача выполнена ✅")
client.send_document("/path/to/report.csv")
```


## Обработка ошибок

Модуль включает комплексную обработку ошибок:
* Повторная попытка отправки при сетевых сбоях
* Экранирование HTML-символов
* Логирование ошибок отправки
* Резервные механизмы уведомлений

## Требования:

* Apache Airflow ≥ 2.0
* Python ≥ 3.8
* Библиотека requests

## Безопасность:

* Токены хранятся в Airflow Variables, а не в коде.
* HTML-экранирование предотвращает инъекции.
* Валидация входных параметров.




