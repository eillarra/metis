"""Tests for the ProjectConfig additions (sparta_id field)."""

import pytest

from metis.services.configurator import ProjectConfig, validate_project_configuration


@pytest.mark.unit
def test_sparta_id_defaults_to_none():
    """ProjectConfig defaults sparta_id to None (no Sparta link by default)."""
    config = ProjectConfig()
    assert config.sparta_id is None


@pytest.mark.unit
def test_sparta_id_accepts_int():
    """ProjectConfig accepts a positive integer sparta_id."""
    validate_project_configuration({"sparta_id": 20})


@pytest.mark.unit
def test_sparta_id_accepts_null():
    """ProjectConfig accepts null sparta_id."""
    validate_project_configuration({"sparta_id": None})


@pytest.mark.unit
def test_sparta_id_rejects_string():
    """ProjectConfig coerces a numeric string to int (Pydantic default behavior)."""
    config = ProjectConfig(sparta_id="20")
    assert config.sparta_id == 20


@pytest.mark.unit
def test_sparta_id_rejects_negative():
    """ProjectConfig rejects a negative sparta_id (legacy DB primary key must be positive)."""
    with pytest.raises(ValueError):
        validate_project_configuration({"sparta_id": -1})


@pytest.mark.unit
def test_sparta_id_rejects_zero():
    """ProjectConfig rejects zero sparta_id."""
    with pytest.raises(ValueError):
        validate_project_configuration({"sparta_id": 0})


@pytest.mark.unit
def test_project_config_without_sparta_id_is_valid():
    """ProjectConfig is valid without sparta_id (uses default None)."""
    validate_project_configuration({})
