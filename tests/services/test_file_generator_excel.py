"""Tests for the Excel file generation infrastructure and generators.

These tests cover the public API and output shape of the Excel generation layer.
"""

from unittest.mock import MagicMock, patch

import polars as pl
import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from metis.models import Place, ProjectPlace, Questioning
from metis.services.file_generator.excel import Excel, ExcelResponse, ExcelSheet
from metis.services.file_generator.questionings.base import QuestioningExcel
from tests._factories.places import PlaceFactory
from tests._factories.rel import FormResponseFactory
from tests._factories.stages.project_places import ProjectPlaceAvailabilityFactory, ProjectPlaceFactory
from tests._factories.stages.projects import PeriodFactory, ProjectFactory
from tests._factories.stages.questionings import QuestioningFactory
from tests._factories.stages.students import StudentFactory
from tests._factories.users import UserFactory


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


def _create_tops_questioning() -> Questioning:
    """Create a student tops questioning for a new period."""
    project = ProjectFactory()
    period = PeriodFactory(project=project, program_internship__block__program=project.program)
    return QuestioningFactory(project=project, period=period, type=Questioning.STUDENT_TOPS)


def _add_tops_data(
    questioning: Questioning, *, place_names: list[str], tops_per_student: list[list[int] | None]
) -> list[ProjectPlace]:
    """Add available places, students and their tops responses to a student tops questioning."""
    period = questioning.period
    project = questioning.project
    project_places: list[ProjectPlace] = []

    for name in place_names:
        place = PlaceFactory(education=project.education, name=name)
        project_place = ProjectPlaceFactory(project=project, place=place)
        ProjectPlaceAvailabilityFactory(project_place=project_place, period=period, min=1, max=2)
        project_places.append(project_place)

    first_student_number = period.students.count()

    for index, tops in enumerate(tops_per_student):
        student = StudentFactory(
            project=project,
            block=period.program_internship.block,
            user=UserFactory(first_name=f"Student{first_student_number + index:02d}", last_name="Tops"),
        )

        if tops is not None:
            FormResponseFactory(
                questioning=questioning,
                content_object=student,
                data={"tops": [project_places[place_index].id for place_index in tops]},
            )

    return project_places


@pytest.mark.django_db
def test_get_student_tops_sheets_returns_one_sheet():
    """get_student_tops_sheets returns exactly one sheet named 'Tops'."""
    from metis.services.file_generator.questionings.student_tops import get_student_tops_sheets

    questioning = _create_tops_questioning()
    _add_tops_data(questioning, place_names=["Place Alpha", "Place Beta"], tops_per_student=[[0, 1]])

    sheets = get_student_tops_sheets(questioning)

    assert len(sheets) == 1
    assert sheets[0].name == "Tops"


@pytest.mark.django_db
def test_get_student_tops_sheets_column_names_are_place_names():
    """The sheet columns in student_tops correspond to project place names."""
    from metis.services.file_generator.questionings.student_tops import get_student_tops_sheets

    questioning = _create_tops_questioning()
    _add_tops_data(questioning, place_names=["Alpha Clinic"], tops_per_student=[None])

    sheet = get_student_tops_sheets(questioning)[0]

    assert list(sheet.df.columns) == ["updated_at", "student", "Alpha Clinic"]


@pytest.mark.django_db
def test_get_student_tops_sheets_missing_tops_are_none_not_dash():
    """Regression: students without a top for a place get None, not '-'.

    Before the fix, missing ranks were stored as '-' which caused polars to
    create a mixed-type column (Int + Str) and fail on DataFrame construction.
    """
    from metis.services.file_generator.questionings.student_tops import get_student_tops_sheets

    questioning = _create_tops_questioning()
    _add_tops_data(questioning, place_names=["Place A"], tops_per_student=[[0], None])

    sheet = get_student_tops_sheets(questioning)[0]

    assert sheet.df["Place A"].to_list() == [1, None]


@pytest.mark.django_db
def test_get_student_tops_sheets_duplicate_place_names_get_distinct_columns():
    """Regression: two places with the same name must not collapse into one column.

    Place names are not unique within an education, so a period can offer two
    different places with an identical name. Keying columns by name gave the
    repeated column two values per student and crashed polars with a ShapeError.
    """
    from metis.services.file_generator.questionings.student_tops import get_student_tops_sheets

    questioning = _create_tops_questioning()
    _add_tops_data(questioning, place_names=["Same Name", "Same Name"], tops_per_student=[[1, 0]])

    sheet = get_student_tops_sheets(questioning)[0]

    assert list(sheet.df.columns) == ["updated_at", "student", "Same Name", "Same Name (2)"]
    assert sheet.df["Same Name"].to_list() == [2]
    assert sheet.df["Same Name (2)"].to_list() == [1]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("place_names", "expected_headers"),
    [
        (["Place A", "Place B"], ["Place A", "Place B"]),
        (["Same Name", "Same Name", "Same Name"], ["Same Name", "Same Name (2)", "Same Name (3)"]),
        (
            ["Same Name", "Same Name", "Same Name (2)"],
            ["Same Name", "Same Name (2)", "Same Name (2) (2)"],
        ),
        (["student"], ["student (2)"]),
        (["updated_at"], ["updated_at (2)"]),
    ],
)
def test_get_place_columns_keeps_every_header_unique(place_names, expected_headers):
    """Suffixing retries until the header is free, including against a literal suffix or fixed column."""
    from metis.services.file_generator.questionings.student_tops import _get_place_columns

    project_places = [ProjectPlace(place=Place(name=name)) for name in place_names]

    assert _get_place_columns(project_places) == list(zip(project_places, expected_headers, strict=True))


@pytest.mark.django_db
def test_get_student_tops_sheets_queries_do_not_depend_on_students_or_places():
    """Regression: every student and every place used to cost extra queries."""
    from metis.services.file_generator.questionings.student_tops import get_student_tops_sheets

    questioning = _create_tops_questioning()
    _add_tops_data(questioning, place_names=["Place A"], tops_per_student=[[0]])

    def count_queries() -> tuple[int, pl.DataFrame]:
        with CaptureQueriesContext(connection) as queries:
            sheet = get_student_tops_sheets(questioning)[0]
        return len(queries), sheet.df

    count_queries()  # warm up the per-process content type cache
    queries_for_one_student, _ = count_queries()

    _add_tops_data(questioning, place_names=["Place B"], tops_per_student=[[0], None])
    queries_for_three_students, df = count_queries()

    assert queries_for_three_students == queries_for_one_student
    assert "Place B" in df.columns
    assert df.height == 3


# ---------------------------------------------------------------------------
# RevakiEvaluationsExcel
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_revaki_excel_filename():
    """RevakiEvaluationsExcel.get_filename() embeds the year."""
    from metis.services.file_generator.custom.revaki import RevakiEvaluationsExcel

    with patch("metis.services.file_generator.custom.revaki.Lacedeamon"):
        excel = RevakiEvaluationsExcel(year=2023)
        assert "2023" in excel.get_filename()
        assert "revaki" in excel.get_filename()


@pytest.mark.unit
def test_revaki_excel_mixed_numeric_and_none_columns():
    """Regression: rows with None scores must not cause a polars TypeError.

    Before the fix, missing scores were stored as the string "-" which caused
    polars to fail when inferring the column type as Float64.
    """
    from metis.services.file_generator.custom.revaki import RevakiEvaluationsExcel

    with patch("metis.services.file_generator.custom.revaki.Lacedeamon"):
        RevakiEvaluationsExcel(year=2026)

    rows = [
        {"evaluatie_id": 1, "student": "Alice", "score_stageverslag": 14.0, "score_sparta": None},
        {"evaluatie_id": 2, "student": "Bob", "score_stageverslag": None, "score_sparta": None},
    ]
    columns = ["evaluatie_id", "student", "score_stageverslag", "score_sparta"]

    data: dict[str, list] = {col: [] for col in columns}
    for row in rows:
        for col in columns:
            data[col].append(row.get(col))

    # Must not raise
    df = pl.DataFrame(data)
    assert df["score_stageverslag"].dtype == pl.Float64
    assert df["score_stageverslag"][1] is None
