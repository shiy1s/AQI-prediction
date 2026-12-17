"""Pure helpers for the AirSense AI live AQI dashboard."""

from __future__ import annotations

from typing import Any


POLLUTANT_LABELS = {
    "PM2.5": "PM2.5",
    "PM10": "PM10",
    "NO2": "NO₂",
    "SO2": "SO₂",
    "CO": "CO",
    "OZONE": "Ozone",
    "NH3": "NH₃",
}


def parse_station_payload(payload: Any) -> list[dict[str, Any]]:
    """Validate and return station records from the India API response."""
    if not isinstance(payload, dict):
        raise ValueError("The live AQI service returned an invalid response.")

    error = payload.get("error")
    if error:
        if isinstance(error, dict):
            message = error.get("message", "The AQI service returned an error.")
        else:
            message = str(error)
        raise RuntimeError(str(message))

    stations = payload.get("data", [])
    if stations is None:
        return []
    if not isinstance(stations, list):
        raise ValueError("The live AQI service returned an unexpected station format.")

    return [station for station in stations if isinstance(station, dict)]


def numeric_value(value: Any) -> float | None:
    """Convert a numeric API value safely; reject blanks and non-finite values."""
    if value is None or value == "":
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if result != result or result in (float("inf"), float("-inf")):
        return None
    return result


def aqi_category(value: Any) -> str:
    """Return the CPCB category for a numeric AQI when API category is absent."""
    aqi = numeric_value(value)
    if aqi is None or aqi < 0:
        return "Unavailable"
    if aqi <= 50:
        return "Good"
    if aqi <= 100:
        return "Satisfactory"
    if aqi <= 200:
        return "Moderate"
    if aqi <= 300:
        return "Poor"
    if aqi <= 400:
        return "Very Poor"
    return "Severe"


def pollutant_subindices(station: dict[str, Any]) -> list[tuple[str, float]]:
    """Extract available pollutant AQI sub-indices (not concentrations)."""
    pollutants = station.get("pollutants") or {}
    if not isinstance(pollutants, dict):
        return []

    values: list[tuple[str, float]] = []
    for key, label in POLLUTANT_LABELS.items():
        details = pollutants.get(key)
        if not isinstance(details, dict):
            continue
        value = numeric_value(details.get("avg"))
        if value is not None:
            values.append((label, value))
    return values
