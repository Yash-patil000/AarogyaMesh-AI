"""Geographic distance and locality resolution utilities for Chhatrapati Sambhajinagar."""

from __future__ import annotations

import math

LOCALITY_COORDINATES: dict[str, tuple[float, float]] = {
    "cidco n-1": (19.8758, 75.3562),
    "cidco n-6": (19.8712, 75.3670),
    "cidco": (19.8740, 75.3605),
    "jalna road": (19.8762, 75.3433),
    "garkheda": (19.8602, 75.3418),
    "paithan road": (19.8555, 75.3185),
    "waluj midc": (19.8180, 75.2360),
    "waluj": (19.8180, 75.2360),
    "chikalthana": (19.8675, 75.3945),
    "kranti chowk": (19.8740, 75.3245),
    "cantonment": (19.8825, 75.2980),
    "harsul": (19.9140, 75.3320),
    "satara parisar": (19.8390, 75.3370),
    "osmanpura": (19.8688, 75.3230),
    "mukundwadi": (19.8655, 75.3775),
    "padampura": (19.8670, 75.3125),
    "railway station": (19.8605, 75.3105),
    "prozone mall": (19.8755, 75.3725),
    "shahgunj": (19.8880, 75.3260),
}

DEFAULT_ORIGIN_COORDS = (19.8740, 75.3245)  # Kranti Chowk central reference


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute straight-line great-circle distance in km (not road travel distance)."""
    earth_radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    return round(2.0 * earth_radius_km * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 3)


def resolve_origin_coordinates(
    origin_locality: str,
    origin_lat: float | None = None,
    origin_lng: float | None = None,
) -> tuple[float, float]:
    """Resolve coordinates from explicit lat/lng or Chhatrapati Sambhajinagar locality."""
    if origin_lat is not None and origin_lng is not None:
        return round(float(origin_lat), 6), round(float(origin_lng), 6)

    normalized = origin_locality.strip().casefold()
    if normalized in LOCALITY_COORDINATES:
        return LOCALITY_COORDINATES[normalized]

    for known_locality, coords in LOCALITY_COORDINATES.items():
        if known_locality in normalized or normalized in known_locality:
            return coords

    return DEFAULT_ORIGIN_COORDS


def is_known_locality(origin_locality: str) -> bool:
    """Return True if origin_locality matches a supported Chhatrapati Sambhajinagar locality."""
    normalized = origin_locality.strip().casefold()
    if normalized in LOCALITY_COORDINATES:
        return True
    return any(
        known in normalized or normalized in known
        for known in LOCALITY_COORDINATES
    )


def list_supported_localities() -> list[str]:
    """Return sorted list of supported Chhatrapati Sambhajinagar locality names."""
    return sorted(LOCALITY_COORDINATES.keys())
