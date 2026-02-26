"""
    Модуль рассылки ошибок из Airflow.
"""

# -------------------------------- Стандартные модули
import html
from airflow.providers.http.hooks.http import HttpHook
from airflow.exceptions import AirflowException
from airflow.models import Variable
from airflow.utils.context import Context

# from typing import Union, Any, Type


# -------------------------------- Сторонние библиотеки
# -------------------------------- Локальные модули
from src.validators.validator import Validator
from src.airflow.airflow_variables import AirflowVariablesExtractor


# ======================================================================================================================
class ContextExtractor:
    """
        Предназначен для обработки контекста в различных сценариях событий: повторная попытка, ошибка выполнения,
        успешное выполнение.

        Базовые поля (например, dag, task, execution_date) есть всегда в любом callback'е.
        Специфичные поля появляются только при определенных событиях:

            * on_success_callback	    duration	            Только при успешном завершении задачи

            * on_retry_callback	        reason,
                                        next_retry_datetime	    Только при повторной попытке (retry)

            * on_failure_callback	    exception,
                                        exception_str	        Только при ошибке (fail)



        * Структура контекста в виде словаря:

            * Верхний уровень:
                {
                  "dag": "<DAG: example_dag>",
                  "task": "<Task(PythonOperator): my_task>",
                  "task_instance": "<TaskInstance: example_dag.my_task [success]>",
                  "execution_date": "2025-04-10T12:00:00+00:00",
                  "ts": "2025-04-10T12:00:00+00:00",
                  "params": {},  # Параметры, переданные в DAG
                  "conf": "<airflow.configuration.AirflowConfig object>",
                  "run_id": "manual__2025-04-10T12:00:00",
                  # ------------------------- Опционально:
                  ! "duration": 12.345,
                  ! "exception": "ValueError('Test error')",
                  ! "reason": "Task failed but retrying"
                }

            * Вложенные:
                {
                    'task_instance': {
                        'dag_id': 'my_dag',
                        'task_id': 'my_task',
                        'try_number': 1,                   # Номер попытки (1 для первого запуска)
                        'max_tries': 3,                    # Максимальное число попыток
                        'log_url': 'http://...',           # Ссылка на логи
                        'hostname': 'worker-1',            # Где выполнялась задача
                        'start_date': datetime(2025,4,10,12,0,0),
                        'end_date': datetime(2025,4,10,12,0,12),
                        'state': 'success' | 'failed'      # Текущий статус
                    }
                }


        * Основные ключи контекста (доступные в большинстве callback-функций):

        Ключ	        Тип данных	    Описание	                        Пример значения
        dag	            DAG	Объект      текущего DAG	                    <DAG: example_dag>
        task	        Operator	    Объект текущей задачи	            <Task(PythonOperator): my_task>
        task_instance	TaskInstance	Информация о выполнении задачи	    <TaskInstance: example_dag.my_task \
                                                                                [success]>
        execution_date	datetime	    Время запланированного выполнения	2025-04-10T12:00:00+00:00
        ts	            str	            Таймстамп выполнения (строка)	    "2025-04-10T12:00:00+00:00"
        dag_run	        DagRun	        Информация о запуске DAG	        <DagRun example_dag \
                                                                                 @ 2025-04-10 12:00:00+00:00>
        params	        dict	        Параметры, переданные в DAG     	{"param1": "value1"}
        conf	        dict	        Конфигурация Airflow
                                        (через airflow.cfg)	                {"core": {"parallelism": "32"}}

        from airflow.utils.context import Context
    """

    def __init__(self, context, ):
        self._valid = Validator()
        self._valid.validator(context, Context)
        self.context = context

    def _determine_status(self) -> str | str or None:
        """
            Определитель статуса.

            🔹 Полная таблица статусов задачи
                Airflow использует следующие ключевые состояния (state):

                Статус (state)	Описание	Когда встречается?

                success	        Задача успешно выполнена	    В on_success_callback
                failed	        Задача завершилась ошибкой	    В on_failure_callback
                up_for_retry	Задача готова к повтору	        В on_retry_callback
                skipped	        Задача пропущена	            При ручном пропуске
                upstream_failed	Провалились upstream-задачи	    При зависимостях
        """

        # Здесь Airflow может пытаться создать log_url
        # ti = self.context['task_instance']

        task_instance = self.context.get('task_instance', None)
        if task_instance is None:
            raise KeyError(f'Ошибка получения значения "task_instance" по ключу из callback Airflow!')

        # Берём состояние без лишних атрибутов
        state = getattr(task_instance, 'state', None)

        if state == 'success':
            return "success", None

        elif state == 'up_for_retry':
            reason = self.context.get('reason', 'Запрошена повторная попытка')
            return "retry", reason

        elif state == 'failed':
            error = str(self.context.get('exception', 'Неизвестная ошибка'))
            return "failed", error

        else:
            # Неизвестный статус
            return "unknown", state

    @property
    def _base_info_in_context(self) -> str:
        """
            Извлекает базовые данные (общие для любого контекста, ошибки или удачного выполнения).
        """

        # Базовые параметры:
        dag_id = self.context['dag'].dag_id
        task_id = self.context['task'].task_id
        execution_date = self.context['execution_date'].strftime('%Y-%m-%d %H:%M:%S')

        # Формируем сообщение
        return (
            f"▪️ <b>DAG_ID:</b> `{dag_id}`\n"
            f"▪️ <b>TASK_ID:</b> `{task_id}`\n"  # Задача
            f"▪️ <b>Время выполнения:</b> `{execution_date}`\n"
            # f"▪️ *Попытка №:* {try_number}\n"
            # f"▪️ *Логи:* [Открыть]({context['task_instance'].log_url})"
        )

    def error_message_maker(self, custom_error_message: str | None = None, ):
        """
            Формирователь сообщения об ошибке на основе содержащихся в контексте данных.
        """

        # Валидация аргументов:
        self._valid.validator(custom_error_message, str | None)

        # Извлекаем статус:
        status, details = self._determine_status()  # self.context

        # todo !
        # 🔹 Экранируем HTML-спецсимволы (<, >, & и др.)
        html_escaped_details = html.escape(details)

        # Проверяем, что контекст содержит данные об ошибке:
        if status == 'failed':

            error_message = (
                f'<b>❌ Ошибка выполнения!</b>\n\n'
                f'{self._base_info_in_context}\n\n'
                # Добавляем доп. информацию
                f'<b>Состав ошибки:</b> {html_escaped_details}\n'
            )

            return error_message if custom_error_message is None else custom_error_message

        else:
            raise TypeError(f'Ошибка выбора метода, область применения только для контекста с ошибками.')

    def retry_message_maker(self, custom_retry_message: str | None = None, ):
        """
            Формирователь сообщения о повторной попытке на основе содержащихся в контексте данных.
        """

        # Валидация аргументов:
        self._valid.validator(custom_retry_message, str | None)

        # Извлекаем статус:
        status, details = self._determine_status()  # self.context

        # Проверяем, что контекст содержит данные о повторе:
        if status == 'retry':

            next_retry = self.context['task_instance'].next_retry_datetime
            retry_next = next_retry.strftime('%Y-%m-%d %H:%M:%S')

            retry_message = (
                f'⚠️🔄 <b>Повторная попытка выполнения!</b>\n\n'
                f'{self._base_info_in_context}\n\n'

                # Добавляем доп. информацию
                f'<b>Следующая попытка:</b> {retry_next}\n'
                f'<b>Состав ошибки:</b> {details}\n'
            )

            return retry_message if custom_retry_message is None else custom_retry_message

        else:
            raise TypeError(f'Ошибка выбора метода, область применения только для контекста с повтором попыток.')

    def success_message_maker(self, custom_success_message: str | None = None, ):
        """
            Формирователь сообщения об удачном выполнении на основе содержащихся в контексте данных.
        """

        # Валидация аргументов:
        self._valid.validator(custom_success_message, str | None)

        # Извлекаем статус:
        status, details = self._determine_status()  # self.context

        # Проверяем, что контекст содержит данные о повторе:
        if status == 'success':

            duration = self.context['task_instance'].duration

            success_message = (
                f'✅ <b>Успешное выполнение!</b>\n\n'
                f'{self._base_info_in_context}\n\n'
                # Добавляем доп. информацию
                f'<b>Длительность:</b> {round(duration, 2)} сек.'
            )

            return success_message if custom_success_message is None else custom_success_message

        else:
            raise TypeError(f'Ошибка выбора метода, область применения только для контекста с "удачей".')


class ErrorSendler:
    """
        Менеджер сообщений об ошибках (через python-telegram-bot в Airflow).
        Предполагается логика рассылки: по умолчанию на админа, если требуется персонализировать рассылку - передаем
        список id или id группы.
    """

    def __init__(
            self,
            context,
            tg_id_env_name_list: list[str] = None,
            token_env_name: str = "BOT_TOKEN",
            # tg_id_admin_env_name: str = "ADMIN_TG_ID",
            default_group_env_name: str = "DAG_INFO"
    ):
        # Валидация:
        self._valid = Validator()
        self._valid.validator(context, Context)
        self._valid.validator(tg_id_env_name_list, list | None)

        # Инициализация аргументов:
        self.context = context
        self.context_extractor = ContextExtractor(context)

        # Инициализация аргументов связанных с ботом:
        self.token_env_name = token_env_name
        self._bot_token = AirflowVariablesExtractor(variable_name=self.token_env_name).get_value()

        # self.tg_id_admin_env_name = tg_id_admin_env_name
        self.default_group_env_name = default_group_env_name

        # Если нет переданного списка - айди основной группы оповещения \
        # или админа (если вдруг не будет переменной для группы).
        self.tg_id_env_name_list: list = tg_id_env_name_list if tg_id_env_name_list else [self.default_group_env_name]

        # Извлеченные tg_id в соответствии со значением self.tg_id_env_name_list:
        self._tg_id_list: list = self._extract_tg_ids_from_env_variables_list()

    def _extract_tg_ids_from_env_variables_list(self) -> list[int]:
        """
            Извлекаем список id по имени переменной из переменных окружения.
        """

        return [
            AirflowVariablesExtractor(
                variable_name=env_variable
            ).get_value() for env_variable in self.tg_id_env_name_list
        ]

    # def _get_id_tg_group_or_tg_id_admin(self):
    #     """
    #         Извлечение id телеграмм группы (tg_id админа) из Airflow Variables.
    #
    #         * Логика:
    #             Если нет переданного списка - айди основной группы оповещения или админа
    #             (если вдруг не будет переменной для группы).
    #     """
    #
    #     Variable.get("DAG_INFO", default_var="ADMIN_TG_ID")
    #
    #     try:
    #         return AirflowVariablesExtractor(variable_name=self.default_group_env_name).get_value()
    #     except NoFoundAirflowVariablesError:
    #         return AirflowVariablesExtractor(variable_name=self.tg_id_admin_env_name).get_value()

    def send_message_core(self, chat_id, message_text=None):
        """
            Отправка сообщения в Telegram через HttpHook.
        """

        # chat_id = self._id_tg_group_or_tg_id_admin if chat_id is None else chat_id
        message_text = 'Тест отправки сообщения.' if message_text is None else message_text

        # 🔹 Экранируем HTML-спецсимволы (<, >, & и др.)
        # escaped_message = html.escape(message_text)

        hook = HttpHook(method="POST", http_conn_id="telegram_conn")

        try:

            response = hook.run(
                endpoint=f"bot{self._bot_token}/sendMessage",
                json={
                    "chat_id": chat_id,
                    "text": str(message_text),
                    "parse_mode": "HTML"  # Markdown - вызывает ошибки на скобки в тексте!
                },
                headers={"Content-Type": "application/json"}
            )

            if response.status_code != 200:
                raise Exception(f"Telegram API error: {response.text},  status_code: {response.status_code}")
            print("🟢 Сообщение отправлено!")

        except Exception as e:

            print(f"🔴 Ошибка отправки сообщения в Telegram, для chat_id {chat_id}: {str(e)}")
            hook.run(
                endpoint=f"bot{self.bot_token}/sendMessage",
                json={
                    "chat_id": chat_id,
                    # Убираем состав ошибки из повторного оповещения о поломке в отправщике, \
                    # т.к. это может являться самой проблемой (HTML-спецсимволы (<, >, & и др.))
                    "text": f'🔴 Ошибка отправки сообщения в Telegram, для chat_id [{chat_id}]',
                    "parse_mode": "HTML"
                },
                headers={"Content-Type": "application/json"}
            )

    def send_message(self, message_mockup: str | None = None) -> None:
        """
            Рассылка сообщений ботом.
        """

        # Рассылка по переданным id:
        for tg_id in self._tg_id_list:
            self.send_message_core(
                chat_id=tg_id,
                message_text=message_mockup,  # self._message_mockup(self.context)
            )

    def send_error(self, custom_message: str | None = None):
        """
            Метод отправки ошибки.
        """

        # Готовим информацию о контексте:
        message = self.context_extractor.error_message_maker(custom_error_message=custom_message)

        return self.send_message(message_mockup=message)

    def send_success(self, custom_message: str | None = None):
        """
            Метод отправки информации об успешном выполнении.
        """

        # Готовим информацию о контексте:
        message = self.context_extractor.success_message_maker(custom_success_message=custom_message)

        return self.send_message(message_mockup=message)

    def send_retry(self, custom_message: str | None = None):
        """
            Метод отправки информации о повторных попытках.
        """

        # Готовим информацию о контексте:
        message = self.context_extractor.retry_message_maker(custom_retry_message=custom_message)

        return self.send_message(message_mockup=message)


# ================================== *** Инициализация методов отправки *** ============================================


def send_error(context):
    """
        Функция отправки сообщений об ошибке.
    """

    return ErrorSendler(context=context, tg_id_env_name_list=['ID_CDU_MAILING_KC', 'DAG_INFO']).send_error()


def send_success(context):
    """
        Функция отправки сообщений об успешной отработки дага.
    """

    return ErrorSendler(context=context).send_success()


def send_retry(context):
    """
        Функция отправки сообщений о повторной попытке.
    """

    return ErrorSendler(context=context).send_retry()


# -------------- Частные случаи (персонализированные оповещения):
def success_send_admin_test(context):
    """
        Функция отправки сообщений об успешной отработки дага для админа (для тестов).
    """

    # Получаем токен из переменной окружения в Airflow.
    return ErrorSendler(context=context, tg_id_env_name_list=["ADMIN_TG_ID", ]).send_success()


def send_error_admin(context):
    """
        Функция отправки сообщений об ошибке админу в телеграм.
    """

    # Получаем токен из переменной окружения в Airflow.
    return ErrorSendler(context=context, tg_id_env_name_list=["ADMIN_TG_ID", ]).send_error()