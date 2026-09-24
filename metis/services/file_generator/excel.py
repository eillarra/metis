from io import BytesIO
from typing import NamedTuple

import polars as pl
import xlsxwriter
from django.db.models import QuerySet
from django.http import HttpResponse
from django.views import View


SHEET_NAME_MAX_LENGTH = 24


def unique_sheet_name(name: str, existing: set[str]) -> str:
    """Return a worksheet name truncated to a safe length, unique within `existing`.

    Excel requires worksheet names to be at most 31 characters; we truncate to
    a lower limit for margin. Collisions after truncation are resolved with a
    numbered `~n` suffix.

    :param name: The desired worksheet name.
    :param existing: Names already used in the workbook; the result is added to this set.
    :returns: A unique worksheet name of at most 24 characters.
    """
    sheet_name = name[:SHEET_NAME_MAX_LENGTH]
    counter = 1
    while sheet_name in existing:
        suffix = f"~{counter}"
        sheet_name = name[: SHEET_NAME_MAX_LENGTH - len(suffix)] + suffix
        counter += 1
    existing.add(sheet_name)
    return sheet_name


class ExcelSheet(NamedTuple):
    """A sheet of an Excel file."""

    name: str
    df: pl.DataFrame


class ExcelResponse(HttpResponse):
    """An HTTP response class that will send Excel content."""

    def __init__(self, *args, filename: str = "", **kwargs):
        kwargs.setdefault(
            "content_type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet; charset=utf-8"
        )
        super().__init__(*args, **kwargs)
        self["Content-Disposition"] = f'attachment; filename="{filename}"'


class Excel:
    """Generate an Excel file."""

    def get_filename(self) -> str:
        """Get the filename of the Excel file, without extension."""
        raise NotImplementedError

    def get_sheets(self) -> list[ExcelSheet]:
        """Get the sheets of the Excel file."""
        raise NotImplementedError

    def get_response(self) -> ExcelResponse:
        """Generate an Excel file with all the sheets."""
        buffer = BytesIO()
        sheet_names: set[str] = set()

        with pl.Config(float_precision=2), xlsxwriter.Workbook(buffer) as workbook:
            for sheet in self.get_sheets():
                sheet_name = unique_sheet_name(sheet.name, sheet_names)
                sheet.df.write_excel(workbook=workbook, worksheet=sheet_name)

        buffer.seek(0)  # rewind the buffer

        return ExcelResponse(buffer.read(), filename=f"{self.get_filename()}.xlsx")


def set_column_types(df: pl.DataFrame) -> pl.DataFrame:
    """Set correct column types for Excel export based on schema detection.

    :param df: The DataFrame to process.
    :returns: A new DataFrame with columns cast to Excel-friendly types.
    """
    for col in df.columns:
        dtype = df[col].dtype

        if dtype in {pl.Int8, pl.Int16, pl.Int32, pl.Int64}:
            df = df.with_columns(pl.col(col).cast(pl.Int32, strict=False))
        elif dtype in {pl.Float32, pl.Float64}:
            df = df.with_columns(pl.col(col).cast(pl.Float32, strict=False))
        elif dtype == pl.Boolean:
            df = df.with_columns(pl.col(col).cast(pl.Boolean, strict=False))
        elif dtype in {pl.Date, pl.Datetime}:
            continue
        else:
            df = df.with_columns(pl.col(col).cast(pl.Utf8, strict=False))

    return df


class ExcelView(Excel, View):
    """A Django view that generates an Excel file from a queryset.

    :param filename: The name of the file (without extension).
    :param queryset: The queryset to convert to Excel.
    :param fields: The fields to include in the Excel file.
    """

    filename: str
    queryset: QuerySet
    fields: list[str]

    def get_filename(self) -> str:
        """Get the filename, without extension."""
        return self.filename

    def get_queryset(self) -> QuerySet:
        """Get the queryset."""
        return self.queryset

    def get_sheet(self, sheet_name: str = "Data") -> ExcelSheet:
        """Get the default sheet as an ExcelSheet, based on queryset and fields."""
        df = set_column_types(pl.DataFrame(list(self.get_queryset().values(*self.fields))))
        return ExcelSheet(name=sheet_name, df=df)

    def get_sheets(self) -> list[ExcelSheet]:
        """Get the Excel file sheets."""
        return [self.get_sheet()]

    def get(self, request, *args, **kwargs) -> ExcelResponse:
        """Generate an Excel response.

        :returns: An `ExcelResponse` with the generated Excel file.
        """
        return self.get_response()
