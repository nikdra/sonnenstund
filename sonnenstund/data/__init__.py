from __future__ import annotations
from abc import ABC, abstractmethod
from geopandas import GeoDataFrame
from datetime import date
from enum import StrEnum, auto
import pandas as pd
from pyproj import Transformer
from shapely.geometry import Point as ShapelyPoint


class Point:
    """A simple Point class to represent a geographic location with latitude and longitude."""

    def __init__(self, lat: float, lon: float, crs: int = 4326):
        self.lat = lat
        self.lon = lon
        self.crs = crs

    def __repr__(self):
        return f"Point(lat={self.lat}, lon={self.lon}, crs={self.crs})"

    @property
    def lat_lon(self) -> str:
        """Return the latitude and longitude as a comma-separated string."""
        return f"{self.lat},{self.lon}"

    @property
    def gpd_point(self) -> ShapelyPoint:
        """Return the point as a Shapely Point for use with GeoPandas."""
        return ShapelyPoint(self.lon, self.lat)  # GeoPandas expects (lon, lat) order

    def to_crs(self, crs: int) -> Point:
        """Convert the point to a different coordinate reference system (CRS)."""

        transformer = Transformer.from_crs(self.crs, crs, always_xy=True)
        lon, lat = transformer.transform(self.lon, self.lat)
        return Point(lat=lat, lon=lon, crs=crs)


class Parameter(StrEnum):
    """Accepted query parameters for data providers."""

    SUN_HOURS = auto()
    """Number of hours the sun has shined."""


class LocationData(ABC):
    """Abstract base class for location-specific data results."""

    @property
    @abstractmethod
    def df(self) -> pd.DataFrame:
        """Return the data as a pandas DataFrame."""
        raise NotImplementedError("This method must be implemented by subclasses.")

    @property
    @abstractmethod
    def geopandas_df(self) -> GeoDataFrame:
        """Return the data as a GeoPandas GeoDataFrame."""
        raise NotImplementedError("This method must be implemented by subclasses.")


class DataProvider(ABC):
    """Abstract base for data provider implementations."""

    @staticmethod
    @abstractmethod
    def get_historical_location_data(
        time_from: date,
        time_to: date,
        locations: Point | list[Point],
        parameters: Parameter | list[Parameter],
    ) -> LocationData | None:
        """Retrieve all data from a specified location and radius (in km).
        If the radius is None, data from the clostest location to the specified location will be retrieved.
        If there is more than one location specified, the radius will be ignored and only data from the specified locations will be retrieved.

        Args:
            time_from (date): Start of the time range for which data should be retrieved.
            time_to (date): End of the time range for which data should be retrieved.
            locations (Point | list[Point]): List of locations for which data should be retrieved.
            parameters (list[Parameter]): List of parameters for which data should be retrieved.

        Returns:
            LocationData | None: LocationData object containing the retrieved data, or None if no data is available.
        """
        raise NotImplementedError("This method must be implemented by subclasses.")
