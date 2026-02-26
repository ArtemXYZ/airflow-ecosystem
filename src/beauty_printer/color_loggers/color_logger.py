"""
    Модуль для работы с цветами лога (окраски отдельных его участков).
"""

from typing import Callable
from logging import Logger
from src.beauty_printer.color_patterns import ColorPrintPatterns


# ======================================================================================================================
class ColorLogger:
    """
        Базовая логика инструмента окраски отдельных участков текста в логе.
    """

    COLORS = ColorPrintPatterns

    def __init__(self, logger: Logger):
        self.logger = logger

    @classmethod
    def _auto_reset_log_color(cls, text: str, color: ColorPrintPatterns) -> str:
        """
            Метод специально для с авто RESET для модуля logging.

            ** Примечания:

                Для логирования `autoreset=True` не работает в модуле `logging`.
                Необходимо явно задавать `RESET` в конце строки.

            :param text: Текст к которому будет применена окраска.
            :param color: Цвет.
            :return: Окрашенный текст в соответствии с условием.
        """

        return f"{color}{text}{cls.COLORS.RESET}"

    def _coloring_log_core(self, func: Callable, text: str, color: ColorPrintPatterns) -> None:
        """
            Метод содержит основную логику окраски лога
            с авто RESET для модуля logging.
            :param text: Текст к которому будет применена окраска.
            :param color: Цвет.
            :return: Окрашенный текст в соответствии с условием.
        """

        return func(self._auto_reset_log_color(text=text, color=color))

    def coloring_log_info(self, text: str, color: ColorPrintPatterns) -> None:
        """
            Метод окраски лога уровня INFO.

            :param text: Текст к которому будет применена окраска.
            :param color: Цвет.
            :return: Применяет окраску участков текста в соответствии с условием в логе.
        """
        return self._coloring_log_core(func=self.logger.info, text=text, color=color)

    def coloring_log_warning(self, text: str, color: ColorPrintPatterns) -> None:
        """
            Метод окраски лога уровня WARNING.

            :param text: Текст к которому будет применена окраска.
            :param color: Цвет.
            :return: Применяет окраску участков текста в соответствии с условием в логе.
        """
        return self._coloring_log_core(func=self.logger.warning, text=text, color=color)

    def coloring_log_error(self, text: str, color: ColorPrintPatterns) -> None:
        """
            Метод окраски лога уровня ERROR.

            :param text: Текст к которому будет применена окраска.
            :param color: Цвет.
            :return: Применяет окраску участков текста в соответствии с условием в логе.
        """
        return self._coloring_log_core(func=self.logger.error, text=text, color=color)

    def coloring_log_debug(self, text: str, color: ColorPrintPatterns) -> None:
        """
            Метод окраски лога уровня DEBUG.

            :param text: Текст к которому будет применена окраска.
            :param color: Цвет.
            :return: Применяет окраску участков текста в соответствии с условием в логе.
        """
        return self._coloring_log_core(func=self.logger.debug, text=text, color=color)

    def coloring_log_critical(self, text: str, color: ColorPrintPatterns) -> None:
        """
            Метод окраски лога уровня CRITICAL.

            :param text: Текст к которому будет применена окраска.
            :param color: Цвет.
            :return: Применяет окраску участков текста в соответствии с условием в логе.
        """
        return self._coloring_log_core(func=self.logger.critical, text=text, color=color)
