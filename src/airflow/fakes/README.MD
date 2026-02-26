# Airflow Fakes Library

## Описание

Библиотека `airflow_fakes` предоставляет фейковые (fake) реализации классов Airflow для использования кода вне среды Airflow. Это позволяет:

- Запускать Airflow-зависимый код локально
- Писать тесты без реального Airflow
- Мигрировать с Airflow на другие системы

## 🧩 Основные компоненты

### `BaseFake`

Базовый абстрактный класс, служащий маркером для всех фейковых реализаций. 
Выступает как идентификатор типа, а не как полноценный интерфейс.

```python
class BaseFake(ABC):
    """Базовый класс-маркер для всех фейковых реализаций"""
```


## `Variable`

Фейковая реализация Airflow Variable, которая:

* Получает значения из переменных окружения
* Поддерживает значения по умолчанию
* Автоматически загружает переменные из .env файла

```python
class Variable(BaseFake):
    @staticmethod 
    def get(variable_name: str, default_var=None):
        """Читает переменные из окружения (поддерживает .env)"""
```

## `AirflowException`

Фейковая реализация исключений Airflow с возможностью кастомизации сообщений.

```python
class AirflowException(Exception, BaseFake):
    def __init__(self, message="Фейковое исключение Airflow"):
        """Исключение-маркер для фейковых реализаций"""
```

## Диаграмма взаимодействия
```
classDiagram
    class BaseFake {
        <<ABC>>
    }
    
    class Variable {
        +get(variable_name: str, default_var=None)
    }
    
    class AirflowException {
        +__init__(message="Фейковое исключение Airflow")
    }
    
    BaseFake <|-- Variable
    BaseFake <|-- AirflowException
    Exception <|-- AirflowException
```

## Использование

1. Импортируйте нужные классы:

```python
from airflow_fakes import Variable, AirflowException
```

2. Используйте как обычные Airflow-компоненты:

```python
from airflow_fakes import Variable, AirflowException

# Чтение переменных
config = Variable.get("CONFIG_PATH", "default.json")

# Обработка ошибок
try:
    raise AirflowException("Тестовая ошибка")
except AirflowException as e:
    print(f"Ошибка: {e}")
```