# AirSense AI — AQI Prediction

AirSense AI is a Streamlit application for exploring historical air-pollution data and estimating next-day AQI with a trained Random Forest model.

## Current status

- [x] Historical city-level pollutant trend dashboard
- [x] Load the saved Random Forest model and its preprocessing objects
- [x] Manual next-day AQI prediction using the model's verified feature order
- [ ] Connect and validate a live air-quality data provider
- [ ] Display verified live station readings separately from model forecasts
- [ ] Add automated tests and deployment configuration

**Data integrity:** Historical observations, manually entered prediction inputs, live observations, and model forecasts must remain clearly distinguished. The app does not generate placeholder live readings. Live station data is not connected yet.

## Model details

- Algorithm: Random Forest Regressor
- Target: next-day AQI (`Tomorrow_AQI`)
- Pollutant inputs: PM2.5, PM10, NO2, NH3, SO2
- Additional inputs: current AQI and one-hot city encoding
- Scaler: saved MinMaxScaler, applied only to the five pollutant inputs
- Supported model cities: Bengaluru (reference category), Chennai, Delhi, Kolkata, Mumbai
- Kochi is not supported by the trained model.

The app loads the existing `aqi_model.pkl`; it does not retrain or modify the model.

## Run locally

Python 3.11 is recommended.

```bash
python -m venv .venv
```

Activate the environment, then install dependencies:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

**macOS / Linux**
```bash
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Repository files

```text
app.py
requirements.txt
.streamlit/config.toml
AIR_SENSE.ipynb
AQI_Combined_Dataset.csv
aqi_model.pkl
README.md
```

## Limitations

- The historical dataset is not a live feed.
- Manual predictions depend on the quality and accuracy of user-entered readings.
- The trained model's city encoding does not include Kochi.
- Predictions are estimates and must not be presented as official CPCB AQI measurements.
