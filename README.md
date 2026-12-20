# FrostGuard AI — Winter Preparedness Assistant

FrostGuard is a hackathon prototype that combines live weather information, a transparent cold-weather preparedness heuristic, a practical checklist and a guided safety assistant.

## Important project honesty
- The risk score is a simple, explainable prototype heuristic. It is **not** an official warning system, medical tool or validated public-safety model.
- The assistant is a guided, rule-based assistant in this version, not a trained LLM. Do not describe it as a custom-trained AI model.
- Weather data comes from Open-Meteo. Cite Open-Meteo in the project write-up and demo.
- Disclose AI coding assistance in the submission if required by the event rules.
- Do not claim AWS deployment until you have actually deployed and tested it.

## Features
- City search using Open-Meteo geocoding.
- Current temperature, apparent temperature, humidity, wind and precipitation.
- Daily high/low and precipitation probability.
- Explainable low/moderate/high preparedness indicator.
- Recommendations based on the factors contributing to the assessment.
- Guided assistant for clothing, travel, preparation and urgent-symptom escalation.
- Responsive dashboard and interactive checklist.

## Run locally (Windows PowerShell)

### 1. Backend
```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn main:app --reload
```

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Backend health check: http://127.0.0.1:8000/api/health  
Interactive API docs: http://127.0.0.1:8000/docs

### 2. Frontend
Open a second VS Code terminal:
```powershell
cd frontend
```
In VS Code, right-click `index.html` and choose **Open with Live Server**. The frontend config points to `http://127.0.0.1:8000`.

If Live Server uses a different port, that is fine; the backend currently permits all origins for the prototype.

## Tests
From the `backend` directory with the virtual environment active:
```powershell
pip install pytest
pytest -q
```

## AWS deployment path
This project includes a Lambda-compatible FastAPI handler using Mangum. A straightforward hackathon deployment route is:
1. Deploy the backend as a Lambda function behind API Gateway using a supported Python runtime and package the backend dependencies.
2. Set the API Gateway HTTPS endpoint as `API_BASE_URL` in `frontend/config.js`.
3. Deploy the `frontend` folder to AWS Amplify Hosting.
4. Test the deployed site from a private/incognito browser window.
5. Record the real AWS console/service configuration and deployed app in the demo.

AWS Lambda packaging and API Gateway configuration can vary by account and console version. Follow the current AWS documentation and do not publish AWS credentials or keys.

## Suggested demo flow (2 minutes 30 seconds)
1. State the problem and intended users (15 seconds).
2. Search for Rajkot or another city and show the live weather (25 seconds).
3. Explain why the risk level was produced and show the recommendations (35 seconds).
4. Tick the readiness checklist (15 seconds).
5. Ask the assistant about travel or clothing (30 seconds).
6. Show the architecture, GitHub repository and actual AWS deployment (30 seconds).

## Data source
Open-Meteo: https://open-meteo.com/  
API documentation: https://open-meteo.com/en/docs

## Safety notice
FrostGuard is for general educational preparedness only. Forecasts can change. Follow local official alerts and emergency guidance. Seek professional medical or emergency assistance when needed.
