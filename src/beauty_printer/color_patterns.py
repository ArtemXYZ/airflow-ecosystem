"""
    Модуль содержит шаблоны для окраски текста на основе библиотеки (colorama).
"""

from colorama import Fore, Back, Style, init


# ======================================================================================================================
class ColorPrintPatterns:
    """
        Шаблоны для окраски текста на основе библиотеки (colorama).

        * В классе уже произведены все настройки:

            Проинициализирована colorama.
            Автоматический сброс: autoreset=True (Чтобы не писать RESET_ALL после каждой строки) - \
                print(Fore.RED + "Red text without manual reset").

        * Примеры вывода текста с цветом и стилем (colorama):

            print(Fore.RED + "This is red text" + Style.RESET_ALL)
            print(Fore.GREEN + "This is green text" + Style.RESET_ALL)
            print(Back.YELLOW + "Text with yellow background" + Style.RESET_ALL)
            print(Style.BRIGHT + "Bright text" + Style.RESET_ALL)
            print(Style.DIM + Fore.CYAN + "Dim cyan text" + Style.RESET_ALL)

            В colorama эффект Style.DIM применяется только к тексту, а не к фону.
            Это значит, что, если вы комбинируете Style.DIM с Fore.GREEN и Back.BLACK,
            DIM будет влиять только на цвет текста, а фон останется неизменным.

            print(ColorPrintPatterns.BACK_DARKRED + '> > Тест наполнения локальной базы данных:')
        
        ** Примечания:
        
            Для логирования `autoreset=True` не работает в модуле `logging`. 
            Необходимо явно задавать `RESET` в конце строки.
    """

    # Инициализация colorama
    init(autoreset=True)
    # c autoreset=True  - не нужно (только для print())
    RESET = Style.RESET_ALL 

    # Обычные цвета:
    RED = Fore.RED  # Используется для выделения важных или предупреждающих сообщений.
    GREEN = Fore.GREEN  # Часто используется для успешных операций или позитивных уведомлений.
    YELLOW = Fore.YELLOW  # Обычно применяется для предупреждений или информации, требующей внимания.
    BLUE = Fore.BLUE
    BLACK = Fore.BLACK
    WHITE = Fore.WHITE

    # Светлые версии:
    LIGHTRED = Fore.LIGHTRED_EX  # Мягкая версия красного, подходит для менее агрессивных предупреждений.
    LIGHTGREEN = Fore.LIGHTGREEN_EX  # Более мягкий и спокойный оттенок зеленого.
    LIGHTYELLOW = Fore.LIGHTYELLOW_EX  # Пастельный оттенок желтого, подходит для менее ярких предупреждений.
    LIGHTBLUE = Fore.LIGHTBLUE_EX
    LIGHTBLACK = Fore.LIGHTBLACK_EX
    LIGHTCYAN = Fore.LIGHTCYAN_EX
    LIGHTGREEN = Fore.LIGHTGREEN_EX

    # --------------------------------------------------- Фон ----------------------------------------------------------

    # ------------------------------------ Обычные фоны:
    BACK_BLACK = Back.BLACK  # "Черный фон"
    BACK_RED = Back.RED  # "Красный фон"
    BACK_GREEN = Back.GREEN  # "Зеленый фон"
    BACK_YELLOW = Back.YELLOW  # "Желтый фон"
    BACK_BLUE = Back.BLUE  # "Синий фон"
    BACK_MAGENTA = Back.MAGENTA  # "Магента (пурпурный) фон"
    BACK_CYAN = Back.CYAN  # "Голубой фон"
    BACK_WHITE = Back.WHITE  # "Белый фон"

    # ------------------------------------ Светлые фоны:
    BACK_LIGHTBLACK = Back.LIGHTBLACK_EX  # "Светлый черный фон (теневой)"
    BACK_LIGHTRED = Back.LIGHTRED_EX  # "Светлый красный фон"
    BACK_LIGHTGREEN = Back.LIGHTGREEN_EX  # "Светлый зеленый фон"
    BACK_LIGHTYELLOW = Back.LIGHTYELLOW_EX  # "Светлый желтый фон"
    BACK_LIGHTBLUE = Back.LIGHTBLUE_EX  # "Светлый синий фон"
    BACK_LIGHTMAGENTA = Back.LIGHTMAGENTA_EX  # "Светлый пурпурный фон"
    BACK_LIGHTCYAN = Back.LIGHTCYAN_EX  # "Светлый голубой фон"
    BACK_LIGHTWHITE = Back.LIGHTWHITE_EX  # "Светлый белый фон"

    # ------------------------------------ Темные фоны:
    BACK_DARKRED = Back.RED  # "Темный красный фон (эффект темной насыщенности)"
    BACK_DARKGREEN = Back.GREEN  # "Темный зеленый фон"
    BACK_DARKYELLOW = Back.YELLOW  # "Темный желтый фон"

    # ------------------------------------------------ Яркость (для текста) --------------------------------------------
    DIM_STYLE = Style.DIM  # Ууменьшает яркость текста.
    BRIGHT_STYLE = Style.BRIGHT  # Увеличивает яркость текста (на практике текст становится жирнее,
    # появляется едва заметная аура подсветки).

    # ------------------------------------ Наборы тематических шаблонов:
    ERROR_STYLE = RED + LIGHTYELLOW
    WARNING_STYLE = YELLOW + BACK_DARKRED
