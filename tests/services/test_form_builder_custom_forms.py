import pytest

from metis.services.form_builder.custom_forms import validate_form_definition, validate_form_response
from tests._fixtures.forms import get_audiology_place_form, get_logopedics_place_form


@pytest.fixture
def form_definition():
    """Return a form definition for the audiology place form."""
    return get_audiology_place_form()


@pytest.mark.parametrize(
    "definition",
    [
        True,
        {"unknown_key": "unknown_value"},
        {
            "fieldsets": [
                {
                    "fields": [
                        {
                            "type": "text",
                            "code": "first_name",
                            "label": "invalid label",
                            "required": True,
                        },
                    ],
                },
            ]
        },
        {
            "fieldsets": [
                {
                    "fields": [
                        {
                            "type": "invalid_type",
                            "code": "first_name",
                            "label": {"nl": "Voornaam", "en": "First name"},
                            "required": True,
                        },
                    ],
                },
            ]
        },
        {
            "fieldsets": [
                {
                    "fields": [
                        {
                            "type": "text",
                            "code": "duplicate_code",
                            "label": {"nl": "Voornaam", "en": "First name"},
                            "required": True,
                        },
                        {
                            "type": "text",
                            "code": "duplicate_code",
                            "label": {"nl": "Acternaam", "en": "Last name"},
                        },
                    ],
                },
            ]
        },
        {
            "fieldsets": [
                {
                    "fields": [
                        {
                            "type": "select",
                            "code": "colors",
                            "label": {"nl": "Kleuren", "en": "Colors"},
                            "options": [
                                {"value": "red", "label": {"nl": "Rood", "en": "Red"}},
                                {"value": "red", "label": {"nl": "Groen", "en": "Green"}},
                            ],
                        },
                    ],
                },
            ]
        },
        {
            "fieldsets": [
                {
                    "fields": [
                        {
                            "type": "text",
                            "code": "colors",
                            "multiple": True,
                            "options": [
                                {"value": 1, "label": {"nl": "Rood", "en": "Red"}},
                                {"value": 2, "label": {"nl": "Groen", "en": "Green"}},
                            ],
                        },
                    ],
                },
            ]
        },
    ],
)
@pytest.mark.unit
def test_definition_is_invalid(definition):
    """Test that an invalid form definition raises a ValueError."""
    with pytest.raises(ValueError):
        validate_form_definition(definition)


@pytest.mark.parametrize(
    "definition",
    [
        {
            "fieldsets": [
                {
                    "fields": [
                        {
                            "type": "text",
                            "code": "first_name",
                            "label": {"nl": "Voornaam", "en": "First name"},
                            "required": True,
                        },
                    ],
                },
            ]
        },
        get_audiology_place_form(),
        get_logopedics_place_form(),
    ],
)
@pytest.mark.unit
def test_definition_valid(definition):
    """Test that a valid form definition doesn't raise an exception."""
    validate_form_definition(definition)


@pytest.mark.parametrize(
    "definition",
    [
        {
            "fieldsets": [
                {
                    "fields": [
                        {
                            "type": "text",
                            "code": "first_name",
                            "label": {"nl": "Voornaam", "en": "First name"},
                            "required": True,
                        },
                    ],
                },
            ]
        },
    ],
)
@pytest.mark.unit
def test_get_fields(definition):
    """Test that a valid form definition doesn't raise an exception."""
    form = validate_form_definition(definition)
    assert list(form.get_fields()) == list(form.fieldsets[0].fields)


@pytest.mark.parametrize(
    "data",
    [
        True,
        {"unknown_key": "unknown_value"},
        {"klinische_activiteiten": "not_a_list"},
        {"klinische_activiteiten": ["oaes", "unknown_value"]},
        {"bereikbaarheid": ["not_multiple"]},
        {"uurroster": "required_but_list"},
        {"uurroster": []},
        {"uurroster": ["required_and_valid_value"]},
        # the next one is valid, but we still miss the required field "uurroster"
        {"klinische_activiteiten": ["oaes", "aep"]},
        # if other is selected, we need to set a value
        {"uurroster": ["maandag_VM"], "klinische_activiteiten": ["oaes", "aep", "other"]},
        # and it should be a list, when choice is multiple
        {"uurroster": ["maandag_VM"], "klinische_activiteiten": "oaes"},
        {"uurroster": ["maandag_VM"], "klinische_activiteiten": ["oaes", "oaes"]},
        {"uurroster": ["maandag_VM", "maandag_VM"]},
        {"uurroster": "maandag_VM"},
        {"uurroster": ["maandag_VM"], "voorkennis": ["not_a_string"]},
        # a list where a single choice is expected, instead of crashing on its unhashable type
        {"uurroster": ["maandag_VM"], "bereikbaarheid": ["not_multiple"]},
        # an unhashable option value, instead of crashing on its unhashable type
        {"uurroster": ["maandag_VM"], "klinische_activiteiten": [{"not": "hashable"}]},
    ],
)
@pytest.mark.unit
def test_response_is_invalid(form_definition, data):
    """Test that an invalid form response raises a ValueError."""
    with pytest.raises(ValueError):
        validate_form_response(form_definition, data)


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        # a field that was taken out of the definition
        ({"uurroster": ["maandag_VM"], "removed_field": "value"}, {"uurroster": ["maandag_VM"]}),
        # an option that was taken out of a multiple choice field
        (
            {"uurroster": ["maandag_VM"], "klinische_activiteiten": ["oaes", "removed_option"]},
            {"uurroster": ["maandag_VM"], "klinische_activiteiten": ["oaes"]},
        ),
        # an option that was taken out of a single choice field
        (
            {"uurroster": ["maandag_VM"], "bereikbaarheid": "removed_option"},
            {"uurroster": ["maandag_VM"], "bereikbaarheid": ""},
        ),
        # a row that was taken out of a grid
        ({"uurroster": ["maandag_VM", "zondag_VM"]}, {"uurroster": ["maandag_VM"]}),
        # the free text of an "other" option of a field that was taken out
        (
            {"uurroster": ["maandag_VM"], "removed_field__other": "text"},
            {"uurroster": ["maandag_VM"]},
        ),
    ],
)
@pytest.mark.unit
def test_response_drops_values_that_no_longer_exist(form_definition, data, expected):
    """Test that data of removed fields and options is dropped, not refused."""
    assert validate_form_response(form_definition, data) == expected


@pytest.mark.unit
def test_response_drops_a_grid_option_that_was_removed(form_definition):
    """Test that a grid option that was taken out of the form is dropped."""
    grid = form_definition["fieldsets"][1]["fields"][0]
    grid["options"] = [option for option in grid["options"] if option["value"] != "N8"]

    validated = validate_form_response(form_definition, {"uurroster": ["maandag_VM", "dinsdag_N8"]})

    assert validated["uurroster"] == ["maandag_VM"]


@pytest.mark.unit
def test_response_drops_the_free_text_of_an_other_option_that_was_removed(form_definition):
    """Test that the free text of an "other" option is dropped with the option itself."""
    field = form_definition["fieldsets"][0]["fields"][2]
    field["options"] = [option for option in field["options"] if option["value"] != "other"]

    validated = validate_form_response(
        form_definition,
        {
            "uurroster": ["maandag_VM"],
            "klinische_activiteiten": ["oaes", "other"],
            "klinische_activiteiten__other": "left over",
        },
    )

    assert validated == {"uurroster": ["maandag_VM"], "klinische_activiteiten": ["oaes"]}


@pytest.mark.unit
def test_visibility_follows_the_cleaned_values():
    """Test that a removed value does not decide whether the data of a fieldset is kept."""
    definition = {
        "fieldsets": [
            {
                "fields": [
                    {
                        "type": "option_group",
                        "code": "trigger",
                        "label": LABEL,
                        "options": [{"value": "keep", "label": LABEL}],
                    }
                ]
            },
            {
                "rule": {"type": "is_empty", "field": "trigger"},
                "fields": [{"type": "text", "code": "empty_details", "label": LABEL}],
            },
            {
                "rule": {"type": "is_not_empty", "field": "trigger"},
                "fields": [{"type": "text", "code": "filled_details", "label": LABEL}],
            },
        ]
    }

    # `stale` is no longer an option, so the trigger ends up empty: the data of the
    # "filled" fieldset no longer applies, the data of the "empty" one does.
    validated = validate_form_response(definition, {"trigger": "stale", "filled_details": "x", "empty_details": "y"})

    assert validated == {"trigger": "", "empty_details": "y"}


@pytest.mark.unit
def test_response_is_invalid_when_a_required_field_only_holds_removed_options(form_definition):
    """Test that dropping removed options still leaves the required check in place."""
    with pytest.raises(ValueError, match="Missing required field `uurroster`"):
        validate_form_response(form_definition, {"uurroster": ["zondag_VM"]})


@pytest.mark.parametrize(
    "data",
    [
        {"uurroster": ["maandag_VM"]},
        {
            "uurroster": ["maandag_VM"],
            "klinische_activiteiten": ["oaes", "aep", "other"],
            "klinische_activiteiten__other": "some value",
        },
    ],
)
@pytest.mark.unit
def test_response_is_valid(form_definition, data):
    """Test that a valid form response doesn't raise an exception."""
    validate_form_response(form_definition, data)


# ---------------------------------------------------------------------------
# Fieldset.is_visible_for — all rule types
# ---------------------------------------------------------------------------

from metis.services.form_builder.custom_forms import Fieldset, Rule  # noqa: E402


LABEL = {"nl": "L", "en": "L"}
TEXT_FIELD = {"type": "text", "code": "extra", "label": LABEL}


def _fieldset(rule: dict) -> Fieldset:
    return Fieldset(fields=[TEXT_FIELD], rule=Rule(**rule))


@pytest.mark.unit
def test_is_visible_for_equals():
    """Fieldset with 'equals' rule is visible only when values match."""
    fs = _fieldset({"type": "equals", "field": "f", "value": "yes"})
    assert fs.is_visible_for({"f": "yes"}) is True
    assert fs.is_visible_for({"f": "no"}) is False
    # missing field should not raise and should return False
    assert fs.is_visible_for({}) is False


@pytest.mark.unit
def test_is_visible_for_not_equals():
    """Fieldset with 'not_equals' rule is visible when values differ."""
    fs = _fieldset({"type": "not_equals", "field": "f", "value": "yes"})
    assert fs.is_visible_for({"f": "no"}) is True
    assert fs.is_visible_for({"f": "yes"}) is False
    # missing field: None != "yes" → visible
    assert fs.is_visible_for({}) is True


@pytest.mark.unit
def test_is_visible_for_contains():
    """Fieldset with 'contains' rule is visible when the list/string value contains the target."""
    fs = _fieldset({"type": "contains", "field": "tags", "value": "a"})
    assert fs.is_visible_for({"tags": ["a", "b"]}) is True
    assert fs.is_visible_for({"tags": ["b"]}) is False
    assert fs.is_visible_for({"tags": "alpha"}) is True
    assert fs.is_visible_for({"tags": "xyz"}) is False
    assert fs.is_visible_for({}) is False


@pytest.mark.unit
def test_is_visible_for_not_contains():
    """Fieldset with 'not_contains' rule is visible when the value does not contain the target."""
    fs = _fieldset({"type": "not_contains", "field": "tags", "value": "a"})
    assert fs.is_visible_for({"tags": ["b"]}) is True
    assert fs.is_visible_for({"tags": ["a", "b"]}) is False
    assert fs.is_visible_for({}) is True


@pytest.mark.unit
def test_is_visible_for_is_empty():
    """Fieldset with 'is_empty' rule is visible when the field is absent or falsy."""
    fs = _fieldset({"type": "is_empty", "field": "f"})
    assert fs.is_visible_for({}) is True
    assert fs.is_visible_for({"f": ""}) is True
    assert fs.is_visible_for({"f": []}) is True
    assert fs.is_visible_for({"f": "something"}) is False


@pytest.mark.unit
def test_is_visible_for_is_not_empty():
    """Fieldset with 'is_not_empty' rule is visible when the field has a truthy value."""
    fs = _fieldset({"type": "is_not_empty", "field": "f"})
    assert fs.is_visible_for({"f": "something"}) is True
    assert fs.is_visible_for({"f": ["a"]}) is True
    assert fs.is_visible_for({}) is False
    assert fs.is_visible_for({"f": ""}) is False
    assert fs.is_visible_for({"f": []}) is False


@pytest.mark.unit
def test_hidden_fieldsets_skip_required_validation():
    """Required fields in hidden fieldsets must not cause a validation error."""
    definition = {
        "fieldsets": [
            {
                "fields": [{"type": "text", "code": "trigger", "label": LABEL}],
            },
            {
                "rule": {"type": "equals", "field": "trigger", "value": "show"},
                "fields": [{"type": "text", "code": "dependent", "label": LABEL, "required": True}],
            },
        ]
    }
    # fieldset is hidden (trigger != "show") → dependent is not required
    validate_form_response(definition, {"trigger": "hide"})


@pytest.mark.unit
def test_is_visible_for_missing_rule_field_does_not_raise():
    """A rule referencing a field absent from data should not raise KeyError."""
    form = validate_form_definition(
        {
            "fieldsets": [
                {
                    "rule": {"type": "equals", "field": "absent_field", "value": "yes"},
                    "fields": [{"type": "text", "code": "extra", "label": LABEL}],
                }
            ]
        }
    )
    # Should not raise KeyError; the fieldset should simply be hidden.
    assert form.fieldsets[0].is_visible_for({}) is False


@pytest.mark.unit
def test_hidden_fieldset_values_are_dropped():
    """The data of a hidden fieldset is dropped instead of refused."""
    definition = {
        "fieldsets": [
            {"fields": [{"type": "text", "code": "trigger", "label": LABEL}]},
            {
                "rule": {"type": "equals", "field": "trigger", "value": "show"},
                "fields": [{"type": "text", "code": "dependent", "label": LABEL}],
            },
        ]
    }

    assert validate_form_response(definition, {"trigger": "hide", "dependent": "left over"}) == {"trigger": "hide"}


@pytest.mark.unit
def test_required_grid_with_missing_rows_is_refused():
    """A grid that misses a required row is refused with a message, not with a crash."""
    definition = {
        "fieldsets": [
            {
                "fields": [
                    {
                        "type": "option_grid",
                        "code": "grid",
                        "label": LABEL,
                        "multiple": False,
                        "required": True,
                        "options": [{"value": "VM", "label": LABEL}],
                        "rows": [{"value": "maandag", "label": LABEL}],
                    }
                ]
            }
        ]
    }

    with pytest.raises(ValueError):
        validate_form_response(definition, {"grid": {}})
