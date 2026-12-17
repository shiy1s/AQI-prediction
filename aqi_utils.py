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


CPCB_BREAKPOINTS = {
    "PM 2.5": [(0, 30, 0, 50), (30, 60, 50, 100), (60, 90, 100, 200),
               (90, 120, 200, 300), (120, 250, 300, 400), (250, float("inf"), 400, 500)],
    "PM 10": [(0, 50, 0, 50), (50, 100, 50, 100), (100, 250, 100, 200),
              (250, 350, 200, 300), (350, 430, 300, 400), (430, float("inf"), 400, 500)],
    "NO2": [(0, 40, 0, 50), (40, 80, 50, 100), (80, 180, 100, 200),
            (180, 280, 200, 300), (280, 400, 300, 400), (400, float("inf"), 400, 500)],
    "NH3": [(0, 200, 0, 50), (200, 400, 50, 100), (400, 800, 100, 200),
            (800, 1200, 200, 300), (1200, 1800, 300, 400), (1800, float("inf"), 400, 500)],
    "SO2": [(0, 40, 0, 50), (40, 80, 50, 100), (80, 380, 100, 200),
            (380, 800, 200, 300), (800, 1600, 300, 400), (1600, float("inf"), 400, 500)],
}


def cpcb_aqi_from_concentrations(concentrations: dict[str, Any]) -> float | None:
    """Calculate overall CPCB AQI from raw concentrations using the training breakpoints."""
    sub_indices: list[float] = []
    valid = 0
    has_particulate = False
    for pollutant, ranges in CPCB_BREAKPOINTS.items():
        value = numeric_value(concentrations.get(pollutant))
        if value is None or value < 0:
            continue
        valid += 1
        if pollutant in ("PM 2.5", "PM 10"):
            has_particulate = True
        for low, high, aqi_low, aqi_high in ranges:
            if low <= value <= high:
                if high == float("inf"):
                    sub_indices.append(500.0)
                else:
                    sub_indices.append(round(
                        ((aqi_high - aqi_low) / (high - low)) * (value - low) + aqi_low, 2
                    ))
                break
    if valid < 3 or not has_particulate or not sub_indices:
        return None
    return max(sub_indices)


def parse_open_meteo_daily_means(payload: Any, target_date: str) -> dict[str, float]:
    """Average Open-Meteo hourly samples for one local calendar date."""
    if not isinstance(payload, dict):
        raise ValueError("Open-Meteo returned an invalid response.")
    if payload.get("error"):
        raise RuntimeError(str(payload.get("reason", "Open-Meteo returned an API error.")))
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict) or not isinstance(hourly.get("time"), list):
        raise ValueError("Open-Meteo response does not contain hourly forecast data.")
    mapping = {
        "pm2_5": "PM 2.5",
        "pm10": "PM 10",
        "nitrogen_dioxide": "NO2",
        "sulphur_dioxide": "SO2",
    }
    selected = [
        i for i, timestamp in enumerate(hourly["time"])
        if isinstance(timestamp, str) and timestamp[:10] == target_date
    ]
    if not selected:
        raise ValueError(f"No forecast samples were returned for {target_date}.")
    means: dict[str, float] = {}
    for api_name, model_name in mapping.items():
        values = hourly.get(api_name)
        if not isinstance(values, list):
            continue
        valid_values = [
            numeric_value(values[i]) for i in selected if i < len(values)
        ]
        valid_values = [v for v in valid_values if v is not None and v >= 0]
        if valid_values:
            means[model_name] = sum(valid_values) / len(valid_values)
    if not means:
        raise ValueError("Open-Meteo returned no usable pollutant concentrations for this date.")
    return means
