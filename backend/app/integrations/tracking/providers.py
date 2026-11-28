from app.integrations.tracking.base import TrackingLocationInput, TrackingLocationResult, TrackingProvider
from app.models.trip import TrackingSource


class DriverManualTrackingProvider(TrackingProvider):
    """Driver-triggered manual location event (never classified as live GPS)."""

    def normalize_event(self, payload: TrackingLocationInput) -> TrackingLocationResult:
        return TrackingLocationResult(
            lat=payload.lat,
            lng=payload.lng,
            accuracy_m=payload.accuracy_m,
            speed_kmh=payload.speed_kmh,
            heading_deg=payload.heading_deg,
            source=TrackingSource.DRIVER_MANUAL,
            is_live_gps=False,
            recorded_at=payload.recorded_at,
            notes=payload.notes,
        )


class SimulatedDriverTrackingProvider(TrackingProvider):
    """Simulated tracking provider for MVP testing/demos (never classified as live GPS)."""

    def normalize_event(self, payload: TrackingLocationInput) -> TrackingLocationResult:
        return TrackingLocationResult(
            lat=payload.lat,
            lng=payload.lng,
            accuracy_m=payload.accuracy_m,
            speed_kmh=payload.speed_kmh,
            heading_deg=payload.heading_deg,
            source=TrackingSource.SIMULATED,
            is_live_gps=False,
            recorded_at=payload.recorded_at,
            notes=payload.notes,
        )


class ExternalGpsTrackingProvider(TrackingProvider):
    """Authenticated external GPS provider integration (only source allowed is_live_gps=True)."""

    def normalize_event(self, payload: TrackingLocationInput) -> TrackingLocationResult:
        return TrackingLocationResult(
            lat=payload.lat,
            lng=payload.lng,
            accuracy_m=payload.accuracy_m,
            speed_kmh=payload.speed_kmh,
            heading_deg=payload.heading_deg,
            source=TrackingSource.GPS_PROVIDER,
            is_live_gps=True,
            recorded_at=payload.recorded_at,
            notes=payload.notes,
        )
