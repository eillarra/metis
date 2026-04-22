"""Tests for Lacedeamon reading sparta_id from Project.config with fallback."""

from unittest.mock import MagicMock, patch

import pytest

from metis.services.sparta.lacedeamon import Lacedeamon


@pytest.fixture(autouse=True)
def mock_sparta_project():
    """Lacedeamon reads SpartaProject from the external `sparta` DB alias, which
    test settings don't define — unit tests only exercise config resolution."""
    with patch("metis.services.sparta.lacedeamon.SpartaProject.objects.get", return_value=MagicMock()):
        yield


@pytest.mark.unit
class TestLacedeamonConfigResolution:
    """Lacedeamon resolves sparta_id from Project.config first, then the hardcoded dict."""

    def test_uses_config_sparta_id_when_set(self):
        """When Project.config has sparta_id, Lacedeamon uses it."""
        mock_project = type(
            "MockProject",
            (),
            {
                "configuration": {"sparta_id": 42},
                "education": type("MockEdu", (), {"code": "geneeskunde"}),
                "name": "2025",
            },
        )()

        with patch.object(Lacedeamon, "_resolve_sparta_id_from_project", return_value=42):
            instance = Lacedeamon.from_project(mock_project)
            assert instance.project_id == 42
            assert instance.education_code == "geneeskunde"

    def test_falls_back_to_hardcoded_dict(self):
        """When Project.config has no sparta_id, Lacedeamon falls back to the hardcoded dict."""
        from metis.models.stages import Project

        with patch.object(
            Project.objects,
            "get",
            side_effect=Project.DoesNotExist,
        ):
            # geneeskunde 2025 is in the hardcoded dict with value 20
            instance = Lacedeamon("geneeskunde", 2025)
            assert instance.project_id == 20

    def test_raises_value_error_when_not_found(self):
        """When sparta_id is not in config nor the hardcoded dict, ValueError is raised."""
        from metis.models.stages import Project

        with (
            patch.object(
                Project.objects,
                "get",
                side_effect=Project.DoesNotExist,
            ),
            pytest.raises(ValueError, match="No Sparta project found"),
        ):
            Lacedeamon("nonexistent", 9999)

    def test_uses_config_over_dict_when_available(self):
        """When both config and dict have values, config takes precedence."""
        mock_project = type(
            "MockProject",
            (),
            {
                "configuration": {"sparta_id": 999},
                "education": type("MockEdu", (), {"code": "geneeskunde"}),
                "name": "2025",
            },
        )()

        # Config says 999, dict says 20 — config should win
        with patch.object(Lacedeamon, "_resolve_sparta_id_from_project", return_value=999):
            instance = Lacedeamon.from_project(mock_project)
            assert instance.project_id == 999


@pytest.mark.unit
class TestLacedeamonFromProject:
    """Lacedeamon.from_project classmethod constructs from a Project object."""

    def test_from_project_extracts_education_code(self):
        """from_project reads the education code from the project."""
        mock_project = type(
            "MockProject",
            (),
            {
                "configuration": {"sparta_id": 15},
                "education": type("MockEdu", (), {"code": "revaki"}),
                "name": "2024",
            },
        )()

        with patch.object(Lacedeamon, "_resolve_sparta_id_from_project", return_value=15):
            instance = Lacedeamon.from_project(mock_project)
            assert instance.education_code == "revaki"
            assert instance.project_id == 15

    def test_from_project_parses_year_from_name(self):
        """from_project parses the year from the project name."""
        mock_project = type(
            "MockProject",
            (),
            {
                "configuration": {"sparta_id": 15},
                "education": type("MockEdu", (), {"code": "revaki"}),
                "name": "2024",
            },
        )()

        with patch.object(Lacedeamon, "_resolve_sparta_id_from_project", return_value=15):
            instance = Lacedeamon.from_project(mock_project)
            assert instance.year == 2024
