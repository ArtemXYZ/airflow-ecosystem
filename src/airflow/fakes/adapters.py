"""
    Адаптеры Airflow компонентов (классов, методов и др.) для совместимости при работе во вне системы.

    Если будет ошибка импорта методов или классов Airflow будет выполнена загрузка фейков со схожим функционалом
    для работы вне Airflow.
"""

# ---------------------------- Airflow базовые:
try:
    from airflow.models import Variable
    from airflow.exceptions import AirflowException
except ImportError:
    from src.airflow.fakes.fake_classes import Variable
    from src.airflow.fakes.fake_errors import AirflowException
    print('Неудачная попытка импорта компонентов Airflow - скрипт запущен вне "Airflow".')

# ---------------------------- Локальные:
from src.airflow.fakes.base_fake import BaseFake


# ======================================================================================================================
class AirflowAdapter:
    """
        Адаптер Airflow компонентов (классов, методов и др.) для совместимости при работе во вне системы.
    """

    def __init__(self):
        pass

    @staticmethod
    def check_instance_fake_class(instance_fake) -> bool:
        """
            Определение фейкового класса (Fake или нет).
            :param instance_fake: Класс для которого необходимо провести идентификацию принадлежности фейкового класса.
            :return: Если фейк - True.
        """

        return isinstance(instance_fake, BaseFake)

    def get_variable(self, name_variable: str):
        """
            Извлечение данных из Airflow Variables.

            * Логика:
                Если класс Variable относится к Airflow - отработает, если относится к фейкам
        """

        try:
            return Variable.get(name_variable)  # default_var="?"
        except KeyError:

            # Определяет с каким классом работаем (фейк или нет), выводит лог в зависимости от значения:
            text = 'Airflow Variables' if self.check_instance_fake_class(Variable) else 'переменных окружения'
            raise AirflowException(f'Переменная окружения {name_variable} не найдена в {text}')


def task(func):
    """
        Фейк (заглушка для декоратора task Airflow)
        :return: Исходную функцию.
    """
    return func
