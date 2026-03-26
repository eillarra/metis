from unittest.mock import MagicMock

from metis.services.custom_context_processor.law import get_stageoverzicht_context


MINIMAL_STAGEOVERZICHT_CONFIG = {
    "form": {
        "fieldsets": [
            {
                "fields": [
                    {
                        "fields": [  # dagboek field group
                            {
                                "code": "stoornis",
                                "options": [
                                    {"value": "gehoorstoornissen", "label": {"nl": "Gehoorstoornissen"}},
                                    {"value": "stemstoornissen", "label": {"nl": "Stemstoornissen"}},
                                ],
                            },
                            {
                                "code": "kv",
                                "options": [
                                    {"value": "k1", "label": {"nl": "K1"}},
                                    {"value": "k2", "label": {"nl": "K2"}},
                                ],
                            },
                            {
                                "code": "dt",
                                "options": [
                                    {"value": "d1", "label": {"nl": "D1"}},
                                ],
                            },
                            {
                                "code": "oz",
                                "options": [
                                    {"value": "o1", "label": {"nl": "O1"}},
                                ],
                            },
                        ]
                    }
                ]
            }
        ]
    }
}


def test_get_stageoverzicht_context_no_timesheets():
    """Regression test for METIS-BACKEND-6M.

    When an internship has no timesheets (or no dagboek entries), ``get_stageoverzicht_context``
    previously raised ``ColumnNotFoundError`` because ``pl.DataFrame([])`` creates a schema-less
    DataFrame on which ``group_by`` cannot find any column.  The fix adds an early return.
    """
    internship = MagicMock()
    internship.timesheets.all.return_value = []

    result = get_stageoverzicht_context(internship, MINIMAL_STAGEOVERZICHT_CONFIG)

    assert result["stageoverzicht"] == []
    assert result["ignored_activities"] == 0
    assert "stoornissen" in result
    assert "column_keys" in result
    assert "footer_totals" in result
    assert "footer_percentages" in result


def test_get_stageoverzicht_context_timesheets_without_dagboek_entries():
    """Regressions test for METIS-BACKEND-6M — timesheets present but dagboek is empty.

    When timesheets exist but contain no dagboek entries (or all entries lack beginuur/einduur),
    rows stays empty and the function must return an empty stageoverzicht without raising.
    """
    timesheet = MagicMock()
    timesheet.duration = "00:00"
    timesheet.data = {"dagboek": []}  # present but no entries

    internship = MagicMock()
    internship.timesheets.all.return_value = [timesheet]

    result = get_stageoverzicht_context(internship, MINIMAL_STAGEOVERZICHT_CONFIG)

    assert result["stageoverzicht"] == []
