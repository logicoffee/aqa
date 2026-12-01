from datetime import date
from typing import TypedDict


class ReferenceRow(TypedDict):
    database: str
    schema: str
    table: str
    column: str | None


class TimeboundsRow(ReferenceRow):
    lower: date | str | None
    upper: date | str | None


class ColumnReference(TypedDict):
    column: str


class ColumnTimebounds(ColumnReference):
    lower: date | None
    upper: date | None


class TableReference(TypedDict):
    database: str
    schema: str
    table: str
    columns: list[ColumnReference]


class TableTimebounds(TypedDict):
    database: str
    schema: str
    table: str
    suffix_lower: str | None
    suffix_upper: str | None
    columns: list[ColumnTimebounds]
