import pytest
import responses

from metis.services.mapbox import Mapbox, MapboxFeature


@pytest.fixture
def mock_mapbox_token(monkeypatch):
    """Mock the MAPBOX_TOKEN environment variable."""
    monkeypatch.setenv("MAPBOX_TOKEN", "test_token_123")


@pytest.fixture
def mock_feature_data():
    """Return mock feature data."""
    return {
        "place_name": "Rue de la Loi 16, 1000 Brussels, Belgium",
        "geometry": {"coordinates": [4.367076, 50.847357]},
        "context": [
            {"id": "postcode.123", "text": "1000"},
            {"id": "place.456", "text": "Brussels"},
            {"id": "region.789", "text": "Brussels Capital", "short_code": "BE-BRU"},
            {"id": "country.999", "text": "Belgium", "short_code": "be"},
        ],
    }


@pytest.fixture
def feature(mock_feature_data):
    """Return a MapboxFeature instance."""
    return MapboxFeature(mock_feature_data)


def test_mapbox_feature_properties(feature):
    """Test that MapboxFeature properties are correct."""
    assert str(feature) == "Rue de la Loi 16, 1000 Brussels, Belgium"
    assert feature.address == "Rue de la Loi 16"
    assert feature.full_address == "Rue de la Loi 16, 1000 Brussels, Belgium"
    assert feature.city == "Brussels"
    assert feature.postcode == "1000"
    assert feature.region["text"] == "Brussels Capital"
    assert feature.country["text"] == "Belgium"
    assert feature.coordinates == [4.367076, 50.847357]
    assert feature.latitude == 50.847357
    assert feature.longitude == 4.367076


def test_mapbox_feature_to_dict(feature, mock_feature_data):
    """Test that MapboxFeature.to_dict() returns the raw feature data."""
    assert feature.to_dict() == mock_feature_data


@responses.activate
def test_mapbox_geocode_success():
    """Test that geocoding a valid address returns a MapboxFeature."""
    address = "Rue de la Loi 16, Brussels"
    responses.add(
        responses.GET,
        "https://api.mapbox.com/geocoding/v5/mapbox.places/Rue%20de%20la%20Loi%2016,%20Brussels.json",
        match_querystring=False,
        json={"features": [{"place_name": "Rue de la Loi 16, 1000 Brussels, Belgium"}]},
        status=200,
    )

    with Mapbox() as mapbox:
        result = mapbox.geocode(address)
        assert result is not None
        assert isinstance(result, MapboxFeature)


@responses.activate
def test_mapbox_geocode_no_results():
    """Test that geocoding a nonexistent address returns None."""
    address = "NonexistentAddress123"
    responses.add(
        responses.GET,
        "https://api.mapbox.com/geocoding/v5/mapbox.places/NonexistentAddress123.json",
        match_querystring=False,
        json={"features": []},
        status=200,
    )

    with Mapbox() as mapbox:
        result = mapbox.geocode(address)
        assert result is None


@responses.activate
def test_mapbox_geocode_api_error():
    """Test that an API error raises an exception."""
    address = "Test Address"
    responses.add(
        responses.GET,
        "https://api.mapbox.com/geocoding/v5/mapbox.places/Test%20Address.json",
        match_querystring=False,
        status=500,
    )

    with Mapbox() as mapbox, pytest.raises(Exception, match="Mapbox API error"):
        mapbox.geocode(address)
