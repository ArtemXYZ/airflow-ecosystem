"""
    Модуль содержит универсальные и другие на их основе функции запросов (core) к удаленным базам данных.
"""

# ---------------------------------- Импорт стандартных библиотек
from typing import Literal

# ---------------------------------- Импорт сторонних библиотек
from sqlalchemy.engine import Engine
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.sql.elements import TextClause

# -------------------------------- Локальные модули


# ----------------------------------------------------------------------------------------------------------------------
class SQLExecuter:
    """
        Обертка над SQLAlchemy для выполнения запросов на запись и чтение.
    """

    def __init__(self, engine: Engine):
        self.engine = engine

    @staticmethod
    def _validator(value: any, *check_type: type):
        """
            *** Private validation method (basic). ***

            It is intended for checking the correct transmission of arguments in accordance with the required data type.
            It is used as a nested method in other sections of the library code.

            * Description of the mechanics:

                According to the passed set of valid data types via the "*check_type" parameter,
                The "value" argument being checked is being reconciled based on the "isinstance()" method.
                If at least one of the data types matches, the passed argument "value" is returned,
                otherwise, a TypeError exception is thrown.

            ***

            * Example of a call:

                params = self._validator(_params, dict)

            ***

            :param value: The value to be checked.
            :param check_type: One or more data types allowed for the value.
            :return: Returns the passed original value if it matches one of the check_type types.
            :rtype: any_types, returns the type of the original data type of the argument being checked.
            :raises TypeError: If the value does not match any of the specified data types.
        """

        if not isinstance(value, check_type):
            raise TypeError(f'Invalid data type: "{type(value).__name__}", for the argument: "{value}".')

    def reader(
        self, 
        sql: str | TextClause,
        mode: Literal['tuple_list', 'list_str'] = 'tuple_list',
        **params: str | int | list
        ) -> list[tuple] | list[str]:
        """
           *** Private method of reading data in an SQL database. ***

            It is designed to execute SQL queries to read data with or without parameter substitution.
            It is used as a nested method in other sections of the library code.

            * Description of the mechanics:

                The method is based on the "SQLAlchemy" ("execute()") library. Optional parameter transmission,
                allows you to make a self._reader () is universal. Transmission mechanism via Multi params
                conn.execute (sql, multiparams) provides protection against SQL injection.
                If an error occurs when a request is made, a RuntimeError exception is thrown.
                with errors (SQLAlchemy Error).

            ***

            * Example of a call:

                result = self._reader(sql, placeholder_sales='sales')

            ***

            :param mode:
            :param sql:SQL query template.
            :param params: kwargs (key: placeholder name in the SQL template, value: required data).
            :return: Returns a list of tuples, example result: [(1, 'Alice'), (2, 'Bob'), (3, 'Charlie')] or [].
            :rtype: list[tuple].
            :raises RuntimeError: If (SQLAlchemyError).
        """

        _params = params or None
        engine: Engine = self.engine
        # mode = 'tuple_list' if not mode else mode

        try:

            if isinstance(sql, str):
                sql = text(sql)

            with engine.connect() as conn:
                with conn.begin():
                    if _params:
                        # 
                        self._validator(_params, dict)
                        _params: dict = _params
                        result = conn.execute(sql, _params)
                    else:
                        result = conn.execute(sql)
        except SQLAlchemyError as e:
            raise RuntimeError(f"🆘 Ошибка выполнения запроса: {e}")

        if mode == 'list_str':
            # Вернет список строк или пустой список:
            return [item for row in result.fetchall() for item in row]

        elif mode == 'tuple_list':
            # tuple_list = result.fetchall()  # Returns the Row object
            # Even if fetchall() returns an empty list, the generator will safely return [].
            return [tuple(row) for row in result.fetchall()]  # fetchall() returns [] if there is no data.

        else:
            raise ValueError(f"Ошибка выбора метода: {mode}, допустимо только 'tuple_list' и 'list_str'")

    def recorder(self, sql: str | TextClause, **params: None | str | int) -> None:
        """
            *** A private method for writing data to an SQL database. ***

            It is designed to execute SQL queries for writing data with or without parameter substitution.
            It is used as a nested method in other sections of the library code.

            * Description of the mechanics:

                The method is based on the "SQLAlchemy" ("execute()") library. Optional parameter transmission,
                allows you to make a self._recorder () is universal. Transmission mechanism via Multi params
                conn.execute (sql, multiparams) provides protection against SQL injection.
                If an error occurs when a request is made, a RuntimeError exception is thrown.
                with errors (SQLAlchemy Error).

            ***

            * Example of a call:

                self._recorder(sql, sales='This comment will be recorded in the metadata for the columns.')

            ***

            :param sql: SQL query template.
            :param params: kwargs (key: placeholder name in the SQL template, value: optional data).
            :return: None.
            :rtype: Note.
            :raises Runtime Error: is (SQLAlchemy Error).
        """

        _params = params or None
        engine: Engine = self.engine

        try:

            if isinstance(sql, str):
                sql = text(sql)

            with engine.connect() as conn:
                with conn.begin():

                    if _params:
                        # 
                        self._validator(_params, dict)
                        _params: dict = _params
                        conn.execute(sql, _params)
                    else:
                        conn.execute(sql)
        except SQLAlchemyError as e:
            raise RuntimeError(f"🆘 Ошибка выполнения запроса: {e}")

    def execute_raw_sql(self, sql: str | TextClause, **params: None | str | int) -> None:
        """
            Метод выполнения execute без коммитов или извлечения данных (просто запуск sql).

            :param sql: SQL query template.
            :param params: kwargs (key: placeholder name in the SQL template, value: optional data).
            :return: None.
            :rtype: Note.
            :raises Runtime Error: is (SQLAlchemy Error).
        """

        _params = params or None
        engine: Engine = self.engine

        try:

            if isinstance(sql, str):
                sql = text(sql)

            with engine.connect() as conn:
                
                if _params:

                    # 
                    self._validator(_params, dict)
                    _params: dict = _params
                    conn.execute(sql, _params)

                else:
                    conn.execute(sql)

        except SQLAlchemyError as e:
            raise RuntimeError(f"🆘 Ошибка выполнения запроса: {e}")

    def raw_execute_sql(self, sql: str | TextClause, conn=None, **params: None | str | int) -> list[tuple] | None:
        """
            Метод для выполнения SQL-запроса БЕЗ управления транзакцией и соединением
            (ответственность ложится на пользователя). Необходим для выполнения сложных составных конструкций запросов
            к нескольким таблицам со сложным сценарием обработки данных между ними. Предполагается группы таких
            запросов объединять в один контекстный менеджер управления транзакцией и соединением.

            * Для таких запросов необходимо будет:

                Явно создавать подключение и управлять им через engine.connect() и conn.close()
                - для закрытия соединения в ручную, если не используется контекстный менеджер (with).
                Аналогично и для транзакций. Или можно использовать декораторы для функции, объединяющей группу
                запросов через данный метод.

            :param sql: SQL-запрос (строка или TextClause).
            :param conn: Существующее соединение SQLAlchemy (если None, вызовет ошибку).
            :param params: Параметры для подстановки в запрос.
            :raises RuntimeError: Если возникает ошибка SQLAlchemy.
        """

        if conn is None:
            raise ValueError("❌ Соединение `conn` не передано ❗")

        try:
            if isinstance(sql, str):
                sql = text(sql)

            if params:
                self._validator(params, dict)
                result = conn.execution_options(hold=True).execute(sql, params)
            else:
                result = conn.execution_options(hold=True).execute(sql)

            # Если запрос не возвращает строк
            if not result.returns_rows:
                return None

            return [tuple(row) for row in result.fetchall()]
        
        except SQLAlchemyError as e:
            raise RuntimeError(f"🆘 Ошибка выполнения запроса: {e}")


# # Passing comment to write parameters is safe (SQLAlchemy methods).
# self._recorder(mutable_sql_variant, comment=comment_value)
