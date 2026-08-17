import pytest

from metis.services.configurator import EducationConfig, validate_education_configuration


@pytest.mark.parametrize(
    "config",
    [
        True,
        {"unknown_key": "unknown_value"},
        {"project_text_types": ["one", "two", "three"]},
        {
            "project_text_types": [
                {
                    "code": "one",
                    "name_nl": "Een",
                    "name_en": "One",
                }
            ]
        },
        {
            "project_text_types": [
                {
                    "code": "project.internship_agreement",
                },
                {
                    "code": "project.privacy_agreement",
                },
            ]
        },
        {
            "unknown_key": "unknown_value",
            "project_text_types": [
                {
                    "code": "project.internship_agreement",
                    "name": {"nl": "Stageovereenkomst", "en": "Internship agreement"},
                },
                {
                    "code": "project.privacy_agreement",
                    "name": {"nl": "Privacy verklaring", "en": "Privacy agreement"},
                },
            ],
        },
    ],
)
@pytest.mark.unit
def test_config_is_invalid(config):
    """Test that an invalid configuration raises a ValueError."""
    with pytest.raises(ValueError):
        validate_education_configuration(config)


@pytest.mark.parametrize(
    "config",
    [
        {
            "project_text_types": [
                {
                    "code": "project.internship_agreement",
                    "title": {"nl": "Stageovereenkomst", "en": "Internship agreement"},
                },
                {
                    "code": "project.privacy_agreement",
                    "title": {"nl": "Privacy verklaring", "en": "Privacy agreement"},
                },
            ]
        },
    ],
)
@pytest.mark.unit
def test_config_valid(config):
    """Test that a valid configuration does not raise an exception."""
    validate_education_configuration(config)


@pytest.mark.unit
def test_generated_document_types_defaults_to_empty():
    """EducationConfig defaults generated_document_types to an empty list."""
    config = EducationConfig(
        project_text_types=[
            {"code": "project.internship_agreement", "title": {"nl": "X", "en": "X"}},
            {"code": "project.privacy_agreement", "title": {"nl": "Y", "en": "Y"}},
        ]
    )
    assert config.generated_document_types == []


@pytest.mark.unit
def test_generated_document_types_valid():
    """A valid generated_document_types list is accepted."""
    validate_education_configuration(
        {
            "project_text_types": [
                {"code": "project.internship_agreement", "title": {"nl": "X", "en": "X"}},
                {"code": "project.privacy_agreement", "title": {"nl": "Y", "en": "Y"}},
            ],
            "generated_document_types": [
                {
                    "code": "affiche",
                    "title": {"nl": "Affiche", "en": "Poster"},
                    "template": "pdfs/_custom/geneeskunde/internship_affiche.html",
                },
                {
                    "code": "infofiche_student",
                    "title": {"nl": "Infofiche stagiair", "en": "Student info sheet"},
                },
            ],
        }
    )


@pytest.mark.unit
def test_generated_document_types_rejects_unknown_keys():
    """An unknown key in a generated_document_types entry is rejected (extra='forbid')."""
    with pytest.raises(ValueError):
        validate_education_configuration(
            {
                "project_text_types": [
                    {"code": "project.internship_agreement", "title": {"nl": "X", "en": "X"}},
                    {"code": "project.privacy_agreement", "title": {"nl": "Y", "en": "Y"}},
                ],
                "generated_document_types": [
                    {"code": "affiche", "title": {"nl": "A", "en": "A"}, "bogus": True},
                ],
            }
        )


@pytest.mark.unit
def test_generated_document_types_requires_title():
    """A generated_document_types entry without a title is rejected."""
    with pytest.raises(ValueError):
        validate_education_configuration(
            {
                "project_text_types": [
                    {"code": "project.internship_agreement", "title": {"nl": "X", "en": "X"}},
                    {"code": "project.privacy_agreement", "title": {"nl": "Y", "en": "Y"}},
                ],
                "generated_document_types": [
                    {"code": "affiche"},
                ],
            }
        )


@pytest.mark.unit
def test_new_flags_default_values():
    """New EducationConfig flags have the expected defaults."""
    config = EducationConfig(
        project_text_types=[
            {"code": "project.internship_agreement", "title": {"nl": "X", "en": "X"}},
            {"code": "project.privacy_agreement", "title": {"nl": "Y", "en": "Y"}},
        ]
    )
    assert config.allow_preplanning_without_place is False
    assert config.allow_sparta_link is False
    assert config.populate_tops_skip_lists is True


@pytest.mark.unit
def test_new_flags_accept_explicit_values():
    """New EducationConfig flags accept explicit values in config JSON."""
    validate_education_configuration(
        {
            "project_text_types": [
                {"code": "project.internship_agreement", "title": {"nl": "X", "en": "X"}},
                {"code": "project.privacy_agreement", "title": {"nl": "Y", "en": "Y"}},
            ],
            "allow_preplanning_without_place": True,
            "allow_sparta_link": True,
            "populate_tops_skip_lists": False,
        }
    )


@pytest.mark.unit
def test_new_flags_reject_unknown_keys():
    """Unknown keys in EducationConfig are rejected (extra='forbid')."""
    with pytest.raises(ValueError):
        validate_education_configuration(
            {
                "project_text_types": [
                    {"code": "project.internship_agreement", "title": {"nl": "X", "en": "X"}},
                    {"code": "project.privacy_agreement", "title": {"nl": "Y", "en": "Y"}},
                ],
                "unknown_flag": True,
            }
        )
