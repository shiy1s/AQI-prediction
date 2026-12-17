import unittest

from aqi_utils import aqi_category, numeric_value, parse_station_payload, pollutant_subindices


class AQIUtilsTests(unittest.TestCase):
    def test_parse_valid_payload(self):
        stations = parse_station_payload({"data": [{"station": "Test"}]})
        self.assertEqual(stations[0]["station"], "Test")

    def test_empty_and_malformed_station_data(self):
        self.assertEqual(parse_station_payload({"data": None}), [])
        with self.assertRaises(ValueError):
            parse_station_payload({"data": {"station": "Test"}})

    def test_api_error(self):
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            parse_station_payload({"error": {"message": "unavailable"}})

    def test_cpcb_category_boundaries(self):
        expected = [
            (0, "Good"), (50, "Good"), (51, "Satisfactory"),
            (100, "Satisfactory"), (101, "Moderate"), (200, "Moderate"),
            (201, "Poor"), (300, "Poor"), (301, "Very Poor"),
            (400, "Very Poor"), (401, "Severe"),
        ]
        for value, category in expected:
            with self.subTest(value=value):
                self.assertEqual(aqi_category(value), category)

    def test_numeric_value_rejects_invalid_and_nonfinite(self):
        self.assertEqual(numeric_value("12.5"), 12.5)
        self.assertIsNone(numeric_value("n/a"))
        self.assertIsNone(numeric_value(float("nan")))
        self.assertIsNone(numeric_value(None))

    def test_pollutant_values_are_subindices(self):
        station = {
            "pollutants": {
                "PM2.5": {"avg": 42},
                "NO2": {"avg": "18.5"},
                "SO2": {"avg": None},
                "PM10": "bad",
            }
        }
        self.assertEqual(
            pollutant_subindices(station),
            [("PM2.5", 42.0), ("NO₂", 18.5)],
        )


if __name__ == "__main__":
    unittest.main()
