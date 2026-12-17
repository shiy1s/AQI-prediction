import joblib
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from pathlib import Path

from aqi_utils import (
    aqi_category, cpcb_aqi_from_concentrations, numeric_value,
    parse_open_meteo_daily_means, parse_station_payload, pollutant_subindices,
)

st.set_page_config(page_title="AirSense AI | Live AQI", page_icon="🌿", layout="wide", initial_sidebar_state="expanded")

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "AQI_Combined_Dataset.csv"
MODEL_PATH = ROOT / "aqi_model.pkl"
LIVE_AQI_URL = "https://api.dharun.dev/v1/air-quality"
OPEN_METEO_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
CITY_COORDINATES = {
    "Bengaluru": (12.9716, 77.5946),
    "Chennai": (13.0827, 80.2707),
    "Delhi": (28.6139, 77.2090),
    "Kolkata": (22.5726, 88.3639),
    "Mumbai": (19.0760, 72.8777),
}
INDIA_TIMEZONE = "Asia/Kolkata"
LIVE_CITIES = ["Bengaluru", "Chennai", "Delhi", "Kolkata", "Mumbai"]


@st.cache_data(show_spinner=False)
def load_data():
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH.name}")
    frame = pd.read_csv(DATA_PATH)
    required = {"Timestamp", "City"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {', '.join(sorted(missing))}")
    frame["Timestamp"] = pd.to_datetime(frame["Timestamp"], format="mixed", errors="coerce")
    frame = frame.dropna(subset=["Timestamp", "City"])
    if frame.empty:
        raise ValueError("The historical dataset contains no valid dated records.")
    return frame.sort_values("Timestamp").reset_index(drop=True)


@st.cache_resource(show_spinner=False)
def load_model_package():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Trained model not found: {MODEL_PATH.name}")
    package = joblib.load(MODEL_PATH)
    required = {"model", "scaler", "feature_columns", "pollutants", "medians", "city_columns"}
    if not isinstance(package, dict) or not required.issubset(package):
        raise ValueError("The saved model package is incomplete or has an unsupported format.")
    expected_pollutants = ["PM 2.5", "PM 10", "NO2", "NH3", "SO2"]
    features = list(package["feature_columns"])
    pollutants = list(package["pollutants"])
    city_features = list(package["city_columns"])
    if pollutants != expected_pollutants:
        raise ValueError("The model's pollutant feature order does not match the app.")
    if len(features) != len(set(features)):
        raise ValueError("The model feature list contains duplicate columns.")
    if not set(expected_pollutants + ["AQI"] + city_features).issubset(set(features)):
        raise ValueError("The model feature list is missing required input columns.")
    if not set(expected_pollutants).issubset(set(package["medians"].index if hasattr(package["medians"], "index") else package["medians"].keys())):
        raise ValueError("The model package is missing default pollutant values.")
    scaler_features = getattr(package["scaler"], "n_features_in_", len(expected_pollutants))
    model_features = getattr(package["model"], "n_features_in_", len(features))
    if scaler_features != len(expected_pollutants) or model_features != len(features):
        raise ValueError("The saved model or scaler input dimensions do not match the app.")
    return package


@st.cache_data(ttl=600, show_spinner=False)
def fetch_live_aqi(city_name):
    response = requests.get(
        LIVE_AQI_URL,
        params={"city": city_name},
        timeout=(5, 15),
        headers={"Accept": "application/json", "User-Agent": "AirSense-AI/1.0"},
    )
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError as exc:
        raise ValueError("The live AQI service returned invalid JSON.") from exc
    return parse_station_payload(payload)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_open_meteo_daily(city_name, target_date):
    """Fetch CAMS forecast concentrations and average samples for today's India date."""
    if city_name not in CITY_COORDINATES:
        raise ValueError(f"No coordinates are configured for {city_name}.")
    latitude, longitude = CITY_COORDINATES[city_name]
    response = requests.get(
        OPEN_METEO_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "hourly": "pm2_5,pm10,nitrogen_dioxide,sulphur_dioxide",
            "timezone": INDIA_TIMEZONE,
            "forecast_days": 2,
        },
        timeout=(5, 20),
        headers={"Accept": "application/json", "User-Agent": "AirSense-AI/1.0"},
    )
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError as exc:
        raise ValueError("Open-Meteo returned invalid JSON.") from exc
    return parse_open_meteo_daily_means(payload, target_date)


st.markdown(
    """
    <style>
    .stApp { background: #071b16; color: #f4f7f5; }
    [data-testid="stSidebar"] { background: #0d2a21; }
    [data-testid="stMetric"] {
        background: #10382b; border: 1px solid #1d5942;
        padding: 15px 16px; border-radius: 12px;
    }
    [data-testid="stMetricLabel"] { color: #c6ddd0; }
    h1, h2, h3 { color: #f4f7f5; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.sidebar.title("🌿 AirSense AI")
st.sidebar.caption("Live air quality • Historical insights • ML forecast")

df = None
data_load_error = None
try:
    df = load_data()
except (OSError, ValueError, pd.errors.ParserError) as error:
    data_load_error = str(error)

model_package = None
model_load_error = None
try:
    model_package = load_model_package()
except Exception as error:
    model_load_error = str(error)

available_cities = sorted(df["City"].astype(str).unique().tolist()) if df is not None else []
historical_city = (
    st.sidebar.selectbox("Historical city", available_cities)
    if available_cities else None
)
if data_load_error:
    st.sidebar.warning(f"Historical data unavailable: {data_load_error}")
if model_load_error:
    st.sidebar.warning(f"ML model unavailable: {model_load_error}")
st.sidebar.markdown("---")
st.sidebar.caption("Live readings are sourced from CPCB monitoring stations via data.gov.in.")

st.title("🌿 AirSense AI")
st.caption("Live Air Quality Monitoring & Next-Day AQI Estimation")

# Primary feature: live CPCB station AQI
st.header("Live Air Quality Dashboard")
st.markdown("The latest available AQI reported by CPCB monitoring stations. Choose a city and station to inspect current conditions.")

city_col, refresh_col = st.columns([4, 1])
with city_col:
    live_city = st.selectbox("Select a city", LIVE_CITIES, key="live_city")
with refresh_col:
    st.write("")
    refresh_clicked = st.button("↻ Refresh", use_container_width=True)

if refresh_clicked:
    fetch_live_aqi.clear()
    fetch_open_meteo_daily.clear()

try:
    with st.spinner(f"Loading live station readings for {live_city}..."):
        stations = fetch_live_aqi(live_city)

    if not stations:
        st.warning(f"No station readings are currently available for {live_city}. Try another city or refresh later.")
    else:
        def station_label(index):
            item = stations[index]
            name = str(item.get("station") or f"Station {index + 1}")
            value = numeric_value(item.get("aqi"))
            value_text = f"AQI {value:.0f}" if value is not None else "AQI unavailable"
            return f"{name} · {value_text}"

        station_index = st.selectbox(
            "Monitoring station",
            options=list(range(len(stations))),
            format_func=station_label,
            key=f"station_choice_{live_city}",
        )
        station = stations[station_index]
        station_name = str(station.get("station") or f"Station {station_index + 1}")
        aqi_value = numeric_value(station.get("aqi"))
        category = str(station.get("category") or aqi_category(aqi_value))
        updated_at = str(station.get("last_update") or "Not provided by source")

        st.markdown("### Current station conditions")
        aqi_col, category_col, update_col = st.columns(3)
        aqi_col.metric("Live AQI", f"{aqi_value:.0f}" if aqi_value is not None else "N/A")
        category_col.metric("Air quality category", category)
        update_col.metric("Source update time", updated_at)
        st.caption(f"Selected station: {station_name}")

        subindices = pollutant_subindices(station)
        st.markdown("#### Pollutant sub-indices")
        if subindices:
            pollutant_cols = st.columns(min(4, len(subindices)))
            for index, (label, value) in enumerate(subindices):
                pollutant_cols[index % len(pollutant_cols)].metric(label, f"{value:.1f}")
        else:
            st.info("The selected station has no pollutant sub-index values in this response.")

        latitude = numeric_value(station.get("latitude"))
        longitude = numeric_value(station.get("longitude"))
        if latitude is not None and longitude is not None:
            st.map(
                pd.DataFrame({"latitude": [latitude], "longitude": [longitude]}),
                size=150,
                alt=f"Location of {station_name}",
            )

        station_rows = []
        for item in stations:
            station_aqi = numeric_value(item.get("aqi"))
            station_rows.append({
                "Station": item.get("station", "Unknown station"),
                "AQI": station_aqi,
                "Category": item.get("category") or aqi_category(station_aqi),
                "Last updated": item.get("last_update", "Not available"),
            })
        station_table = pd.DataFrame(station_rows).sort_values("AQI", na_position="last")
        with st.expander(f"Compare all {len(station_table)} stations in {live_city}"):
            st.dataframe(station_table, use_container_width=True, hide_index=True)

        st.caption(
            "Source: CPCB monitoring stations via data.gov.in, accessed through the India Air Quality API. "
            "The API refreshes its source data hourly. Pollutant values shown here are AQI sub-indices, "
            "not raw pollutant concentrations."
        )
        st.markdown(
            "[API documentation](https://api.dharun.dev/docs/air-quality) · "
            "[CPCB open-data catalogue](https://data.gov.in/catalog/real-time-air-quality-index)"
        )
except requests.exceptions.Timeout:
    st.error("The live AQI service timed out. Please refresh or try again later.")
except requests.exceptions.HTTPError as error:
    status = error.response.status_code if error.response is not None else "unknown"
    st.error(f"The live AQI service returned HTTP {status}. Please try again later.")
except requests.exceptions.RequestException as error:
    st.error(f"Could not connect to the live AQI service: {error}")
except (ValueError, RuntimeError, KeyError, TypeError) as error:
    st.error(f"Live AQI data could not be displayed: {error}")

# Automatic next-day model estimate from Open-Meteo pollutant concentrations.
st.header("AI Forecast: Tomorrow's AQI")
st.caption(
    "AirSense AI averages today's CAMS forecast pollutant concentrations, calculates a CPCB-style "
    "AQI from those concentrations, and passes the inputs through the existing trained Random Forest model."
)

if model_package is None:
    st.warning("The next-day estimate is unavailable because the trained model could not be loaded.")
else:
    india_today = datetime.now(ZoneInfo(INDIA_TIMEZONE)).date().isoformat()
    try:
        with st.spinner(f"Fetching today's modeled pollutant concentrations for {live_city}..."):
            daily_concentrations = fetch_open_meteo_daily(live_city, india_today)

        current_aqi_for_model = cpcb_aqi_from_concentrations(daily_concentrations)
        if current_aqi_for_model is None:
            st.warning(
                "The API did not return enough valid pollutant values to calculate a CPCB-style AQI. "
                "At least three pollutants, including PM2.5 or PM10, are required."
            )
        else:
            model_medians = model_package["medians"]
            # Open-Meteo does not provide NH3 for India; use the training median, matching
            # the original model preprocessing for missing pollutant values.
            model_pollutants = {
                pollutant: daily_concentrations.get(pollutant, float(model_medians[pollutant]))
                for pollutant in model_package["pollutants"]
            }
            pollutant_frame = pd.DataFrame(
                [[model_pollutants[name] for name in model_package["pollutants"]]],
                columns=model_package["pollutants"],
            )
            scaled = model_package["scaler"].transform(pollutant_frame)
            model_input = pd.DataFrame(
                0.0, index=[0], columns=model_package["feature_columns"]
            )
            for index, feature in enumerate(model_package["pollutants"]):
                model_input.loc[0, feature] = scaled[0, index]
            model_input.loc[0, "AQI"] = current_aqi_for_model
            if live_city in model_package["city_columns"]:
                model_input.loc[0, live_city] = 1.0

            tomorrow_estimate = float(model_package["model"].predict(model_input)[0])
            if not pd.notna(tomorrow_estimate):
                raise ValueError("The trained model returned an invalid estimate.")

            st.success(
                f"Estimated AQI for tomorrow: **{tomorrow_estimate:.1f} — "
                f"{aqi_category(tomorrow_estimate)}**"
            )
            metric_columns = st.columns(4)
            display_values = [
                ("PM2.5", "PM 2.5"),
                ("PM10", "PM 10"),
                ("NO₂", "NO2"),
                ("SO₂", "SO2"),
            ]
            for column, (label, key) in zip(metric_columns, display_values):
                value = daily_concentrations.get(key)
                column.metric(label, f"{value:.2f} µg/m³" if value is not None else "Unavailable")

            st.metric("CPCB-style AQI calculated from API concentrations", f"{current_aqi_for_model:.1f}")
            st.caption(
                f"City: {live_city} · Input date: {india_today} · Model: existing Random Forest. "
                "NH₃ is unavailable from Open-Meteo for India, so the model's saved training median "
                "is used for that feature."
            )
            st.caption(
                "Source: Open-Meteo Air Quality API / Copernicus CAMS (CC BY 4.0). These are modeled grid "
                "estimates, not direct CPCB station measurements. Today's daily average uses the "
                "forecast samples returned for the local date."
            )
            st.markdown("[Open-Meteo API documentation](https://open-meteo.com/en/docs/air-quality-api)")
    except requests.exceptions.Timeout:
        st.error("Open-Meteo timed out. Use Refresh or try again later.")
    except requests.exceptions.HTTPError as error:
        status = error.response.status_code if error.response is not None else "unknown"
        st.error(f"Open-Meteo returned HTTP {status}. Please try again later.")
    except requests.exceptions.RequestException as error:
        st.error(f"Could not connect to Open-Meteo: {error}")
    except (ValueError, RuntimeError, KeyError, TypeError) as error:
        st.error(f"The automatic AQI estimate could not be generated: {error}")

st.divider()

# Historical analysis
if df is None:
    st.warning(f"Historical analysis is unavailable: {data_load_error or 'dataset not loaded'}.")
else:
    st.header("Historical Air Quality Analysis")
    city_data = df[df["City"].astype(str) == historical_city].sort_values("Timestamp")
    metric1, metric2, metric3 = st.columns(3)
    metric1.metric("Historical records", f"{len(city_data):,}")
    latest_date = city_data["Timestamp"].max()
    metric2.metric("Latest dataset date", latest_date.strftime("%d %b %Y") if pd.notna(latest_date) else "Unavailable")
    metric3.metric("Selected city", historical_city)
    
    pollutant_columns = {
        "PM2.5": "PM2.5 (µg/m³)",
        "PM10": "PM10 (µg/m³)",
        "NO₂": "NO2 (µg/m³)",
        "SO₂": "SO2 (µg/m³)",
        "CO": "CO (mg/m³)",
        "Ozone": "Ozone (µg/m³)",
        "NH₃": "NH3 (µg/m³)",
    }
    available_pollutants = {
        label: column for label, column in pollutant_columns.items()
        if column in city_data.columns and city_data[column].notna().any()
    }
    if available_pollutants:
        selected_label = st.selectbox("Choose a pollutant trend", list(available_pollutants))
        selected_column = available_pollutants[selected_label]
        chart_data = city_data[["Timestamp", selected_column]].copy()
        chart_data[selected_column] = pd.to_numeric(chart_data[selected_column], errors="coerce")
        chart_data = chart_data.dropna()
        if not chart_data.empty:
            figure = px.line(
                chart_data,
                x="Timestamp",
                y=selected_column,
                title=f"{selected_label} concentration over time — {historical_city}",
                template="plotly_dark",
            )
            figure.update_layout(
                paper_bgcolor="#071b16",
                plot_bgcolor="#071b16",
                font_color="#f4f7f5",
                title_font_color="#f4f7f5",
                xaxis_title="Date",
                yaxis_title=selected_column,
            )
            st.plotly_chart(figure, use_container_width=True)
        else:
            st.info("No valid values are available for this pollutant and city.")
    else:
        st.warning("No supported pollutant columns with valid observations were found for this city.")
    
    st.divider()
    
    # Machine-learning estimate (separate from live CPCB data)
if model_package is None:
    st.warning(f"Next-day model estimate is unavailable: {model_load_error or 'model not loaded'}.")
else:
    st.header("Manual Next-Day AQI Estimate (Optional)")
    st.caption(
        "Use this optional form to test custom pollutant inputs. The automatic Open-Meteo forecast above "
        "already runs the saved Random Forest model using API-based pollutant concentrations."
    )
    
    model_city_columns = list(model_package["city_columns"])
    model_cities = ["Bengaluru"] + model_city_columns
    prediction_cities = [name for name in model_cities if name in available_cities]
    if not prediction_cities:
        prediction_cities = model_cities
    
    medians = model_package["medians"]
    with st.form("prediction_form"):
        prediction_city = st.selectbox("Prediction city", prediction_cities)
        left, right = st.columns(2)
        with left:
            pm25 = st.number_input("PM2.5 (µg/m³)", min_value=0.0, max_value=1000.0, value=float(medians["PM 2.5"]), step=1.0)
            pm10 = st.number_input("PM10 (µg/m³)", min_value=0.0, max_value=2000.0, value=float(medians["PM 10"]), step=1.0)
            no2 = st.number_input("NO₂ (µg/m³)", min_value=0.0, max_value=1000.0, value=float(medians["NO2"]), step=1.0)
        with right:
            nh3 = st.number_input("NH₃ (µg/m³)", min_value=0.0, max_value=1000.0, value=float(medians["NH3"]), step=1.0)
            so2 = st.number_input("SO₂ (µg/m³)", min_value=0.0, max_value=1000.0, value=float(medians["SO2"]), step=1.0)
            current_aqi = st.number_input("Current AQI", min_value=0.0, max_value=500.0, value=100.0, step=1.0)
        submitted = st.form_submit_button("Estimate tomorrow's AQI", type="primary", use_container_width=True)
    
    if submitted:
        try:
            pollutant_frame = pd.DataFrame(
                [[pm25, pm10, no2, nh3, so2]],
                columns=model_package["pollutants"],
            )
            scaled = model_package["scaler"].transform(pollutant_frame)
            model_input = pd.DataFrame(0.0, index=[0], columns=model_package["feature_columns"])
            for index, feature in enumerate(model_package["pollutants"]):
                model_input.loc[0, feature] = scaled[0, index]
            model_input.loc[0, "AQI"] = current_aqi
            if prediction_city in model_city_columns:
                model_input.loc[0, prediction_city] = 1.0
    
            estimate = float(model_package["model"].predict(model_input)[0])
            if not pd.notna(estimate):
                raise ValueError("The model returned an invalid prediction.")
            st.success(f"Estimated AQI for tomorrow: **{estimate:.1f} — {aqi_category(estimate)}**")
            st.caption(
                f"City: {prediction_city} · Model: Random Forest · "
                "This is an estimate, not an official AQI reading."
            )
        except Exception as error:
            st.error(f"Prediction could not be generated: {error}")
    
    st.caption(
        "This optional form uses manually entered raw pollutant concentrations and current AQI. "
        "For the automatic forecast, Open-Meteo provides modeled pollutant concentrations; the separate "
        "CPCB station feed above provides AQI sub-indices and is not used as model input."
    )
    
    st.divider()
st.caption(
    "AirSense AI · Data sources: CPCB / data.gov.in via India Air Quality API · "
    "Historical dataset and trained Random Forest model"
)
