## Модуль для красивого вывода в консоль (Beauty Printer)

Набор инструментов для форматированного и цветного вывода информации в консоль, 
включая окрашивание текста, структурированный вывод Python-объектов и условное форматирование.

### Структура проекта:

    src/beauty_printer/
    ├── color_patterns.py      # Цветовые шаблоны на основе Colorama
    ├── color_printer.py       # Инструменты условного окрашивания текста
    └── structure_printer.py   # Красивый вывод Python-структур

### Модули:

### 1. `color_patterns.py`

        Инструмент аккумулирует в себе различные паттерны окраски текста, 
        уже включает готовые решения и необходимые настройки для удобного использования.


#### **`class ColorPrintPatterns`:**

**Особенности:**
* Автоматическая инициализация Colorama с autoreset=True
* Предопределенные цветовые константы
* Готовые стили для различных типов сообщений

**Доступные цвета текста:**

* Основные: `RED`, `GREEN`, `YELLOW`, `BLUE`, `BLACK`
* Светлые: `LIGHTRED`, `LIGHTGREEN`, `LIGHTYELLOW`, `LIGHTBLUE`, `LIGHTBLACK`, `LIGHTCYAN`
* Фоны: `BACK_BLACK`, `BACK_RED`, `BACK_GREEN`, `BACK_YELLOW`, `BACK_BLUE`.
* Стили: `DIM_STYLE`, `BRIGHT_STYLE`

**Готовые стилевые наборы:**

* `ERROR_STYLE` - для ошибок (красный текст на светложелтом фоне)
* `WARNING_STYLE` - для предупреждений (желтый текст на темнокрасном фоне)

**Пример использования:**
```python
from src.beauty_printer.color_patterns import ColorPrintPatterns

print(ColorPrintPatterns.RED + "Важное сообщение")
print(ColorPrintPatterns.BACK_DARKRED + "Текст с фоном")
print(ColorPrintPatterns.ERROR_STYLE + "Сообщение об ошибке")
```

### 2. `color_printer.py`

        Инструмент для условного окрашивания текста на основе значений переменных.

#### **`class ColorPrinter`:**

Метод `coloring_text_by_params()`:

* Принимает переменную и словарь параметров формата {условие: цвет}.
* Возвращает окрашенную строку если условие совпадает со значением переменной.
* Полезен для логирования с цветовым кодированием статусов.

**Пример использования:**
```python
from src.beauty_printer.color_printer import ColorPrinter
from src.beauty_printer.color_patterns import ColorPrintPatterns

result = "success"
colored_text = ColorPrinter.coloring_text_by_params(
    colored_variable=result,
    params={
        "success": ColorPrintPatterns.GREEN,
        "error": ColorPrintPatterns.RED,
        "warning": ColorPrintPatterns.YELLOW
    }
)
print(colored_text)
```


### 3. `structure_printer.py`
        Инструмент для красивого форматированного вывода Python-структур (словари, списки, кортежи).

#### **`class PPrintInit`:**

    Обертка вокруг стандартного модуля pprint с предустановленными настройками.

**Настраиваемые параметры:**

* `indent` - отступ для вложенных структур (по умолчанию: 8).
* `width` - максимальная ширина строки (по умолчанию: 118).
* `compact` - компактный режим (по умолчанию: True).


**Пример использования:**
```python
from src.beauty_printer.structure_printer import PPrintInit

complex_dict = {
    "users": [
        {"id": 1, "name": "Alice", "roles": ["admin", "user"]},
        {"id": 2, "name": "Bob", "roles": ["user"]}
    ],
    "settings": {"theme": "dark", "notifications": True}
}

printer = PPrintInit(indent=4, width=100)
printer.params_print.pprint(complex_dict)
```

## Установка зависимостей:
```python
pip install colorama
```
## Преимущества использования:
* Улучшенная читаемость - цветовое кодирование важной информации.
* Структурированный вывод - удобное отображение сложных данных.
* Гибкая настройка - возможность кастомизации под конкретные нужды.
* Простота использования - готовые шаблоны и интуитивный интерфейс.
* Кроссплатформенность - работает на Windows, Linux и macOS.

## Рекомендации по использованию:
* Для логирования:

```python
from src.beauty_printer.color_patterns import ColorPrintPatterns

def log_info(message):
    print(ColorPrintPatterns.BLUE + f"[INFO] {message}")

def log_error(message):
    print(ColorPrintPatterns.ERROR_STYLE + f"[ERROR] {message}")

def log_success(message):
    print(ColorPrintPatterns.GREEN + f"[SUCCESS] {message}")
```

* Для отладки сложных структур:
```python
from src.beauty_printer.structure_printer import PPrintInit

debug_printer = PPrintInit(indent=2, width=80)

# Вывод с красивым форматированием
debug_printer.params_print.pprint(complex_data_structure)
```

* Для цветового кодирования статусов:
```python
from src.beauty_printer.color_printer import ColorPrinter
from src.beauty_printer.color_patterns import ColorPrintPatterns

status_colors = {
    "active": ColorPrintPatterns.GREEN,
    "inactive": ColorPrintPatterns.YELLOW,
    "error": ColorPrintPatterns.RED,
    "pending": ColorPrintPatterns.BLUE
}

for item in items:
    status = get_status(item)
    colored_status = ColorPrinter.coloring_text_by_params(status, status_colors)
    print(f"Item: {item} - Status: {colored_status}")
```

## Примечания:
* Модуль автоматически инициализирует Colorama, не требуется дополнительная настройка
* Для Windows Colorama автоматически преобразует ANSI-коды в native-вывод
* Рекомендуется использовать предопределенные стили для consistency кодовой базы
* Можно легко расширять, добавляя собственные цветовые схемы в color_patterns.py