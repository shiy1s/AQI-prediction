# AirSense AI — AQI Prediction

AirSense AI is a full-stack air-quality application in development. The goal is to retrieve current pollutant readings and AQI from a verified data provider, run a validated machine-learning model, and present the results in a public web dashboard.

## Project status

This repository currently contains the initial application scaffold.

- [x] Create project structure
- [ ] Inspect and validate the trained `aqi model.pkl`
- [ ] Confirm model input features, preprocessing, and prediction target
- [ ] Select and verify a live AQI data provider
- [ ] Implement live data ingestion and validation
- [ ] Connect live pollutant readings to the ML model
- [ ] Build historical and city comparison features
- [ ] Add database and optional user accounts
- [ ] Deploy and test concurrent users

**Important:** Live values and ML predictions must be shown separately. The app must not label a current observation as a forecast. No demo or fabricated AQI readings are used.

## Architecture

- **Frontend:** React + Vite
- **Backend:** Python + FastAPI
- **ML:** scikit-learn (existing model to be inspected before integration)
- **Database:** PostgreSQL (planned; not connected yet)

## Repository layout

```text
backend/
  app/
    main.py
  requirements.txt
frontend/
  src/
    App.jsx
    main.jsx
    styles.css
  index.html
  package.json
.gitignore
README.md
```

## Run locally

### Backend

From the repository root:

```bash
python -m venv .venv
```

Activate the virtual environment, then:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload
```

**macOS / Linux**
```bash
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload
```

Backend health endpoint: `http://127.0.0.1:8000/health`  
Interactive API documentation: `http://127.0.0.1:8000/docs`

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The frontend currently displays project setup status only. Live AQI and model prediction are not implemented until the provider and model are verified.
