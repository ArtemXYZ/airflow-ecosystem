"""
    Моки базовых классов Airflow. Требуются при работе вне среды Airflow.
    В Airflow импорты моков необходимо отключить:
"""


# -------------------------------- Стандартные модули
# -------------------------------- Сторонние библиотеки
# -------------------------------- Локальные модули
# ======================================================================================================================
class HttpHook:
    pass


class Connection:
    """
        Заглушка класса Airflow для тестов на локальной машине.
    """
    pass


class DagBag:
    """
        Заглушка класса Airflow для тестов на локальной машине.
    """

    def __init__(self):
        self.dags = None


class AirflowFailException:
    """
        Заглушка класса Airflow для тестов на локальной машине.
    """
    pass


class ConfigMock:
    """
        Mock-класс для эмуляции объекта Connection из Airflow.
        Позволяет использовать единый интерфейс как с реальным Connection,
        так и с локальным конфигом в виде словаря или объекта.
    """

    def __init__(
            self,
            host: str,
            port: int,
            login: str,
            password: str,
            extra: dict,
            timeout: int = None
    ):
        self.host = host
        self.port = port
        self.login = login
        self.password = password
        self.extra = extra  # json.dumps(extra) if extra else None
        self.timeout = timeout

    def __repr__(self):
        return f"<ConfigMock host={self.host} port={self.port} login={self.login}>"

    def __str__(self):
        return f"host={self.host}, port={self.port}, login={self.login}, extra={self.extra}"
