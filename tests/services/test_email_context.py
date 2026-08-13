"""Tests for the EmailContextSchema registry and template validation."""

import pytest

from metis.services.email_context import (
    EMAIL_PLAN_SCHEMAS,
    EMAIL_TEMPLATE_SCHEMAS,
    GENERIC_SCHEMA,
    QUESTIONING_SCHEMAS,
    MissingContextKeyError,
    assert_required_keys,
    parse_file_type_codes,
    parse_template_tags,
    resolve_plan_schema,
    resolve_questioning_schema,
    resolve_template_schema,
    validate_template,
)


class TestSchemaResolution:
    def test_resolve_known_template_code(self):
        schema = resolve_template_schema("internship.approve")
        assert schema.kind == "internship.approve"
        assert "internship" in schema.available_keys
        assert "project" in schema.available_keys
        assert "internship" in schema.required_keys

    def test_resolve_unknown_template_code_falls_back_to_generic(self):
        schema = resolve_template_schema("unknown.code")
        assert schema.kind == "generic"
        assert schema.available_keys == GENERIC_SCHEMA.available_keys

    def test_resolve_none_template_code_falls_back_to_generic(self):
        schema = resolve_template_schema(None)
        assert schema.kind == "generic"

    def test_resolve_known_plan_target_type(self):
        schema = resolve_plan_schema("students_with_internship")
        assert schema.kind == "plan.students_with_internship"
        assert "internship" in schema.available_keys

    def test_resolve_known_questioning_target_group(self):
        schema = resolve_questioning_schema("students")
        assert schema.kind == "questioning.students"
        assert "questioning" in schema.available_keys
        assert "student" in schema.required_keys

    def test_generic_schema_covers_kitchen_sink_keys(self):
        """Generic schema must list every key get_preview_context can set."""
        expected = {
            "project",
            "education",
            "internship",
            "period",
            "student",
            "user",
            "project_place",
            "place",
            "contact",
            "questioning",
            "evaluation",
            "evaluation_period",
            "form_url",
            "base_url",
        }
        assert expected.issubset(set(GENERIC_SCHEMA.available_keys))


class TestTagParsing:
    def test_parse_template_tags_extracts_top_level_keys(self):
        body = "Hello {{ user.first_name }}, your internship {{ internship.start_date }} is set. {{ user.email }}"
        assert parse_template_tags(body) == ["internship", "user"]

    def test_parse_template_tags_ignores_plain_text(self):
        assert parse_template_tags("no tags here") == []

    def test_parse_file_type_codes_get_shared_url(self):
        body = "See {{ project.get_shared_url_stagegids }} and {{ internship.get_shared_url_risicoanalyse }}"
        assert parse_file_type_codes(body, "get_shared_url_") == ["risicoanalyse", "stagegids"]

    def test_parse_file_type_codes_get_shared_document_url(self):
        body = "Get {{ internship.get_shared_document_url_CERTIFICATE }}"
        assert parse_file_type_codes(body, "get_shared_document_url_") == ["CERTIFICATE"]


class TestValidateTemplate:
    def test_valid_template_no_warnings(self):
        schema = resolve_template_schema("internship.approve")
        body = "Hello {{ user.first_name }}, {{ internship.start_date }}"
        assert validate_template(body, schema) == []

    def test_unavailable_key_warns(self):
        """form_url is not in the internship schema, so it warns."""
        schema = resolve_template_schema("internship.approve")
        body = "Fill the form: {{ form_url }}"
        warnings = validate_template(body, schema)
        assert any("form_url" in w for w in warnings)

    def test_missing_project_file_type_warns(self):
        schema = resolve_template_schema("internship.approve")
        body = "See {{ internship.get_shared_url_risicoanalyse }}"
        warnings = validate_template(body, schema, project_file_type_codes=[], places_file_type_codes=[])
        assert any("risicoanalyse" in w for w in warnings)

    def test_present_project_file_type_no_warning(self):
        schema = resolve_template_schema("internship.approve")
        body = "See {{ internship.get_shared_url_risicoanalyse }}"
        warnings = validate_template(body, schema, project_file_type_codes=[], places_file_type_codes=["risicoanalyse"])
        assert warnings == []

    def test_internship_template_warns_for_missing_project_file_type(self):
        """An internship template also has project available, so project file-type tags are checked."""
        schema = resolve_template_schema("internship.approve")
        body = "See {{ project.get_shared_url_stagegids }}"
        warnings = validate_template(body, schema, project_file_type_codes=[])
        assert any("stagegids" in w for w in warnings)

    def test_internship_template_project_file_type_present_no_warning(self):
        schema = resolve_template_schema("internship.approve")
        body = "See {{ project.get_shared_url_stagegids }}"
        warnings = validate_template(body, schema, project_file_type_codes=["stagegids"])
        assert warnings == []

    def test_missing_document_type_warns_when_internship_available(self):
        schema = resolve_template_schema("internship.approve")
        body = "Get {{ internship.get_shared_document_url_CERTIFICATE }}"
        warnings = validate_template(body, schema, document_type_codes=[])
        assert any("CERTIFICATE" in w for w in warnings)

    def test_schema_without_project_or_internship_skips_file_type_checks(self):
        # automate.emails.bouncing exposes contact/place/user/education/base_url but
        # neither project nor internship, so file-type checks are skipped.
        schema = resolve_template_schema("automate.emails.bouncing")
        body = "Hi {{ contact.first_name }}"
        warnings = validate_template(body, schema, project_file_type_codes=[])
        assert warnings == []


class TestRegistryCoverage:
    def test_all_template_schemas_have_consistent_fields(self):
        for code, schema in EMAIL_TEMPLATE_SCHEMAS.items():
            assert schema.kind == code
            assert schema.required_keys, f"{code} should declare required_keys"
            assert all(k in schema.available_keys for k in schema.required_keys), (
                f"{code}: required_keys must be subset of available_keys"
            )

    def test_all_plan_schemas_have_consistent_fields(self):
        for _target_type, schema in EMAIL_PLAN_SCHEMAS.items():
            assert schema.kind.startswith("plan.")
            assert all(k in schema.available_keys for k in schema.required_keys)

    def test_all_questioning_schemas_have_questioning_key(self):
        """Questioning emails always expose the questioning context and require it."""
        for schema in QUESTIONING_SCHEMAS.values():
            assert "questioning" in schema.available_keys
            assert "questioning" in schema.required_keys


class TestAssertRequiredKeys:
    def test_passes_when_all_required_keys_present(self):
        schema = resolve_template_schema("internship.approve")
        assert_required_keys(schema, {"internship": object(), "user": object()})

    def test_raises_when_required_key_missing(self):
        schema = resolve_template_schema("internship.approve")
        with pytest.raises(MissingContextKeyError):
            assert_required_keys(schema, {"user": object()})

    def test_raises_when_required_key_none(self):
        schema = resolve_template_schema("internship.approve")
        with pytest.raises(MissingContextKeyError):
            assert_required_keys(schema, {"internship": None, "user": object()})

    def test_message_lists_missing_keys(self):
        schema = resolve_template_schema("internship.approve")
        with pytest.raises(MissingContextKeyError) as exc_info:
            assert_required_keys(schema, {})
        assert "internship" in str(exc_info.value)
        assert "user" in str(exc_info.value)
