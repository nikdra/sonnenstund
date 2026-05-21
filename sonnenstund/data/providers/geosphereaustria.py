"""GeoSphere Austria provider implementation for historical weather data.

This module provides a GeoSphere Austria data provider for retrieving
historical timeseries weather data for one or more locations within Austria.
"""

from typing import Any, Self

import requests
import pandas as pd
import geopandas as gpd
from sonnenstund.data import LocationData, DataProvider, Parameter, Point

from shapely import Point as ShapelyPoint

from datetime import date

from sonnenstund.models.geosphereaustria.model import (
    GeoJSONFeatureParameter,
    TimeseriesGeoJSONSerializer,
)

import logging

logger = logging.getLogger(__name__)

BASE_URL: str = "https://dataset.api.hub.geosphere.at/v1"
"""Base endpoint for GeoSphere Austria dataset API calls."""

PARAMETER_MAPPING: dict[Parameter, str] = {
    Parameter.SUN_HOURS: "SA",
}
"""Mapping from internal Parameter enum values to GeoSphere Austria API parameter codes."""

REVERSE_PARAMETER_MAPPING: dict[str, Parameter] = {
    v: k for k, v in PARAMETER_MAPPING.items()
}
"""Reverse lookup for API parameter codes back to internal Parameter enum values."""

PARAMETER_FUNCTIONS = {
    "SA": lambda x: x / 3600 if x is not None else None,
}
"""Conversion functions for API parameter values to internal units."""


class _GeoSphereAustriaTimeseriesLocationData(LocationData):
    """Historical location data returned by the GeoSphere Austria provider for timeseries queries.

    This class wraps a pandas DataFrame containing returned timeseries data and
    provides accessors for both pandas and GeoPandas representations.
    """

    def __init__(self, data: pd.DataFrame):
        """Initialize the historical location data wrapper.

        Args:
            data (pd.DataFrame): DataFrame containing timeseries data and geometry.
        """
        self.data = data
        super().__init__()

    @property
    def geopandas_df(self) -> gpd.GeoDataFrame:
        """Return the data as a GeoPandas GeoDataFrame."""
        return gpd.GeoDataFrame(self.data)

    @property
    def df(self) -> pd.DataFrame:
        """Return the data as a pandas DataFrame."""
        return self.data

    @classmethod
    def _from_api_response(
        cls, response: TimeseriesGeoJSONSerializer, api_parameters: set[str]
    ) -> Self:
        """Create a location data container from a GeoSphere Austria API response.

        Args:
            response (TimeseriesGeoJSONSerializer): Deserialized GeoJSON timeseries response from the API.
            api_parameters (set[str]): Set of GeoSphere Austria API parameter codes requested.

        Returns:
            Self: Instance containing parsed timeseries data for all returned features.
        """

        def _map_data(parameters: dict[str, GeoJSONFeatureParameter]) -> dict[str, Any]:
            """Map API feature parameters to internal parameter values.

            Args:
                parameters (dict[str, GeoJSONFeatureParameter]): Parameters returned for a single feature.

            Returns:
                dict[str, Any]: Dictionary mapping internal Parameter keys to parsed values.
            """
            data = {}
            for parameter, value in parameters.items():
                data[REVERSE_PARAMETER_MAPPING[parameter]] = [
                    PARAMETER_FUNCTIONS[parameter](v) for v in value.data
                ]
            return data

        dates = [t.date().isoformat() for t in response.timestamps]
        df = pd.DataFrame(
            columns=["date", "geometry"]
            + [REVERSE_PARAMETER_MAPPING[p] for p in api_parameters]
        )
        for feature in response.features:
            geometry = ShapelyPoint(*feature.geometry.coordinates)
            data = _map_data(feature.properties.parameters)
            d = {"date": dates, "geometry": geometry, **data}
            df = pd.concat([df, pd.DataFrame(d)], ignore_index=True)
        return cls(df)


def _get_data_for_locations(
    locations: list[Point], time_from: date, time_to: date, parameters: list[Parameter]
) -> LocationData:
    """Retrieve timeseries data for one or more locations from GeoSphere Austria.

    Args:
        locations (list[Point]): One or more locations to query. Points are expected in WGS84 (EPSG:4326) coordinate reference system (CRS).
        time_from (date): Start of the requested interval.
        time_to (date): End of the requested interval.
        parameters (list[Parameter]): Requested weather parameters.

    Raises:
        ValueError: If any location is outside of the bounding box of Austria, 46.16133 - 49.17754 °N, 9.393909 - 17.38218 °E (EPSG:4326).
        ValueError: If no valid parameters are provided for the GeoSphere Austria API.

    Returns:
        LocationData: Retrieved data container.
    """
    # spartacus-v2-1d-1km
    logger.info(
        f"Retrieving data for locations: {locations} from {time_from} to {time_to} for parameters: {parameters}"
    )
    # check if all locations are within the bounding box of Austria, 46.16133 - 49.17754 °N, 9.393909 - 17.38218 °E (EPSG:4326)
    if any(loc.lat < 46.16133 or loc.lat > 49.17754 for loc in locations):
        logger.error(
            "One or more locations are outside of the bounding box of Austria, 46.16133 - 49.17754 °N, 9.393909 - 17.38218 °E (EPSG:4326)"
        )
        raise ValueError(
            "One or more locations are outside of the bounding box of Austria, 46.16133 - 49.17754 °N, 9.393909 - 17.38218 °E (EPSG:4326)"
        )
    if any(loc.lon < 9.393909 or loc.lon > 17.38218 for loc in locations):
        logger.error(
            "One or more locations are outside of the bounding box of Austria, 46.16133 - 49.17754 °N, 9.393909 - 17.38218 °E (EPSG:4326)"
        )
        raise ValueError(
            "One or more locations are outside of the bounding box of Austria, 46.16133 - 49.17754 °N, 9.393909 - 17.38218 °E (EPSG:4326)"
        )
    # map parameters to API parameters
    mapped_parameters: set[str] = set()
    for p in parameters:
        if p in PARAMETER_MAPPING:
            mapped_parameters.add(PARAMETER_MAPPING[p])
        else:
            logger.info(
                f"Parameter {p} not supported by GeoSphere Austria API, skipping"
            )
    if len(mapped_parameters) == 0:
        raise ValueError("No valid parameters provided for GeoSphere Austria API")
    # construct query URL
    parameters_str = ",".join(mapped_parameters)
    location_str = "&lat_lon=".join(
        [loc.lat_lon for loc in locations]
    )  # lat, lon can be added multiple times to specify multiple locations
    query_url = f"{BASE_URL}/timeseries/historical/spartacus-v2-1d-1km?lat_lon={location_str}&parameters={parameters_str}&start={time_from.isoformat()}&end={time_to.isoformat()}"
    logger.info(f"Querying GeoSphere Austria API with URL: {query_url}")
    r = requests.get(query_url)
    r.raise_for_status()
    response = r.json()
    return _GeoSphereAustriaTimeseriesLocationData._from_api_response(
        TimeseriesGeoJSONSerializer(**response), api_parameters=mapped_parameters
    )


class _GeoSphereAustria(DataProvider):
    """GeoSphere Austria data provider implementation."""

    @staticmethod
    def get_historical_location_data(
        time_from: date,
        time_to: date,
        locations: Point | list[Point],
        parameters: Parameter | list[Parameter],
    ) -> LocationData:
        """Return historical location data for requested locations.

        Args:
            time_from (date): Start of the requested interval.
            time_to (date): End of the requested interval.
            locations (Point | list[Point]): One or more locations to query. Points are expected in WGS84 (EPSG:4326) coordinate reference system (CRS).
            parameters (Parameter | list[Parameter]): Requested weather parameters.

        Raises:
            ValueError: If the location list or parameter list is empty.

        Returns:
            LocationData: Retrieved data container.
        """
        logger.info(
            f"Getting historical location data from GeoSphere Austria API for time range {time_from} to {time_to}, locations: {locations}, parameters: {parameters}"
        )
        if isinstance(locations, Point):
            locations = [locations]
        if isinstance(parameters, Parameter):
            parameters = [parameters]
        if len(locations) == 0:
            raise ValueError("Location list cannot be empty.")
        if len(parameters) == 0:
            raise ValueError("Parameter list cannot be empty.")
        return _get_data_for_locations(locations, time_from, time_to, parameters)
