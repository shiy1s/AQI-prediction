# AirSense AI — Live Air Quality Monitoring & AQI Prediction

AirSense AI is a Streamlit application combining live CPCB station readings, historical air-pollution analysis, and a Random Forest model for next-day AQI estimation.

## Main features

### 1. Live AQI dashboard
- Retrieves the latest available AQI from CPCB monitoring stations for Bengaluru, Chennai, Delhi, Kolkata, and Mumbai.
- Lets users select an individual monitoring station.
- Displays station AQI, category, source update time, available pollutant sub-indices, and station coordinates when supplied.
- Provides a comparison table for the available stations in the selected city.
- Caches API responses for 10 minutes and includes a manual refresh control.
- Handles unavailable stations, HTTP errors, timeouts, and malformed API responses.

Live data source: CPCB monitoring stations published through data.gov.in and accessed using the India Air Quality API. The source describes its refresh cadence as hourly. The API's pollutant values are AQI sub-indices, not raw pollutant concentrations.

### 2. Historical analysis
- Explores the historical dataset by city.
- Displays record count and latest available dataset date.
- Plots pollutant concentration trends over time.

### 3. Next-day AQI model estimate
- Uses the saved Random Forest model and its original preprocessing scaler.
- Accepts five raw pollutant concentrations, current AQI, and a supported city.
- Preserves the model's feature order and city encoding.
- Validates the model package and feature dimensions before making predictions.

Important model/API distinction: The live API returns AQI and pollutant sub-indices, not the raw pollutant concentrations expected by the trained Random Forest model. Those sub-index values must not be substituted into the model. Therefore, the live dashboard and next-day model estimate are separate features. The model currently uses manually entered inputs.

## Model details

- Algorithm: Random Forest Regressor
- Target: next-day AQI (Tomorrow_AQI)
- Pollutant inputs: PM2.5, PM10, NO2, NH3, SO2
- Additional inputs: current AQI and one-hot city encoding
- Scaler: saved MinMaxScaler, applied to the five pollutant inputs only
- Supported model cities: Bengaluru, Chennai, Delhi, Kolkata, Mumbai
- Kochi is present in the historical data but is not supported by the saved model.

The app loads the existing aqi_model.pkl; it does not retrain or modify the model.

## Project structure

- app.py — Streamlit application
- aqi_utils.py — validated live API response parsing and AQI helpers
- requirements.txt — Python dependencies
- AQI_Combined_Dataset.csv — historical dataset
- aqi_model.pkl — trained Random Forest model package
- AIR_SENSE.ipynb — model development notebook
- tests/test_aqi_utils.py — automated helper tests
- .streamlit/config.toml — application theme

## Run locally

Python 3.11 is recommended.

1. Create an environment: python -m venv .venv
2. Activate it in PowerShell: .venv\Scripts\Activate.ps1
3. Install dependencies: python -m pip install -r requirements.txt
4. Start the app: python -m streamlit run app.py

If PowerShell blocks activation, use the environment's Python directly:
- .venv\Scripts\python.exe -m pip install -r requirements.txt
- .venv\Scripts\python.exe -m streamlit run app.py

## Run tests

The helper tests use Python's built-in unittest module:
python -m unittest discover -s tests -v

The tests cover API response validation, API error payloads, numeric parsing, CPCB AQI category boundaries, and pollutant sub-index extraction.

## Data integrity and limitations

- Live values are station observations, not model predictions.
- The API's pollutant values are AQI sub-indices; they are not reported as concentrations.
- CPCB source data is described as hourly and may not be instantaneous.
- If a city has no returned stations or the API is unavailable, the live section reports the problem instead of displaying fabricated readings.
- Historical observations are not a live feed.
- Manual model estimates depend on user-entered readings and are not official CPCB measurements.
- Model support does not include Kochi.
