import joblib
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from pathlib import Path

# ----------------------------- Page setup -----------------------------
st.set_page_config(
    page_title="AirSense AI",
    page_icon="🌿",
    layout="wide",
)

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "AQI_Combined_Dataset.csv"
MODEL_PATH = ROOT / "aqi_model.pkl"
LIVE_AQI_URL = "https://api.dharun.dev/v1/air-quality"

# ----------------------------- Data loading ----------------------------
@st.cache_data
def load_data():
    df = pd.read_csv(DATA_PATH)
    df["Timestamp"] = pd.to_datetime(
        df["Timestamp"], format="mixed", errors="coerce"
    )
    df = df.dropna(subset=["Timestamp", "City"])
    return df.sort_values("Timestamp")


@st.cache_resource
def load_model_package():
    return joblib.load(MODEL_PATH)


@st.cache_data(ttl=900)
def fetch_live_aqi(city_name):
    """Fetch CPCB station AQI and pollutant sub-indices for one city."""
    response = requests.get(
        LIVE_AQI_URL,
        params={"city": city_name},
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()

    if payload.get("error"):
        message = payload["error"].get("message", "The AQI service returned an error.")
        raise RuntimeError(message)

    stations = payload.get("data", [])
    if not isinstance(stations, list):
        raise ValueError("Unexpected response format from the live AQI service.")
    return stations


df = load_data()
model_package = load_model_package()

# ------------------------------- Styling -------------------------------
st.markdown(
    """
    <style>
    .stApp { background: #071b16; color: #f4f7f5; }
    [data-testid="stSidebar"] { background: #0d2a21; }
    [data-testid="stMetric"] {
        background: #10382b; border: 1px solid #1d5942;
        padding: 16px; border-radius: 12px;
    }
    div[data-testid="stSelectbox"] label,
    div[data-testid="stNumberInput"] label { color: #d8e8df; }
    h1, h2, h3 { color: #f4f7f5; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------------- Sidebar -------------------------------
st.sidebar.title("🌿 AirSense AI")
st.sidebar.caption("Air quality insights and next-day forecasting")
available_cities = sorted(df["City"].dropna().unique().tolist())
city = st.sidebar.selectbox("Historical city", available_cities)

# ------------------------------- Header ---------------------------------
st.title("AirSense AI")
st.caption("Air Quality Monitoring & Next-Day AQI Prediction")

# ----------------------------- Live monitoring --------------------------
st.subheader("Live AQI monitoring")
st.caption(
    "Latest available readings from CPCB monitoring stations. "
    "Station updates are provided by the data source and may not be instantaneous."
)

live_cities = ["Bengaluru", "Chennai", "Delhi", "Kolkata", "Mumbai"]
live_city_col, refresh_col = st.columns([3, 1])
with live_city_col:
    live_city = st.selectbox("Live AQI city", live_cities)
with refresh_col:
    st.write("")
    st.write("")
    refresh_live = st.button("Refresh live data", use_container_width=True)

if refresh_live:
    fetch_live_aqi.clear()

try:
    live_stations = fetch_live_aqi(live_city)

    if not live_stations:
        st.warning(f"No CPCB station readings were returned for {live_city}.")
    else:
        station_names = [
            str(item.get("station", f"Station {index + 1}"))
            for index, item in enumerate(live_stations)
        ]
        selected_station_name = st.selectbox(
            "Monitoring station",
            station_names,
            key="live_station_select",
        )
        selected_station = next(
            (
                item for item in live_stations
                if str(item.get("station", "")) == selected_station_name
            ),
            live_stations[0],
        )

        aqi_value = selected_station.get("aqi")
        category = selected_station.get("category", "Not available")
        last_update = selected_station.get("last_update", "Not available")

        aqi_col, category_col, update_col = st.columns(3)
        aqi_col.metric(
            "Current station AQI",
            f"{aqi_value}" if aqi_value is not None else "N/A",
        )
        category_col.metric("AQI category", str(category))
        update_col.metric("Last updated", str(last_update))

        st.caption(f"Station: {selected_station_name}")

        pollutant_data = selected_station.get("pollutants") or {}
        pollutant_labels = {
            "PM2.5": "PM2.5",
            "PM10": "PM10",
            "NO2": "NO₂",
            "SO2": "SO₂",
            "CO": "CO",
            "OZONE": "Ozone",
            "NH3": "NH₃",
        }
        pollutant_values = []
        for key, label in pollutant_labels.items():
            details = pollutant_data.get(key) or {}
            value = details.get("avg")
            if value is not None:
                pollutant_values.append((label, value))

        st.markdown("**Pollutant sub-indices**")
        if pollutant_values:
            metric_columns = st.columns(min(len(pollutant_values), 4))
            for index, (label, value) in enumerate(pollutant_values):
                metric_columns[index % len(metric_columns)].metric(label, str(value))
        else:
            st.info("Pollutant sub-index values are not available for this station.")

        st.caption(
            "Source: CPCB monitoring stations via data.gov.in and India API. "
            "Pollutant values above are AQI sub-indices, not raw pollutant "
            "concentrations (µg/m³ or mg/m³). "
            "[API documentation](https://api.dharun.dev/docs/air-quality)."
        )
except requests.RequestException as error:
    st.error(f"Could not connect to the live AQI service: {error}")
except (ValueError, RuntimeError, KeyError) as error:
    st.error(f"Live AQI data could not be displayed: {error}")

st.divider()

# -------------------------- Historical analysis ------------------------
city_data = df[df["City"] == city].sort_values("Timestamp")
st.subheader(f"Historical air quality — {city}")

m1, m2, m3 = st.columns(3)
m1.metric("Historical records", f"{len(city_data):,}")
latest_date = city_data["Timestamp"].max()
m2.metric(
    "Latest dataset date",
    latest_date.strftime("%d %b %Y") if pd.notna(latest_date) else "Unavailable",
)
m3.metric("Selected city", city)

pollutant_columns = {
    "PM2.5": "PM2.5 (µg/m³)",
    "PM10": "PM10 (µg/m³)",
    "NO₂": "NO2 (µg/m³)",
    "SO₂": "SO2 (µg/m³)",
    "CO": "CO (mg/m³)",
    "Ozone": "Ozone (µg/m³)",
}
available_pollutants = {
    label: column
    for label, column in pollutant_columns.items()
    if column in city_data.columns
}
if available_pollutants:
    selected_label = st.selectbox(
        "Choose a pollutant", list(available_pollutants.keys())
    )
    selected_column = available_pollutants[selected_label]
    chart_data = city_data[["Timestamp", selected_column]].dropna()
    if chart_data.empty:
        st.warning("There are no recorded values for this pollutant and city.")
    else:
        fig = px.line(
            chart_data,
            x="Timestamp",
            y=selected_column,
            title=f"{selected_label} trend — {city}",
            template="plotly_dark",
        )
        fig.update_layout(
            paper_bgcolor="#071b16",
            plot_bgcolor="#071b16",
            font_color="#f4f7f5",
            title_font_color="#f4f7f5",
        )
        st.plotly_chart(fig, use_container_width=True)
else:
    st.error("The expected pollutant columns were not found in the dataset.")

# --------------------------- Manual prediction --------------------------
st.divider()
st.subheader("Tomorrow's AQI prediction")
st.caption(
    "Enter the current AQI and pollutant readings. The trained Random Forest "
    "model estimates the next day's AQI; it does not retrieve live readings."
)

model_city_columns = model_package["city_columns"]
model_cities = ["Bengaluru"] + model_city_columns
unsupported_cities = {"Kochi"}
prediction_cities = [name for name in model_cities if name not in unsupported_cities]

with st.form("prediction_form"):
    prediction_city = st.selectbox("Prediction city", prediction_cities)
    left, right = st.columns(2)
    medians = model_package["medians"]
    with left:
        pm25 = st.number_input(
            "PM2.5 (µg/m³)", min_value=0.0, max_value=1000.0,
            value=float(medians["PM 2.5"]), step=1.0
        )
        pm10 = st.number_input(
            "PM10 (µg/m³)", min_value=0.0, max_value=2000.0,
            value=float(medians["PM 10"]), step=1.0
        )
        no2 = st.number_input(
            "NO₂ (µg/m³)", min_value=0.0, max_value=1000.0,
            value=float(medians["NO2"]), step=1.0
        )
    with right:
        nh3 = st.number_input(
            "NH₃ (µg/m³)", min_value=0.0, max_value=1000.0,
            value=float(medians["NH3"]), step=1.0
        )
        so2 = st.number_input(
            "SO₂ (µg/m³)", min_value=0.0, max_value=1000.0,
            value=float(medians["SO2"]), step=1.0
        )
        current_aqi = st.number_input(
            "Current AQI", min_value=0.0, max_value=500.0,
            value=100.0, step=1.0
        )
    submitted = st.form_submit_button(
        "Predict tomorrow's AQI", type="primary", use_container_width=True
    )

if submitted:
    pollutant_values = pd.DataFrame(
        [[pm25, pm10, no2, nh3, so2]],
        columns=model_package["pollutants"],
    )
    scaled_values = model_package["scaler"].transform(pollutant_values)
    model_input = pd.DataFrame(
        0.0, index=[0], columns=model_package["feature_columns"]
    )
    for index, name in enumerate(model_package["pollutants"]):
        model_input.loc[0, name] = scaled_values[0, index]
    model_input.loc[0, "AQI"] = current_aqi
    if prediction_city in model_city_columns:
        model_input.loc[0, prediction_city] = 1.0

    prediction = float(model_package["model"].predict(model_input)[0])
    st.success(f"Predicted AQI for tomorrow: **{prediction:.1f}**")
    st.caption(
        f"City: {prediction_city} · Model: Random Forest · "
        "Result based on the values entered above."
    )

st.caption(
    "Note: Model predictions are estimates, not official CPCB measurements. "
    "The prediction is only supported for the cities represented by the "
    "trained model."
)
