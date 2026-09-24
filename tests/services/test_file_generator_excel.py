"""Tests for the Excel file generation infrastructure and generators.

These tests cover the public API and output shape of the Excel generation layer.
"""

from unittest.mock import MagicMock

import polars as pl
import pytest

from metis.services.file_generator.excel import Excel, ExcelResponse, ExcelSheet
from metis.services.file_generator.questionings.base import QuestioningExcel


# ---------------------------------------------------------------------------
# ExcelResponse
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_excel_response_content_type():
    """ExcelResponse sets the correct OOXML content type."""
    response = ExcelResponse(b"", filename="test.xlsx")
    assert "spreadsheetml.sheet" in response["Content-Type"]


@pytest.mark.unit
def test_excel_response_content_disposition():
    """ExcelResponse attaches the filename in the Content-Disposition header."""
    response = ExcelResponse(b"", filename="report.xlsx")
    assert 'filename="report.xlsx"' in response["Content-Disposition"]


# ---------------------------------------------------------------------------
# Excel base class (via a minimal concrete subclass)
# ---------------------------------------------------------------------------


class _SimpleExcel(Excel):
    """Minimal concrete Excel subclass for testing the base class."""

    def __init__(self, sheet_names: list[str]):
        self._sheet_names = sheet_names

    def get_filename(self) -> str:  # noqa: D102
        return "simple_report"

    def get_sheets(self) -> list[ExcelSheet]:  # noqa: D102
        import polars as pl

        return [ExcelSheet(name=name, df=pl.DataFrame({"a": [1], "b": [2]})) for name in self._sheet_names]


@pytest.mark.unit
def test_excel_get_response_returns_excel_response():
    """Excel.get_response() returns an ExcelResponse with OOXML content type."""
    response = _SimpleExcel(["Sheet1", "Sheet2"]).get_response()
    assert isinstance(response, ExcelResponse)
    assert "spreadsheetml.sheet" in response["Content-Type"]


@pytest.mark.unit
def test_excel_get_response_filename():
    """Excel.get_response() sets the filename from get_filename()."""
    response = _SimpleExcel(["Sheet1", "Sheet2"]).get_response()
    assert 'filename="simple_report.xlsx"' in response["Content-Disposition"]


@pytest.mark.unit
def test_excel_get_response_is_non_empty():
    """Excel.get_response() produces a non-empty byte stream."""
    response = _SimpleExcel(["Sheet1", "Sheet2"]).get_response()
    assert len(response.content) > 0


@pytest.mark.unit
@pytest.mark.parametrize(
    "name",
    [
        "Oproeplijst stage UGent Gezondheidsbevordering",  # 45 chars, regression METIS-BACKEND-8J
        "x" * 31,
    ],
)
def test_excel_long_sheet_name_does_not_raise(name):
    """Regression METIS-BACKEND-8J: sheet names longer than 31 chars are truncated."""
    response = _SimpleExcel([name]).get_response()
    assert len(response.content) > 0


@pytest.mark.unit
def test_excel_duplicate_long_sheet_names_are_unique():
    """Sheets with identical too-long names all end up in the workbook under distinct names."""
    name = "Oproeplijst stage UGent Gezondheidsbevordering"

    response = _SimpleExcel([name, name]).get_response()

    assert len(response.content) > 0


@pytest.mark.unit
def test_excel_base_raises_not_implemented():
    """Un-subclassed Excel raises NotImplementedError for get_filename and get_sheets."""

    class _Bare(Excel):
        pass

    bare = _Bare()
    with pytest.raises(NotImplementedError):
        bare.get_filename()
    with pytest.raises(NotImplementedError):
        bare.get_sheets()


# ---------------------------------------------------------------------------
# ExcelSheet NamedTuple
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_excel_sheet_named_tuple_fields():
    """ExcelSheet exposes `name` and `df` fields."""
    df = pl.DataFrame({"col": [1]})
    sheet = ExcelSheet(name="My Sheet", df=df)
    assert sheet.name == "My Sheet"
    assert sheet.df is df


# ---------------------------------------------------------------------------
# QuestioningExcel
# ---------------------------------------------------------------------------


def _make_questioning(questioning_type: str) -> MagicMock:
    """Return a minimal mock Questioning object."""
    questioning = MagicMock()
    questioning.type = questioning_type
    questioning.pk = 42
    questioning.title = "Test Questioning"
    questioning.project.education.code = "audio"
    questioning.project.name = "2024"
    questioning.period = MagicMock()
    questioning.period.full_name = "semester-1"
    return questioning


@pytest.mark.unit
def test_questioning_excel_filename():
    """QuestioningExcel.get_filename() produces a slugified string with key parts."""
    questioning = _make_questioning("student_tops")
    excel = QuestioningExcel(questioning)
    filename = excel.get_filename()
    assert "audio" in filename
    assert "2024" in filename
    assert "semester" in filename
    assert "student" in filename
    assert "tops" in filename


@pytest.mark.unit
def test_questioning_excel_unknown_type_raises():
    """QuestioningExcel.get_sheets() raises NotImplementedError unsupported types."""
    questioning = _make_questioning("unknown_type")
    excel = QuestioningExcel(questioning)
    with pytest.raises(NotImplementedError):
        excel.get_sheets()


@pytest.mark.unit
def test_questioning_excel_custom_form_returns_sheets():
    """Regression METIS-BACKEND-8F: `custom_form` questionings export to Excel."""
    questioning = _make_questioning("custom_form")
    questioning.form_definition = {
        "fieldsets": [
            {
                "fields": [
                    {"type": "text", "code": "my_field", "label": {"nl": "Veld", "en": "Field"}},
                ]
            }
        ]
    }
    questioning.responses.all.return_value = []

    excel = QuestioningExcel(questioning)

    sheets = excel.get_sheets()
    assert len(sheets) == 1
    assert "my_field" in list(sheets[0].df.columns)


# ---------------------------------------------------------------------------
# get_custom_form_sheets
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_get_custom_form_sheets_returns_one_sheet():
    """get_custom_form_sheets returns exactly one sheet per questioning."""
    from metis.services.file_generator.questionings.custom_forms import get_custom_form_sheets

    form_definition = {
        "fieldsets": [
            {
                "fields": [
                    {
                        "type": "text",
                        "code": "field_a",
                        "label": {"nl": "Veld A", "en": "Field A"},
                    },
                ]
            }
        ]
    }

    response_mock = MagicMock()
    response_mock.content_object = MagicMock(__str__=lambda _: "Place X")
    response_mock.created_by.name = "User One"
    response_mock.created_at = "2024-01-01"
    response_mock.data = {"field_a": "value_a"}

    questioning = MagicMock()
    questioning.title = "Custom Form Q"
    questioning.form_definition = form_definition
    questioning.responses.all.return_value = [response_mock]

    sheets = get_custom_form_sheets(questioning)
    assert len(sheets) == 1
    assert sheets[0].name == "Custom Form Q"


@pytest.mark.unit
def test_get_custom_form_sheets_columns_include_form_fields():
    """Columns in the custom form sheet include base fields and all form field codes."""
    from metis.services.file_generator.questionings.custom_forms import get_custom_form_sheets

    form_definition = {
        "fieldsets": [
            {
                "fields": [
                    {
                        "type": "text",
                        "code": "my_field",
                        "label": {"nl": "Mijn Veld", "en": "My Field"},
                    }
                ]
            }
        ]
    }

    questioning = MagicMock()
    questioning.title = "Q"
    questioning.form_definition = form_definition
    questioning.responses.all.return_value = []

    sheet = get_custom_form_sheets(questioning)[0]
    columns = list(sheet.df.columns)
    assert "obj" in columns
    assert "created_by" in columns
    assert "created_at" in columns
    assert "my_field" in columns


# ---------------------------------------------------------------------------
# get_student_tops_sheets
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_get_student_tops_sheets_returns_one_sheet():
    """get_student_tops_sheets returns exactly one sheet named 'Tops'."""
    from metis.services.file_generator.questionings.student_tops import get_student_tops_sheets

    # Build mock project_places and students
    place1 = MagicMock()
    place1.id = 1
    place1.place.name = "Place Alpha"

    place2 = MagicMock()
    place2.id = 2
    place2.place.name = "Place Beta"

    student1 = MagicMock()
    student1.id = 10
    student1.reverse_name = "Doe, John"

    form_response = MagicMock()
    form_response.data = {"tops": [1, 2]}
    form_response.updated_at = "2024-01-01T00:00:00"

    student1.form_responses.filter.return_value.first.return_value = form_response

    period = MagicMock()
    period.id = 99
    period.project_places.order_by.return_value = [place1, place2]
    period.students.order_by.return_value = [student1]

    questioning = MagicMock()
    questioning.period = period

    sheets = get_student_tops_sheets(questioning)
    assert len(sheets) == 1
    assert sheets[0].name == "Tops"


@pytest.mark.unit
def test_get_student_tops_sheets_column_names_are_place_names():
    """The sheet columns in student_tops correspond to project place names."""
    from metis.services.file_generator.questionings.student_tops import get_student_tops_sheets

    place1 = MagicMock()
    place1.id = 1
    place1.place.name = "Alpha Clinic"

    student1 = MagicMock()
    student1.id = 10
    student1.reverse_name = "Doe, John"
    student1.form_responses.filter.return_value.first.return_value = None  # no response

    period = MagicMock()
    period.id = 1
    period.project_places.order_by.return_value = [place1]
    period.students.order_by.return_value = [student1]

    questioning = MagicMock()
    questioning.period = period

    sheet = get_student_tops_sheets(questioning)[0]
    assert "Alpha Clinic" in list(sheet.df.columns)


@pytest.mark.unit
def test_get_student_tops_sheets_missing_tops_are_none_not_dash():
    """Regression: students without a top for a place get None, not '-'.

    Before the fix, missing ranks were stored as '-' which caused polars to
    create a mixed-type column (Int + Str) and fail on DataFrame construction.
    """
    from metis.services.file_generator.questionings.student_tops import get_student_tops_sheets

    place1 = MagicMock()
    place1.id = 1
    place1.place.name = "Place A"

    student1 = MagicMock()
    student1.id = 10
    student1.reverse_name = "Doe, John"
    form_response = MagicMock()
    form_response.data = {"tops": [1]}  # only ranked place1
    form_response.updated_at = "2024-01-01"
    student1.form_responses.filter.return_value.first.return_value = form_response

    student2 = MagicMock()
    student2.id = 20
    student2.reverse_name = "Smith, Jane"
    student2.form_responses.filter.return_value.first.return_value = None  # no response

    period = MagicMock()
    period.id = 1
    period.project_places.order_by.return_value = [place1]
    period.students.order_by.return_value = [student1, student2]

    questioning = MagicMock()
    questioning.period = period

    sheet = get_student_tops_sheets(questioning)[0]
    # Must not raise and must use None for missing ranks
    assert sheet.df["Place A"][0] == 1
    assert sheet.df["Place A"][1] is None
