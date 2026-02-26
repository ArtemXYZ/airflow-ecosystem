"""
    Кастомные исключения.
"""


# ======================================================================================================================
class SearchIndexDfError(Exception):
    pass


class ValueIndexError(Exception):
    pass


class RangeDFError(Exception):
    pass


class RenameColumnDFError(Exception):
    pass
