"""
    Модуль содержит фейки классов Airflow для использования кода во вне.
    Фейк (Fake) — это более сложная замена реальной зависимости, которая частично имитирует ее поведение.
    В отличие от стаба (Stub), фейк может содержать простую реализацию логики.
"""

import os
from dotenv import find_dotenv, load_dotenv

from src.airflow.fakes.base_fake import BaseFake

# Загружаем переменную окружения
load_dotenv(find_dotenv())


# ======================================================================================================================
class Variable(BaseFake):
    """
        Fake Airflow класса Variable.
        Предназначен для совместимости при работе во вне Airflow.
    """

    def __init__(self):
        pass

    @staticmethod
    def get(variable_name: str, default_var=None):
        """
            Метод имитирует получение данных из переменной окружения в системе Airflow.
            :param default_var: Значение по умолчанию.
            :param variable_name: Имя переменной окружения для извлечения.
            :return: Данные из переменной окружения.
        """

        return os.environ.get(variable_name, default_var)


# todo перенеси в заглушки или избавиться путем реструктуризации торов!
class BaseHook(BaseFake):

    @staticmethod
    def get_connection(config_name: str = None):
        pass
