"""
    Шаблон запросов к таблице planer.received_forms.
"""


# ======================================================================================================================
class ReceivedFormsQuery:
    """
        Шаблон запросов к таблице planer.received_forms.
    """

    SCHEMA = 'planer'
    TABLE = 'received_forms'

    COMPANY_ID = 'company_id'  # 'запрос в okpo'
    MAIN_DATA_LIST_ID = 'main_data_list_id'  # 5 const Для ННП.
    REPORTED = 'reported'  # Дата (время) отчета МСК. self.now_date_time_tz
    IS_CORRECT = 'iscorrect'  # True
    ERROR = 'error'  # None
    COMPANY_NAME = 'company_name'
    LOADED = 'loaded'  # self.now_date_time_tz  # Время загрузки в "received_form".
    RECEIVED = 'received'  # self.now_date_time_tz  # Время загрузки в МИНИО.
    FILE_NAME = 'file_name'
    USE = 'use'  # True  # По умолчанию в бд.
    SHEET_NAME = 'sheet_name'  # None
    MAIL_DATE = 'mail_date'  # None  # Время получения mail (опционально).

    SQL_GET_NEW_RECEIVED_FORMS_ID = """INSERT INTO planer._seq_received_forms(id) VALUES (default) returning id"""

    SQL_INSERT_RFORMS = f"""
        INSERT INTO {SCHEMA}.{TABLE}
            (         
                id,  
                {COMPANY_ID},
                {MAIN_DATA_LIST_ID},
                {REPORTED},
                {IS_CORRECT},
                {ERROR},
                {COMPANY_NAME},
                {LOADED},
                {RECEIVED},
                {FILE_NAME},
                {USE}
            )
            VALUES 
            (
                :id,
                :company_id,
                :main_data_list_id,
                :reported,
                :is_correct,
                :error,
                :company_name,
                :loaded,
                :received,
                :file_name, 
                :use
            )
--             RETURNING id;
    """

    SQL_GET_FILE_NAME_FROM_RECEIVED_FORMS = f"""
        SELECT 
            dr.{FILE_NAME} 
        FROM
            {SCHEMA}.{TABLE} AS dr
        WHERE 
            {MAIN_DATA_LIST_ID}=:main_data_list_id
    """

    SQL_GET_FILE_NAMES_FROM_RECEIVED_FORMS_BY_MULTI_MAIN_DATA_LIST_ID = f"""
        SELECT 
            dr.{FILE_NAME} 
        FROM
            {SCHEMA}.{TABLE} AS dr
        WHERE 
            {MAIN_DATA_LIST_ID} = ANY(:main_data_list_id)
"""

