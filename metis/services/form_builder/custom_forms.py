from collections.abc import Generator
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from metis.utils.html import sanitize


class Translation(BaseModel):
    """A translation for a field label or description."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    nl: str
    en: str


class Rule(BaseModel):
    """A rule to show or hide a fieldset."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    field: str
    type: Literal["equals", "not_equals", "contains", "not_contains", "is_empty", "is_not_empty"]
    value: str | int | bool | None = None


class FieldValidation(BaseModel):
    """A validation rule for comparing time/date fields."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    type: Literal["gt", "gte", "lt", "lte"]
    field: str


class FieldOption(BaseModel):
    """An option for a choice field."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    value: str | int
    label: Translation


class FormField(BaseModel):
    """A field in a form."""

    model_config = ConfigDict(validate_default=True)

    type: str
    code: str
    label: Translation
    required: bool = False
    collapsed: bool = False
    validation: FieldValidation | None = None


class InputField(FormField):
    """An input field in a form."""

    type: Literal["text", "textarea", "number", "date", "time", "datetime", "email", "tel", "url"]
    mask: str | None = None
    placeholder: Translation | None = None


class ChoiceField(FormField):
    """A choice field in a form."""

    type: Literal["select", "option_group"]
    options: list[FieldOption]
    multiple: bool = False
    other_option: str | None = None
    other_label: Translation | None = None

    @field_validator("options")
    def validate_options(cls, v):
        """Validate options checking for duplicate option values."""
        values = set()
        for option in v:
            if option.value in values:
                raise ValueError(f"Duplicate option value `{option.value}`")
            values.add(option.value)
        return v


class GridField(FormField):
    """A grid field in a form."""

    type: Literal["option_grid"]
    options: list[FieldOption]
    rows: list[FieldOption]
    multiple: bool = True

    @property
    def all_options(self) -> list[str]:
        """Get all possible options for this grid field for multiple choices."""
        return [f"{row.value}_{option.value}" for row in self.rows for option in self.options]


class CompositeField(FormField):
    """A composite field that contains multiple other fields."""

    type: Literal["composite"]
    fields: list[InputField | ChoiceField]


class Fieldset(BaseModel):
    """A fieldset in a form."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    fields: list[InputField | ChoiceField | GridField | CompositeField]
    legend: Translation | None = None
    description: Translation | None = None
    rule: Rule | None = None

    def is_visible_for(self, data: dict) -> bool:
        """Given a data dict, check if this fieldset should be visible."""
        if not self.rule:
            return True
        value = data.get(self.rule.field)
        rule_type = self.rule.type
        if rule_type == "equals":
            return value == self.rule.value
        elif rule_type == "not_equals":
            return value != self.rule.value
        elif rule_type == "contains":
            return (isinstance(value, list) and self.rule.value in value) or (
                isinstance(value, str) and str(self.rule.value) in value
            )
        elif rule_type == "not_contains":
            return not (
                (isinstance(value, list) and self.rule.value in value)
                or (isinstance(value, str) and str(self.rule.value) in value)
            )
        elif rule_type == "is_empty":
            return not value
        elif rule_type == "is_not_empty":
            return bool(value)
        return True


class CustomForm(BaseModel):
    """A custom form."""

    model_config = ConfigDict(extra="forbid", validate_default=True)

    title: Translation | None = None
    task_cta: Translation | None = None
    description: Translation | None = None
    fieldsets: list[Fieldset]

    @field_validator("fieldsets")
    def validate_fieldsets(cls, v):
        """Validate fieldsets checking for duplicate field codes."""
        codes = set()
        for fieldset in v:
            for field in fieldset.fields:
                if field.code in codes:
                    raise ValueError(f"Duplicate field code `{field.code}`")
                codes.add(field.code)
        return v

    def get_fields(self) -> Generator[FormField]:
        """Get all fields in this form."""
        for fieldset in self.fieldsets:
            yield from fieldset.fields


def validate_form_definition(definition: dict) -> CustomForm:
    """Validate a form definition."""
    try:
        return CustomForm(**definition)
    except (TypeError, ValidationError) as exc:
        raise ValueError(exc) from exc


def validate_form_response(form_definition: dict, data: dict) -> dict:
    """Validate form data against a form definition.

    Fields and options that were taken out of the definition after the response was
    stored are dropped, so an existing response does not get stuck on them. Whatever is
    left still has to be valid: a required field that only held removed values is still
    refused, as is a value of a type the form does not accept.

    :param form_definition: The definition of the form to validate against.
    :param data: The response data.
    :returns: The validated data, without the values that no longer exist.
    :raises ValueError: If the data is not a dict, misses a required field, or holds a
        value of a type the form does not accept.
    """
    form = validate_form_definition(form_definition)

    if not isinstance(data, dict):
        raise ValueError("Response data should be a dict")

    # Normalise the values first: which fieldset is shown depends on them, so a stale
    # value must not decide whether the data of a fieldset is kept.
    data = _drop_removed_values(form, data)
    fieldsets = [fieldset for fieldset in form.fieldsets if fieldset.is_visible_for(data)]
    data = _keep_visible_fields(fieldsets, data)

    for fieldset in fieldsets:
        for field in fieldset.fields:
            if field.required and (field.code not in data or not data[field.code]):
                raise ValueError(f"Missing required field `{field.code}`")

    for fieldset in fieldsets:
        for field in fieldset.fields:
            if field.type == "composite":
                for subfield in field.fields:
                    _validate_field(subfield, data)
            else:
                _validate_field(field, data)

    # clean data for XSS attacks
    # users normally shouldn't be able to enter HTML, but we can't be sure
    # TODO: if we expect HTML, we should create a valid field type for it

    return _sanitize_html(data)


def _drop_removed_values(form: CustomForm, data: dict) -> dict:
    """Drop the fields and the option values that are no longer in the form.

    A form can be edited after a response was stored: a field or one of its options can
    be taken out. Keeping that data would make the response impossible to save, so it is
    dropped instead.

    :param form: The form the response is for.
    :param data: The response data.
    :returns: A copy of the data, without the values that no longer exist.
    """
    cleaned = {}

    for fieldset in form.fieldsets:
        for field in fieldset.fields:
            if field.code not in data:
                continue

            cleaned[field.code] = _drop_removed_options(field, data[field.code])

            if isinstance(field, ChoiceField) and field.other_option:
                other_code = f"{field.code}__{field.other_option}"
                selected = cleaned[field.code]
                # The free text belongs to the option: without it, it is dead data.
                if other_code in data and isinstance(selected, (list, str)) and field.other_option in selected:
                    cleaned[other_code] = data[other_code]

    return cleaned


def _keep_visible_fields(fieldsets: list[Fieldset], data: dict) -> dict:
    """Drop the data of the fields and fieldsets that are not shown.

    :param fieldsets: The fieldsets that are visible for this response.
    :param data: The response data.
    :returns: A copy of the data, without the data of hidden fieldsets.
    """
    kept = {}

    for fieldset in fieldsets:
        for field in fieldset.fields:
            if field.code in data:
                kept[field.code] = data[field.code]

            if isinstance(field, ChoiceField) and field.other_option:
                other_code = f"{field.code}__{field.other_option}"
                if other_code in data:
                    kept[other_code] = data[other_code]

    return kept


def _drop_removed_options(field: FormField, value: object) -> object:
    """Drop the values of a field that are no longer options of that field.

    :param field: The field the value belongs to.
    :param value: The stored value of the field.
    :returns: The value without the options that no longer exist, or the value as it is
        when it does not have the type the field expects (that is refused later on).
    """
    if isinstance(field, ChoiceField):
        options = {option.value for option in field.options}

        if field.multiple:
            if not isinstance(value, list):
                return value
            return [item for item in value if not _is_option_value(item) or item in options]

        # A list or a dict here is a type error, not a stale value: leave it to the
        # validation of the field itself.
        if isinstance(value, (list, dict)) or not value:
            return value
        return value if _is_option_value(value) and value in options else ""

    if isinstance(field, GridField):
        if field.multiple:
            if not isinstance(value, list):
                return value
            allowed = set(field.all_options)
            return [item for item in value if not _is_option_value(item) or item in allowed]

        if not isinstance(value, dict):
            return value

        rows = {row.value for row in field.rows}
        options = {option.value for option in field.options}
        return {
            row: item
            for row, item in value.items()
            if row in rows and (not item or not _is_option_value(item) or item in options)
        }

    return value


def _is_option_value(value: object) -> bool:
    """Whether a value can be an option value of a field.

    :param value: The value to check.
    :returns: True when the value has the type an option value has.
    """
    return isinstance(value, (str, int))


def _validate_field(field: FormField, data: dict) -> None:
    """Validate fields checking for duplicate field codes."""
    if field.type in {"select", "option_group"} and field.code in data:
        options = {option.value for option in field.options}

        if field.multiple:
            _validate_options(options, data, field.code)
        else:
            value = data[field.code]
            # A list or a dict here is a type error, not a stale value; checking it
            # against the options would raise on its unhashable type.
            if isinstance(value, (list, dict)) or (value and value not in options):
                raise ValueError(f"Invalid value `{value}` for field `{field.code}`")

        if field.other_option and field.other_option in data[field.code]:
            other_code = f"{field.code}__{field.other_option}"
            if other_code not in data or not isinstance(data[other_code], str):
                raise ValueError(f"Field `{field.code}__{field.other_option}` should be defined, as a string")

    elif field.type in {"option_grid"} and field.multiple and field.code in data:
        _validate_options(set(field.all_options), data, field.code)

    elif field.type in {"option_grid"} and not field.multiple and field.code in data:
        if field.required and not data[field.code]:
            raise ValueError(f"Missing value for field `{field.code}`")

        if field.required and data[field.code] and not isinstance(data[field.code], dict):
            raise ValueError(f"Field `{field.code}` should be a dict")

        if field.required:
            options = {option.value for option in field.options}

            for row in field.rows:
                value = data[field.code].get(row.value)
                if not value or value not in options:
                    raise ValueError(f"Invalid value `{value}` for field `{field.code}` > `{row.value}`")

    elif field.code in data:
        if not isinstance(data[field.code], str):
            raise ValueError(f"Field `{field.code}` should be a string")


def _validate_options(available_options: set[str], data: dict, field_code: str) -> None:
    """Validate options checking for duplicate option values."""
    if not isinstance(data[field_code], list):
        raise ValueError(f"Field `{field_code}` should be a list")

    for value in data[field_code]:
        if not isinstance(value, (str, int)) or value not in available_options:
            raise ValueError(f"Invalid value `{data[field_code]}` for field `{field_code}`")

    if len(set(data[field_code])) != len(data[field_code]):
        raise ValueError(f"Duplicate values for field `{field_code}`")


def _sanitize_html(data: dict) -> dict:
    for key, value in data.items():
        if isinstance(value, str):
            data[key] = sanitize(value)
        if isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, str):
                    data[key][i] = sanitize(item)
        if isinstance(value, dict):
            data[key] = _sanitize_html(value)
    return data
