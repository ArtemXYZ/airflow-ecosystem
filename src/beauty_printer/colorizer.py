"""
    Модуль динамической окраски значений в тексте.
"""


# ======================================================================================================================
class AutoColorizer:  # ColorPrinter
    """
        Инструмент окраски значений в соответствии с параметрами.
        Окраска будет выполнена в соответствии с полученным значением.
    """

    @staticmethod
    def coloring_text_by_params(colored_variable: any, params: dict) -> str:
        """
            Красим текст по условию.

            Это можно использовать, например, в логах, где результат вычислений переменной
            будет передан в метод данного класса и по результатам проверки будет окрашен в соответствующий
            параметрам цвету.
            Если параметры не сработают, будет возвращена исходная переменная приведенная к str.

            :param colored_variable: Текст к которому будет применено форматирование.
            :param params: Параметры:
                `key` - значение для проверки по условию.
                `value` - значение цвета.
            :return: Окрашенный текст в соответствии с условием.

            ***

            Пример:

            text = ColorPrinter.coloring_text_by_params(
                colored_variable='23',
                params={
                    True: ColorPrintPatterns.BACK_DARKRED,
                    False: ColorPrintPatterns.BACK_DARKGREEN,
                    2: ColorPrintPatterns.BACK_DARKYELLOW,
                    2.5: ColorPrintPatterns.BACK_RED,
                    '23': ColorPrintPatterns.GREEN,
                }
            )

            print(text)
        """

        for key, value in params.items():
            if colored_variable == key:
                return value + str(colored_variable)

        return str(colored_variable)
