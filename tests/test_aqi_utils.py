import unittest

from aqi_utils import (\n    aqi_category, cpcb_aqi_from_concentrations, numeric_value,\n    parse_open_meteo_daily_means, parse_station_payload, pollutant_subindices,\n)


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


    def test_open_meteo_daily_means_uses_target_local_date(self):
        payload = {
            "hourly": {
                "time": ["2026-12-17T00:00", "2026-12-17T03:00", "2026-12-18T00:00"],
                "pm2_5": [20, 40, 100],
                "pm10": [30, 50, 120],
                "nitrogen_dioxide": [10, 20, 40],
                "sulphur_dioxide": [5, 15, 25],
            }
        }
        result = parse_open_meteo_daily_means(payload, "2026-12-17")
        self.assertEqual(result["PM 2.5"], 30)
        self.assertEqual(result["PM 10"], 40)
        self.assertEqual(result["NO2"], 15)
        self.assertEqual(result["SO2"], 10)

    def test_cpcb_aqi_requires_three_pollutants_and_particulate(self):
        self.assertIsNone(cpcb_aqi_from_concentrations({"NO2": 20, "SO2": 10, "NH3": 50}))
        result = cpcb_aqi_from_concentrations({
            "PM 2.5": 30, "PM 10": 50, "NO2": 40, "SO2": 20
        })
        self.assertEqual(result, 50)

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
