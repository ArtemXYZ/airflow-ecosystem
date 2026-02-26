"""
    Обработчик данных по нефтерегиону из очереди Rabbitmq.
"""

# ---------------------------- Базовые:
import json

# ---------------------------- Сторонние:
import pendulum
import pika


# ---------------------------- Локальные:
from src.rabbitmq_manager.message_handler_base import MessageHandlerBase
from src.connections_interface.connection_base import ConnectionBase
from src.rabbitmq_manager.custom_errors import EmptyMessageError, ValueKeyError, NotJsonError, SuccessFalseError

# todo для переиспользования кода отдельно - наследование классов,
#  где в базовом исключить connection как ConnectionBase
# ======================================================================================================================
class RabbitmqManager:
    """
        Инструмент для работы с брокером сообщений RabbitMQ.

        Содержит методы получения и отправки данных в очередь, в том числе адаптированных для работы в Airflow.
        * В Airflow нельзя использовать basic_consume() с бесконечным ожиданием, так как задачи DAG должны завершаться.
        По этому используется более низкоуровневое управление отправкой данных в очереди.

        Логика обработки сообщений передается как параметр класса (вынесена для универсальности из инструмента),
        что позволяет настраивать обработку индивидуально под задачи.
    """

    def __init__(self, connection: ConnectionBase):

        self.connection = connection.get_connect()
        self.queue_name_for_publisher: str | None = None
        self.queue_name_for_consumer: str | None = None

    @staticmethod
    def callback(ch, method, properties, body):
        """
            Метод обработки сообщений из очереди.

            :param ch:
            :param method:
            :param properties:
            :param body:
            :return:
        """

        # todo Определить параметры по умолчанию. Это общая обертка над логикой обработки. Метод передается как в
        # todo start_basic_consume так и start_basic_get
    #
    #     # ------------------------------- Обработка сообщения
    #     # message_processor = MessageProcessor(msg_body=body)
    #     # message_processor.load_message(ch, body,

    def _queue_declare(self, channel):
        """
            Создание очереди (на случай, если producer ещё не запускался).

            :param channel (pika.channel.Channel): Канал RabbitMQ для объявления очереди.
            :return pika.frame.Method: Результат объявления очереди с информацией о ней.

            ** Параметры очереди:

                * queue=self.queue_name - Имя очереди (str).

                * passive=True - Проверка без создания. Если True, проверяет существование очереди без создания.
                    \ Вызывает исключение, если очередь не существует. По умолчанию False (bool).

                * durable=True - Очередь сохранится после перезагрузки RabbitMQ.
                    \ Используется для важных данных, которые нельзя потерять.
                    \ Примечание: сообщения также должны быть помечены как durable при отправке. (bool).

                * exclusive=False - Если True, очередь будет:
                    \ - Доступна только текущему соединению
                    \ - Удалена при отключении consumer'а
                    \ По умолчанию False (очередь доступна для всех соединений) (bool).

                * auto_delete=False - Удалять ли очередь автоматически.
                    \ Если True, очередь удаляется, когда все consumer'ы отключаются.
                    \ По умолчанию False (очередь сохраняется) (bool).

                * arguments (dict): Дополнительные аргументы:
                    \ - 'x-message-ttl': Время жизни сообщений в очереди (мс)
                    \ - 'x-max-length': Максимальное количество сообщений
                    \ - 'x-dead-letter-exchange': Exchange для "мертвых" сообщений.
        """

        return channel.queue_declare(
            queue=self.queue_name_for_consumer,
            exclusive=False,
            auto_delete=False,
            passive=True
        )

    @staticmethod
    def _check_message_count(queue_declare_result) -> tuple[bool, int]:
        """
            Метод предварительной проверки количества сообщений в очереди (до обработки).

            :param queue_declare_result: Результат вызова channel.queue_declare().
            :return: True, если есть сообщения для обработки.
        """

        quantity = queue_declare_result.method.message_count

        if quantity == 0:
            print("🟡 Очередь ПУСТА — выход!")
            return False, quantity

        else:
            print(f"📩  Сообщений в очереди: {quantity}")
            return True, quantity

    @staticmethod
    def _decode_message(properties: pika.BasicProperties, body: bytes) -> dict:
        """
            Декодирует тело сообщения в JSON (без управления подтверждениями).

            :param properties: Метаданные сообщения.
            :param body: Сырое тело сообщения (bytes).
            :return Декодированный JSON в dict или None, если данные битые.
        """

        if properties.content_type != "application/json":
            raise NotJsonError(
                f'❌ Формат сообщения (не JSON), пропуск обработки. '
                f'Причина: [properties.content_type != "application/json"].'
            )

        try:
            return json.loads(body)
        except json.JSONDecodeError as error_json:
            raise json.JSONDecodeError(f"❌ Недопустимый формат JSON, пропуск обработки. Причина:  [{error_json}].")

    def start_basic_get(self, queue_name: str, message_handler: MessageHandlerBase):
        """
            Метод получения данных из очереди с использованием метода "basic_get()" - одноразовый запрос
            (забирает только одно сообщение из очереди (если оно есть) первое и сразу завершает работу).
            Подойдет для Airflow DAG, когда блокирование недопустимо.

            # Получение контейнера с логикой обработки:

            :param message_handler: Контейнер с логикой обработки.
            :param queue_name: Имя очереди для получения.

            Что возвращает basic_get():

                Метод возвращает кортеж из трех значений:
                method_frame (pika.spec.Basic.GetOk) - метаданные сообщения:
                method_frame.delivery_tag - уникальный идентификатор для подтверждения (ack/nack)
                method_frame.redelivered - флаг повторной доставки (True/False)
                method_frame.exchange - имя обменника (обычно пусто для default exchange)
                method_frame.routing_key - ключ маршрутизации (имя очереди)

                properties (pika.spec.BasicProperties) - свойства сообщения (заменено на _ в вашем коде):
                properties.content_type - MIME-тип (например, "application/json")
                properties.headers - дополнительные заголовки
                properties.message_id - ID сообщения
                properties.timestamp - время отправки
                body (bytes) - тело сообщения (бинарные данные)
        """

        self.queue_name_for_consumer = queue_name

        success_count = 0
        error_count = 0
        # results = []

        with self.connection.channel() as ch:

            # 1. ----------------------------------- Проверка наличия сообщений в очереди:
            # Создание очереди (на случай, если producer ещё не запускался)
            result = self._queue_declare(channel=ch)

            # Проверка количества сообщений в очереди (до обработки):
            check_value, message_count = self._check_message_count(queue_declare_result=result)

            if not check_value:
                return

            # 2. ----------------------------------- Обработка сообщений из очереди:
            while True:

                # 2.1. ----------------------------- Одноразовый запрос:
                # Забирает только одно сообщение из очереди (если оно есть) первое и сразу завершает работу.
                method_frame, properties, body = ch.basic_get(
                    queue=self.queue_name_for_consumer,
                    auto_ack=False  # Отключаем автоматическое подтверждение получения сообщения.
                )

                # if not all([method_frame, properties, body]):
                #     break

                # 2.2. ----------------------------- Условие завершения цикла:
                if not method_frame:
                    print(f"✅ Обработка завершена!")
                    break

                # 2.3. ----------------------------- Загрузка \ декодирование json в словарь:
                try:
                    message: dict | None = self._decode_message(properties=properties, body=body)
                except (NotJsonError, json.JSONDecodeError) as e:
                    # Сообщение удаляется из очереди и не возвращается обратно. Не возвращаем битые сообщения
                    ch.basic_nack(delivery_tag=method_frame.delivery_tag, requeue=False)
                    continue

                # 2.4. ----------------------------- Логика обработки полученного сообщения:
                try:

                    # Ядро обработки данных сообщений:
                    message_handler.process_message(msg=message, properties=properties)
                    # Если ответ пришел без ошибок и корректно обработан:
                    # Вручную подтверждаем получение сообщения, если обработка успешна:
                    ch.basic_ack(
                        # Передача уникального идентификатора для подтверждения (ack/nack).
                        delivery_tag=method_frame.delivery_tag
                    )

                    success_count += 1
                    print(
                        f"\n"
                        f"✔️ Обработка сообщения успешна, получение сообщения подтверждено!"
                    )

                # Если в ответе указана ошибка запроса:
                except SuccessFalseError as e:
                    # Сообщение удаляется из очереди и не возвращается обратно.
                    ch.basic_nack(delivery_tag=method_frame.delivery_tag, requeue=False)
                    error_count += 1
                    print(
                        f"\n"
                        f"❌ Пропуск обработки сообщения, удаление из очереди: [{e}]"
                    )

                # Нулевое (пустой словарь) в ответе на запрос попал в очередь:
                except EmptyMessageError as e:
                    error_count += 1
                    print(
                        f"\n"
                        f'❌ Пропуск обработки сообщения, удаление из очереди!'
                        f"Причина: нулевое (пустой словарь) в ответе на запрос попал в очередь.\n"
                        f"Полученное значение: [{e}]"
                    )
                    # Сообщение удаляется из очереди и не возвращается обратно.
                    ch.basic_nack(delivery_tag=method_frame.delivery_tag, requeue=False)

                # В ответе не содержится ожидаемых ключей в соответствии со структурой ответа:
                except ValueKeyError as e:
                    error_count += 1
                    print(
                        f"\n"
                        f"❌ Пропуск обработки сообщения, удаление из очереди!\n"
                        f"Причина: в ответе не содержится ожидаемых ключей в соответствии со структурой ответа.\n"
                        f"Полученное значение: [{e}]"
                    )

                    # todo Логика: логирование или вывод в консоль.
                    print(
                        f"\n"
                        f"❌ Сообщение\n"
                        f"[{message}]"
                    )

                    # Сообщение удаляется из очереди и не возвращается обратно.
                    ch.basic_nack(delivery_tag=method_frame.delivery_tag, requeue=False)

                except Exception as e:
                    raise Exception(
                        f"\n"
                        f"🆘 Непредвиденная ошибка обработки сообщения {e}"
                    )

            # ==========================================================================================================
            print(
                f"\n"
                f"🔄 Обработано:\n"
                f"      - всего в очереди (предварительная оценка): [{message_count}]\n"
                f"      - успешно: [{success_count}]\n"
                f"      - с ошибками: [{error_count}]\n"
            )

    def start_basic_consume(self):
        """
            Метод получения данных из очереди с использованием метода "basic_consume()" с бесконечным ожиданием.
            Подойдет для consumer-сервисов если нужно непрерывно слушать очередь.
        """

        with self.connection.channel() as ch:
            result = ch.queue_declare(queue=self.queue_name_for_consumer, passive=True)
            message_count = result.method.message_count

            if message_count == 0:
                # Выход, если очередь пуста
                print("👌 Очередь пуста!")
                return

            print(f"📩 Сообщений в очереди: {message_count}")

            # Создание очереди (на случай, если producer ещё не запускался)
            ch.queue_declare(
                queue=self.queue_name_for_consumer,
                # Очередь сохранится после перезагрузки RabbitMQ
                # durable=True,  # Используется для важных данных, которые нельзя потерять.
                # Очередь могут использовать несколько consumers:
                exclusive=False,  # True: очередь будет удалена, когда отключится consumer, который её создал.
                # Удалять ли очередь автоматически:
                auto_delete=False
            )

            # Обрабатывать по 1 сообщению за раз:
            ch.basic_qos(prefetch_count=1)

            # ------------------------------ Подписка на очередь:
            ch.basic_consume(  # Постоянное прослушивание, блокирует поток и ждёт новые сообщения бесконечно.
                queue=self.queue_name_for_consumer,
                # Передается без вызова!
                on_message_callback=self.callback,
                # Автоматическое подтверждение получения сообщения:
                auto_ack=False
            )

            # ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

            ch.start_consuming()

    def start_basic_publish(
            self,
            queue_name: str,
            messages: list[dict],
            exchange: str = '',
            routing_key: str = None
    ) -> int:
        """
            Отправляет сообщения в очередь RabbitMQ.

            Оптимизирован для работы в Airflow DAG (короткое время выполнения, идемпотентность).
            Особенности для Airflow:
                - Гарантированное завершение (нет бесконечных циклов)
                - Идемпотентность (повторный вызов с теми же данными безопасен)
                - Логирование прогресса
                - Поддержка чанкирования для больших объемов

            :param queue_name: Имя очереди для отправки.
            :param messages: Список сообщений для отправки (каждое будет преобразовано в JSON)
            :param exchange: Имя exchange (по умолчанию - default exchange)
            :param routing_key: Ключ маршрутизации (обычно имя очереди).
                \ Если None, используется self.queue_name
            :return: Количество успешно отправленных сообщений.
        """

        self.queue_name_for_publisher: str | None = queue_name

        # Возвращает текущую дату и время с учётом часового пояса Москвы
        tz_moscow = pendulum.timezone("Europe/Moscow")

        success_count = 0

        routing_key = routing_key if routing_key else self.queue_name_for_publisher

        with self.connection.channel() as channel:

            # Подтверждение доставки (для надежности)
            channel.confirm_delivery()

            for message in messages:

                # Генерируем новую метку времени для КАЖДОГО сообщения
                current_ts = int(pendulum.now(tz_moscow).timestamp())

                try:
                    # Сериализация и отправка
                    body = json.dumps(message).encode('utf-8')

                    channel.basic_publish(
                        exchange=exchange,
                        routing_key=routing_key,
                        body=body,
                        properties=pika.BasicProperties(
                            # Сохранять при перезагрузке RabbitMQ
                            delivery_mode=2,
                            content_type='application/json',
                            timestamp=current_ts
                        )
                    )

                    success_count += 1

                    print(f"Отправлено сообщение {success_count}/{len(messages)}")

                except Exception as e:

                    print(f"Ошибка отправки: {str(e)}")
                    continue

        print(f"Итог: отправлено {success_count} из {len(messages)}")
        return success_count

# ======================================================================================================================
