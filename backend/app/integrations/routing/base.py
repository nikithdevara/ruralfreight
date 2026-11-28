from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class RoutingPoint:
    label: str
    lat: float | None
    lng: float | None


@dataclass(frozen=True)
class DistanceTimeMatrix:
    distances_km: list[list[float]]
    durations_min: list[list[int]]
    provider_name: str
    data_source: str
    is_approximate: bool
    retrieved_at: datetime


class RoutingProvider(ABC):
    @abstractmethod
    def get_matrix(self, points: list[RoutingPoint]) -> DistanceTimeMatrix:
        """Return NxN distance (km) and travel-time (minutes) matrices."""
