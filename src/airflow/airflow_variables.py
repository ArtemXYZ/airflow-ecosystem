"""
    Модуль для работы с переменными окружения в Airflow.
"""

from airflow.models import Variable
from airflow.exceptions import AirflowException


# ======================================================================================================================
class NoFoundAirflowVariablesError(AirflowException):
    """
        Не удалось найти переменную окружения в Airflow.
    """
    pass


class AirflowVariablesExtractor:
    """
        Получаем значение переменной окружения в Airflow.
    """

    def __init__(self, variable_name: str):
        self.variable_name = variable_name

    def get_value(self):
        """
            Получаем токен из переменной окружения в Airflow.
        """

        try:
            variable_value = Variable.get(self.variable_name)  # , default_var=
        except KeyError:
            raise NoFoundAirflowVariablesError(f"Переменная {self.variable_name} не найдена в Airflow Variables!")

        return variable_value
