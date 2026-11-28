import math
from datetime import UTC, datetime

import httpx
from fastapi import status

from app.core.exceptions import AppError
from app.engines.compatibility.engine import haversine_km
from app.integrations.routing.base import DistanceTimeMatrix, RoutingPoint, RoutingProvider


class HaversineEstimateRoutingProvider(RoutingProvider):
    """
    Geographical approximation provider.
    Explicitly labelled as approximate; never claims real road-network routing.
    """

    def __init__(self, assumed_speed_kmh: float = 40.0) -> None:
        self.assumed_speed_kmh = assumed_speed_kmh

    def get_matrix(self, points: list[RoutingPoint]) -> DistanceTimeMatrix:
        if any(p.lat is None or p.lng is None for p in points):
            raise AppError(
                code="MISSING_COORDINATES",
                message="All stops require valid coordinates for distance/time estimation.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        n = len(points)
        distances: list[list[float]] = [[0.0] * n for _ in range(n)]
        durations: list[list[int]] = [[0] * n for _ in range(n)]

        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                dist = haversine_km(
                    points[i].lat, points[i].lng, points[j].lat, points[j].lng
                )
                if dist is None:
                    raise AppError(
                        code="MISSING_COORDINATES",
                        message="All stops require valid coordinates for distance/time estimation.",
                        status_code=status.HTTP_400_BAD_REQUEST,
                    )
                distances[i][j] = round(dist, 2)
                durations[i][j] = max(1, round((dist / self.assumed_speed_kmh) * 60))

        return DistanceTimeMatrix(
            distances_km=distances,
            durations_min=durations,
            provider_name="haversine_geographical_estimator",
            data_source="geographical_approximation",
            is_approximate=True,
            retrieved_at=datetime.now(UTC),
        )


class ExternalRoutingServiceProvider(RoutingProvider):
    """
    Configurable external road-routing provider (e.g., self-hosted OSRM).
    Never points to a public demo server by default.
    """

    def __init__(self, base_url: str, timeout_seconds: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def get_matrix(self, points: list[RoutingPoint]) -> DistanceTimeMatrix:
        if any(p.lat is None or p.lng is None for p in points):
            raise AppError(
                code="MISSING_COORDINATES",
                message="All stops require valid coordinates for road-routing lookup.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )
        coords = ";".join(f"{p.lng},{p.lat}" for p in points)
        url = f"{self.base_url}/table/v1/driving/{coords}?annotations=distance,duration"
        try:
            resp = httpx.get(url, timeout=self.timeout_seconds)
            resp.raise_for_status()
            body = resp.json()
            raw_dist = body["distances"]
            raw_dur = body["durations"]
        except Exception as exc:
            raise AppError(
                code="ROUTING_PROVIDER_FAILED",
                message=f"External routing provider failed: {exc}",
                status_code=status.HTTP_502_BAD_GATEWAY,
            ) from exc

        n = len(points)
        if (
            not isinstance(raw_dist, list)
            or not isinstance(raw_dur, list)
            or len(raw_dist) != n
            or len(raw_dur) != n
        ):
            raise AppError(
                code="INVALID_ROUTING_RESPONSE",
                message="External routing provider returned invalid matrix dimensions.",
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        distances: list[list[float]] = []
        durations: list[list[int]] = []
        for i in range(n):
            dist_row = raw_dist[i]
            dur_row = raw_dur[i]
            if (
                not isinstance(dist_row, list)
                or not isinstance(dur_row, list)
                or len(dist_row) != n
                or len(dur_row) != n
            ):
                raise AppError(
                    code="INVALID_ROUTING_RESPONSE",
                    message="External routing provider returned non-square matrix rows.",
                    status_code=status.HTTP_502_BAD_GATEWAY,
                )
            parsed_d_row: list[float] = []
            parsed_t_row: list[int] = []
            for j in range(n):
                d_cell = dist_row[j]
                t_cell = dur_row[j]
                if d_cell is None or t_cell is None:
                    raise AppError(
                        code="UNREACHABLE_ROUTE",
                        message=f"No drivable route found between '{points[i].label}' and '{points[j].label}'.",
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    )
                d_val = float(d_cell)
                t_val = float(t_cell)
                if not math.isfinite(d_val) or not math.isfinite(t_val) or d_val < 0 or t_val < 0:
                    raise AppError(
                        code="INVALID_ROUTING_RESPONSE",
                        message="External routing provider returned negative or non-finite values.",
                        status_code=status.HTTP_502_BAD_GATEWAY,
                    )
                parsed_d_row.append(round(d_val / 1000.0, 2))
                parsed_t_row.append(max(0, round(t_val / 60.0)))
            distances.append(parsed_d_row)
            durations.append(parsed_t_row)
        return DistanceTimeMatrix(
            distances_km=distances,
            durations_min=durations,
            provider_name="external_road_routing_provider",
            data_source="road_routing_provider",
            is_approximate=False,
            retrieved_at=datetime.now(UTC),
        )
