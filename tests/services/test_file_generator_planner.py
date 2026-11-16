"""Tests for the planning Excel generator."""

from io import BytesIO

import polars as pl
import pytest

from metis.services.file_generator.planner.planning import PlanningExcel, PlanningOptionsError
from tests._fixtures.planner import add_places, add_student, create_tops_questioning


def _configuration(excel: PlanningExcel) -> dict[str, str]:
    """Return the configuration sheet as a key/value dictionary."""
    sheet = excel.get_configuration_sheet()
    return dict(zip(sheet.df["key"].to_list(), sheet.df["value"].to_list(), strict=True))


def _planning_ids(excel: PlanningExcel) -> list[int]:
    """Return the planned student ids."""
    return [row[0].id for row in excel.planning]


@pytest.mark.django_db
def test_first_choice_is_applied_for_student_with_tops():
    """A student with tops gets their first choice preassigned."""
    questioning = create_tops_questioning()
    places = add_places(questioning, ["Place A", "Place B"])
    student = add_student(questioning, response_data={"tops": [places[1].id, places[0].id]})

    excel = PlanningExcel(questioning, options={"students_with_first_choice": [student.id]})

    row = next(row for row in excel.planning if row[0].id == student.id)
    assert row[1].id == places[1].id
    assert row[2] == 1
    assert row[3] is True
    assert excel.notes == []
    assert not any(key.startswith("note_") for key in _configuration(excel))


@pytest.mark.django_db
def test_student_without_response_is_noted_and_plan_is_still_calculated():
    """Regression METIS-BACKEND-8W: a first-choice student without tops must not break the planning."""
    questioning = create_tops_questioning()
    places = add_places(questioning, ["Place A", "Place B"])
    student = add_student(questioning, response_data={"tops": [places[0].id, places[1].id]})
    student_without_tops = add_student(questioning)

    excel = PlanningExcel(questioning, options={"students_with_first_choice": [student_without_tops.id]})

    note = (
        f"Student with id {student_without_tops.id} did not respond: "
        "first choice skipped and student left out of the planning."
    )
    assert _planning_ids(excel) == [student.id]
    assert excel.notes == [note]
    configuration = _configuration(excel)
    assert configuration["note_1"] == note
    assert configuration["s_first"] == str(student_without_tops.id)


@pytest.mark.django_db
def test_student_with_triage_response_is_noted():
    """A first-choice student who answered without tops (triage) is noted, not an error."""
    form_definition = {
        "type": "project_places",
        "num_tops": 2,
        "triage_question": {"nl": "Heb je tops?", "en": "Do you have tops?"},
    }
    questioning = create_tops_questioning(form_definition=form_definition)
    add_places(questioning, ["Place A", "Place B"])
    student_without_tops = add_student(questioning, response_data={"tops": None})

    excel = PlanningExcel(questioning, options={"students_with_first_choice": [student_without_tops.id]})

    assert excel.notes == [
        f"Student with id {student_without_tops.id} answered without tops: "
        "first choice skipped and student left out of the planning."
    ]


@pytest.mark.django_db
def test_student_with_empty_tops_is_noted():
    """A response with an empty tops list does not crash the first-choice preassignment."""
    questioning = create_tops_questioning(form_definition={"type": "project_places", "num_tops": 0})
    add_places(questioning, ["Place A", "Place B"])
    student_without_tops = add_student(questioning, response_data={"tops": []})

    excel = PlanningExcel(questioning, options={"students_with_first_choice": [student_without_tops.id]})

    assert _planning_ids(excel) == []
    assert excel.notes == [
        f"Student with id {student_without_tops.id} has empty tops: "
        "first choice skipped and student left out of the planning."
    ]


@pytest.mark.django_db
def test_student_left_out_via_skip_option_is_noted():
    """A first-choice student who is also skipped is noted and left out of the planning."""
    questioning = create_tops_questioning()
    places = add_places(questioning, ["Place A", "Place B"])
    student = add_student(questioning, response_data={"tops": [places[0].id, places[1].id]})

    excel = PlanningExcel(
        questioning,
        options={"students_with_first_choice": [student.id], "students_to_skip": [student.id]},
    )

    assert excel.planning == []
    assert excel.notes == [f"Student with id {student.id} is left out via the skip option: first choice skipped."]


@pytest.mark.django_db
def test_first_choice_for_skipped_place_is_noted():
    """A first-choice place that is skipped has no availability: note it, keep planning the student."""
    questioning = create_tops_questioning()
    places = add_places(questioning, ["Place A", "Place B"])
    student = add_student(questioning, response_data={"tops": [places[0].id, places[1].id]})

    excel = PlanningExcel(
        questioning,
        options={"students_with_first_choice": [student.id], "places_to_skip": [places[0].id]},
    )

    row = next(row for row in excel.planning if row[0].id == student.id)
    assert row[1].id == places[1].id
    assert row[2] == 2
    assert row[3] is False
    assert excel.notes == [
        f"Student with id {student.id} cannot get their first choice: no availability left for that place."
    ]


@pytest.mark.django_db
def test_first_choice_without_capacity_is_noted():
    """Two first-choice students for the same place: only one gets it, the other is noted."""
    questioning = create_tops_questioning()
    places = add_places(questioning, ["Place A", "Place B"], max_students=2)
    places[0].availability_set.filter(period=questioning.period).update(max=1)
    first = add_student(questioning, response_data={"tops": [places[0].id, places[1].id]})
    second = add_student(questioning, response_data={"tops": [places[0].id, places[1].id]})

    excel = PlanningExcel(questioning, options={"students_with_first_choice": [first.id, second.id]})

    first_row = next(row for row in excel.planning if row[0].id == first.id)
    second_row = next(row for row in excel.planning if row[0].id == second.id)
    assert first_row[1].id == places[0].id
    assert first_row[3] is True
    assert second_row[3] is False
    assert excel.notes == [
        f"Student with id {second.id} cannot get their first choice: no availability left for that place."
    ]


@pytest.mark.django_db
def test_duplicate_first_choice_is_ignored():
    """A repeated student id is preassigned only once."""
    questioning = create_tops_questioning()
    places = add_places(questioning, ["Place A", "Place B"])
    student = add_student(questioning, response_data={"tops": [places[0].id, places[1].id]})

    excel = PlanningExcel(questioning, options={"students_with_first_choice": [student.id, student.id]})

    assert excel.notes == []
    assert _planning_ids(excel) == [student.id]
    row = next(row for row in excel.planning if row[0].id == student.id)
    assert row[3] is True


@pytest.mark.django_db
def test_forced_place_without_availability_is_noted():
    """A forced place that was skipped does not crash the planning."""
    questioning = create_tops_questioning()
    places = add_places(questioning, ["Place A", "Place B"])
    add_student(questioning, response_data={"tops": [places[0].id, places[1].id]})

    excel = PlanningExcel(
        questioning,
        options={"places_with_students": [places[0].id], "places_to_skip": [places[0].id]},
    )

    assert excel.notes == [f"Project place with id {places[0].id} has no availability left: forced assignment skipped."]


@pytest.mark.django_db
def test_forced_place_without_available_student_is_noted():
    """A forced place whose only candidate already got a first choice is noted."""
    questioning = create_tops_questioning()
    places = add_places(questioning, ["Place A", "Place B"])
    student = add_student(questioning, response_data={"tops": [places[0].id, places[1].id]})

    excel = PlanningExcel(
        questioning,
        options={"students_with_first_choice": [student.id], "places_with_students": [places[0].id]},
    )

    assert excel.notes == [f"Project place with id {places[0].id} has no available student: forced assignment skipped."]
    row = next(row for row in excel.planning if row[0].id == student.id)
    assert row[1].id == places[0].id
    assert row[3] is True


@pytest.mark.django_db
def test_unknown_first_choice_student_raises():
    """An option naming a student outside the target group is refused."""
    questioning = create_tops_questioning()
    add_places(questioning, ["Place A", "Place B"])

    with pytest.raises(PlanningOptionsError):
        PlanningExcel(questioning, options={"students_with_first_choice": [999999]})


@pytest.mark.django_db
def test_unknown_skipped_student_raises():
    """An option naming a skipped student outside the target group is refused."""
    questioning = create_tops_questioning()
    add_places(questioning, ["Place A", "Place B"])

    with pytest.raises(PlanningOptionsError):
        PlanningExcel(questioning, options={"students_to_skip": [999999]})


@pytest.mark.django_db
def test_configuration_sheet_has_notes_in_exported_workbook():
    """The notes end up in the Configuration sheet of the generated file."""
    questioning = create_tops_questioning()
    add_places(questioning, ["Place A", "Place B"])
    student_without_tops = add_student(questioning)

    excel = PlanningExcel(questioning, options={"students_with_first_choice": [student_without_tops.id]})
    content = excel.get_response().content

    configuration = pl.read_excel(BytesIO(content), sheet_name="Configuration", engine="openpyxl")
    keys = configuration["key"].to_list()
    values = configuration["value"].to_list()
    assert keys[-1] == "note_1"
    assert str(student_without_tops.id) in values[-1]
