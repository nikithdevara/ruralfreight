from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from app.models.trip import TrackingSource


@dataclass(frozen=True)
class TrackingLocationInput:
    lat: float
    lng: float
    recorded_at: datetime
    accuracy_m: float | None = None
    speed_kmh: float | None = None
    heading_deg: float | None = None
    notes: str | None = None


@dataclass(frozen=True)
class TrackingLocationResult:
    lat: float
    lng: float
    accuracy_m: float | None
    speed_kmh: float | None
    heading_deg: float | None
    source: TrackingSource
    is_live_gps: bool
    recorded_at: datetime
    notes: str | None


class TrackingProvider(ABC):
    @abstractmethod
    def normalize_event(self, payload: TrackingLocationInput) -> TrackingLocationResult:
        """Validate and tag a tracking location event with authoritative provenance."""
