"""
    Шаблон запросов к таблице planer.received_forms.
"""

# -------------------------------- Стандартные модули
from typing_extensions import Literal

# -------------------------------- Сторонние библиотеки
from sqlalchemy.engine import Engine
from sqlalchemy.engine.base import Connection

# -------------------------------- Локальные модули
from src.repositories.ds_progect.planer_schem.received_forms.sql import ReceivedFormsQuery
from src.sql_alchemy_tools.sql_executer import SQLExecuter
from src.sql_alchemy_tools.decorators import TransactionalMethod


# ======================================================================================================================
class ReceivedFormsTypicalQueries:
    """
        Класс содержит типовые запросы к базе данных, реализуя бизнес-логику, где в planer.received_forms
        осуществляется запись данных об обработанных входящих документах или об ошибках обработки.
    """

    def __init__(self, engine: Engine, main_data_list_id: int | list):

        self.engine = engine
        self.sql_executer = SQLExecuter(engine)
        self.received_forms_query = ReceivedFormsQuery
        self.main_data_list_id = main_data_list_id

    def get_sql_content(self) -> str:
        """
            Возвращает запрос в зависимости от типа данных main_data_list_id: int | list.
            :return: sql_content.
        """

        if isinstance(self.main_data_list_id, int):
            return self.received_forms_query.SQL_GET_FILE_NAME_FROM_RECEIVED_FORMS
        elif isinstance(self.main_data_list_id, list):
            return self.received_forms_query.SQL_GET_FILE_NAMES_FROM_RECEIVED_FORMS_BY_MULTI_MAIN_DATA_LIST_ID
        else:
            raise ValueError(
                f'Ошибка! Передан некорректный тип параметра: [{type(self.main_data_list_id)}], '
                f'значение: [{self.main_data_list_id}]'
            )

    def get_old_files_id_received_forms(
            self,
            mode: Literal['tuple_list', 'list_str'] = 'list_str'
    ) -> list[str] | list[tuple]:
        """
            Получаем имена "старых" файлов (уже существующих записей в бд о наличии этих файлов)
            по main_data_list_id из received_forms (идентификатор основного списка данных).

            :return: Список имен файлов.
        """

        return self.sql_executer.reader(
            sql=self.get_sql_content(),
            mode=mode,
            main_data_list_id=self.main_data_list_id
        )

    def insert_report_data_without_transaction(
            self,
            conn: Connection,
            **params
    ) -> int:
        """
            Осуществляет запись ошибок либо критических, либо по составу документа.
            Предназначен для обработки вставки данных с учетом отсутствия авто инкремента в таблице!
            Работает с @TransactionalMethod.

            * old name save_errors_in_received_forms

            :param conn: Подключение переданное из декоратора (при вызове метода conn не предается).
            :return: Выполнит insert запрос и вернет id строки.
        """

        # 1. ------------------------------------ -> занимается айди в big-serial:
        # todo: Поддерживается только из-за legacy кода без авто инкремента (необходимо переработать весь пласт кода
        #  что бы переделать таблицу в бд с авто инкрементом
        new_id_received_forms_tmp: list[tuple] = self.sql_executer.raw_execute_sql(
            sql=self.received_forms_query.SQL_GET_NEW_RECEIVED_FORMS_ID,
            conn=conn,
        )
        _id = new_id_received_forms_tmp[0][0]
        print('💬 new_id_received_forms_tmp', _id)
        params['id'] = _id
        # Айди формы (тип отчета):
        params['main_data_list_id'] = self.main_data_list_id

        # 2. ------------------------------------ -> запись в planer.received_forms
        self.sql_executer.raw_execute_sql(
            sql=self.received_forms_query.SQL_INSERT_RFORMS,
            conn=conn,
            **params
        )

        return _id

    @TransactionalMethod
    def insert_report_data_with_transaction(self, conn: Connection, **params) -> int:
        """
            Перегружаем метод в метод с оберткой в транзакцию.
            Это необходимо для того, что бы можно было переиспользовать "self._insert_report_data" совместно с другими
            методами (расширять), объединяя в транзакцию итог взаимодействия в других модулях.
            Так как "self._insert_report_data" - это распространенная бизнес логика, ее часто необходимо
            переиспользовать, однако, так же необходимо и независимое использование

            :param conn: Подключение переданное из декоратора (при вызове метода conn не предается).
            :return: Выполнит insert запрос и вернет id строки.
        """
        return self.insert_report_data_without_transaction(conn, **params)
