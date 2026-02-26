"""
    Верификатор формы.
    Класс отвечает за сканирование документа (Worksheet) на наличие маркера - идентификатора типа документа
    (формы для заполнения).
"""

# ---------------------------- Базовые:
from pandas import DataFrame
#  ---------------------------- Сторонние:
#  ---------------------------- Локальные:
from src.file_handlers.excel.multi_handler.config_model import FormsSearchingConfig, Form   # SheetForm
# from src.file_handlers.excel.multi_handler.base_form_handler import FormHandlerBase


class FormTypeVerificator:
    """
        Определение формы документа (шаблона для заполнения) через поиск по подстроке в DataFrame заданных текстовых
        ключей.
    """

    def __init__(self, form_config: FormsSearchingConfig, df: DataFrame, display: bool = False):

        self.form_config = form_config
        self.original_df = df
        #
        self.display = display
        # Служебные:
        self.clean_df = self.get_clean_df(self.original_df)
        self.str_df = self.get_str_df(self.clean_df)

    @staticmethod
    def get_clean_df(df: DataFrame) -> DataFrame:
        """
            Очистка DataFrame от мусорных значений для последующей обработки.
        """

        df = df.copy()

        values_to_replaced = {
            '"': '',
            "'": '',
            # np.nan: None,
            # pd.NA: None,
            # pd.NaT: None,
            # 0: None,
            # '0': None,
        }

        # Очистка и преобразование в строку
        df_clean: DataFrame = df.astype(str).replace(values_to_replaced)

        return df_clean

    @staticmethod
    def get_str_df(df: DataFrame) -> str:
        """
            Преобразование DataFrame в строку для последующего поиска по подстроке.
        """

        df = df.copy()

        return ' '.join(df.values.ravel())

    def _verification_form_core(self, form: Form) -> str | None:  # SheetForm
        """
            Поиск маркера (текстовой метки - идентификатора) в документе.
            Успешный поиск сигнализирует о соответствии входного DataFrame (листа эксель) искомой форме.
            Сам маркер в return не нужен, а SheetForm, нужен для доступа к self.df_name (будет служить ключом в словаре,
            куда будут помещены DataFrame-ы верифицированных листов).

            Возвращает имя DataFrame (ключ для словаря).
        """

        # Итерация по списку листов:
        for sheet_form in form.sheets:  # .markers

            # Итерация по списку идентификаторов для одной конкретной формы:
            for marker in sheet_form.markers:

                # Поиск текстовой метки в листе:
                if marker in self.str_df:

                    if self.display:
                        print(f"Маркер [{marker}] найден !")

                    return sheet_form.df_name

    def verification_form(self) -> tuple[Form, str] | None:  # tuple[FormHandlerBase, str] | None
        """
           Определение типа формы для DataFrame по поиску текстового идентификатора (маркера).
           Возвращает класс-обработчик.
        """

        # Итерация по списку наборов форм:
        for form in self.form_config.forms:

            # Итерация по списку наборов форм:
            sheet_form_df_name: str | None = self._verification_form_core(form=form)

            if sheet_form_df_name:

                return form, sheet_form_df_name
