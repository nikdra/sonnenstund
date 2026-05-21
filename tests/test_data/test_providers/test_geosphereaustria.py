import sonnenstund.data.providers.geosphereaustria as geosphere_austria
from datetime import date, datetime
from sonnenstund.data import Point, Parameter
import pytest

# TODO modify tests to check for nan values


@pytest.fixture
def location() -> Point:
    return Point(lon=16.35639, lat=48.24861)


@pytest.fixture()
def locations() -> list[Point]:
    return [Point(lon=16.35639, lat=48.24861), Point(lon=16.41944, lat=48.12500)]


@pytest.fixture()
def non_station_location() -> Point:
    return Point(lon=16.366951, lat=48.248621)


def test_get_data_for_locations_multiple(locations: list[Point]):
    data = geosphere_austria._get_data_for_locations(
        locations,
        datetime.combine(date(2020, 1, 1), datetime.min.time()),
        datetime.combine(date(2020, 1, 31), datetime.min.time()),
        [Parameter.SUN_HOURS],
    )
    print(data.df)
    assert len(data.df) == 62
    assert ["date", "geometry", "sun_hours"] == list(data.df.columns)


def test_get_data_for_locations_single(locations: list[Point]):
    location = locations[0]
    data = geosphere_austria._get_data_for_locations(
        [location],
        datetime.combine(date(2020, 1, 1), datetime.min.time()),
        datetime.combine(date(2020, 1, 31), datetime.min.time()),
        [Parameter.SUN_HOURS],
    )
    assert len(data.df) > 0
    assert ["date", "geometry", "sun_hours"] == list(data.df.columns)


def test_get_historical_location_data(location: Point):
    data = geosphere_austria._GeoSphereAustria.get_historical_location_data(
        datetime.combine(date(2020, 1, 1), datetime.min.time()),
        datetime.combine(date(2020, 1, 31), datetime.min.time()),
        location,
        parameters=[Parameter.SUN_HOURS],
    )
    assert len(data.df) == 31
    assert ["date", "geometry", "sun_hours"] == list(data.df.columns)


def test_get_historical_location_data_multiple(locations: list[Point]):
    data = geosphere_austria._GeoSphereAustria.get_historical_location_data(
        datetime.combine(date(2020, 1, 1), datetime.min.time()),
        datetime.combine(date(2020, 1, 31), datetime.min.time()),
        locations,
        parameters=[Parameter.SUN_HOURS],
    )
    assert len(data.df) == 62
    assert ["date", "geometry", "sun_hours"] == list(data.df.columns)


def test_get_historical_location_data_single_parameter(location: Point):
    data = geosphere_austria._GeoSphereAustria.get_historical_location_data(
        datetime.combine(date(2020, 1, 1), datetime.min.time()),
        datetime.combine(date(2020, 1, 31), datetime.min.time()),
        location,
        parameters=Parameter.SUN_HOURS,
    )
    assert len(data.df) == 31
    assert ["date", "geometry", "sun_hours"] == list(data.df.columns)


def test_get_historical_location_data_multiple_single_parameter(locations: list[Point]):
    data = geosphere_austria._GeoSphereAustria.get_historical_location_data(
        datetime.combine(date(2020, 1, 1), datetime.min.time()),
        datetime.combine(date(2020, 1, 31), datetime.min.time()),
        locations,
        parameters=Parameter.SUN_HOURS,
    )
    assert len(data.df) == 62
    assert ["date", "geometry", "sun_hours"] == list(data.df.columns)


def test_get_historical_location_data_empty_locations():
    try:
        geosphere_austria._GeoSphereAustria.get_historical_location_data(
            date(2020, 1, 1),
            date(2020, 1, 31),
            [],
            parameters=[Parameter.SUN_HOURS],
        )
    except ValueError as e:
        assert str(e) == "Location list cannot be empty."
    else:
        assert False, "Expected ValueError was not raised."


def test_get_historical_location_data_empty_parameters():
    try:
        geosphere_austria._GeoSphereAustria.get_historical_location_data(
            date(2020, 1, 1),
            date(2020, 1, 31),
            [Point(lon=16.35639, lat=48.24861)],
            parameters=[],
        )
    except ValueError as e:
        assert str(e) == "Parameter list cannot be empty."
    else:
        assert False, "Expected ValueError was not raised."
