from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

APP_VERSION = "1.0.0"
OPEN_METEO_GEO = "https://geocoding-api.open-meteo.com/v1/search"
OPEN_METEO_FORECAST = "https://api.open-meteo.com/v1/forecast"

app = FastAPI(
    title="FrostGuard API",
    description="Explainable cold-weather preparedness and safety guidance.",
    version=APP_VERSION,
)

allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in allowed_origins],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=1000)
    city: str | None = Field(default=None, max_length=100)
    risk_level: str | None = None
    temperature_c: float | None = None


def classify_risk(temp: float, feels_like: float, wind: float, rain: float) -> dict[str, Any]:
    """Transparent heuristic; not a clinical or official weather-warning model."""
    score = 0
    reasons: list[str] = []

    effective_temp = min(temp, feels_like)
    if effective_temp <= -10:
        score += 5
        reasons.append("Very low temperature or feels-like temperature (−10°C or below).")
    elif effective_temp <= 0:
        score += 4
        reasons.append("Freezing conditions are forecast.")
    elif effective_temp <= 5:
        score += 3
        reasons.append("Cold conditions are forecast (5°C or below).")
    elif effective_temp <= 10:
        score += 2
        reasons.append("Cool conditions may require an extra layer.")

    if wind >= 40:
        score += 2
        reasons.append("Strong wind can increase heat loss and make outdoor activity uncomfortable.")
    elif wind >= 25:
        score += 1
        reasons.append("Breezy conditions may make it feel colder.")

    if rain >= 5:
        score += 2
        reasons.append("Wet conditions can increase discomfort and cooling.")
    elif rain > 0:
        score += 1
        reasons.append("Some precipitation is possible; keep clothing dry.")

    if score >= 6:
        level, color = "High", "red"
    elif score >= 3:
        level, color = "Moderate", "amber"
    else:
        level, color = "Low", "green"

    recommendations = []
    if effective_temp <= 10:
        recommendations.append("Wear warm layers and cover exposed skin when outdoors.")
    if effective_temp <= 5:
        recommendations.append("Limit prolonged outdoor exposure and take warm-up breaks.")
    if wind >= 25:
        recommendations.append("Use a wind-resistant outer layer.")
    if rain > 0:
        recommendations.append("Carry rain protection and change out of wet clothing promptly.")
    recommendations.extend([
        "Check the latest local forecast before travelling.",
        "Look out for children, older adults and anyone who may need extra support.",
    ])
    if not recommendations:
        recommendations = [
            "Conditions appear relatively mild based on the available forecast.",
            "Check the forecast again if plans or conditions change.",
            "Stay hydrated and dress appropriately for your activity.",
        ]

    return {
        "level": level,
        "color": color,
        "score": score,
        "reasons": reasons or ["No major cold-weather indicators were detected by this simple rule set."],
        "recommendations": recommendations,
        "method": "Explainable heuristic using temperature, apparent temperature, wind and precipitation.",
    }


async def get_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=12.0, headers={"User-Agent": "FrostGuard/1.0"}) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="Weather provider timed out. Please try again.") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail="Weather provider returned an error.") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="Could not reach the weather provider.") from exc


async def resolve_city(city: str) -> dict[str, Any]:
    data = await get_json(OPEN_METEO_GEO, {"name": city, "count": 1, "language": "en", "format": "json"})
    results = data.get("results") or []
    if not results:
        raise HTTPException(status_code=404, detail=f"Couldn't find '{city}'. Check the spelling and try again.")
    place = results[0]
    return {
        "name": place["name"],
        "admin1": place.get("admin1"),
        "country": place.get("country"),
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "timezone": place.get("timezone", "auto"),
    }


@app.get("/")
async def root():
    return {"name": "FrostGuard API", "version": APP_VERSION, "docs": "/docs"}


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": APP_VERSION, "utc": datetime.now(timezone.utc).isoformat()}


@app.get("/api/analyze")
async def analyze(city: str = Query(min_length=2, max_length=100)):
    place = await resolve_city(city)
    forecast = await get_json(
        OPEN_METEO_FORECAST,
        {
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,wind_speed_10m",
            "hourly": "temperature_2m,apparent_temperature,precipitation_probability,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
            "forecast_days": 1,
            "timezone": place["timezone"],
        },
    )
    current = forecast.get("current") or {}
    daily = forecast.get("daily") or {}
    if "temperature_2m" not in current:
        raise HTTPException(status_code=502, detail="Weather provider did not return current conditions.")

    temp = float(current["temperature_2m"])
    feels = float(current.get("apparent_temperature", temp))
    wind = float(current.get("wind_speed_10m", 0))
    rain = float(current.get("precipitation", 0))
    risk = classify_risk(temp, feels, wind, rain)

    return {
        "location": place,
        "observed_at": current.get("time"),
        "timezone": forecast.get("timezone"),
        "current": {
            "temperature_c": temp,
            "feels_like_c": feels,
            "humidity_percent": current.get("relative_humidity_2m"),
            "wind_kmh": wind,
            "precipitation_mm": rain,
            "weather_code": current.get("weather_code"),
            "is_day": current.get("is_day"),
        },
        "today": {
            "min_c": (daily.get("temperature_2m_min") or [None])[0],
            "max_c": (daily.get("temperature_2m_max") or [None])[0],
            "precipitation_probability_max": (daily.get("precipitation_probability_max") or [None])[0],
        },
        "risk": risk,
        "source": "Open-Meteo",
        "disclaimer": "FrostGuard provides general preparedness information, not official alerts or medical advice. Follow local authorities.",
    }


@app.post("/api/chat")
async def chat(payload: ChatRequest):
    message = payload.message.lower()
    city = payload.city or "your area"
    level = payload.risk_level or "unknown"
    temp = payload.temperature_c

    if any(word in message for word in ["hypothermia", "frostbite", "unconscious", "confusion", "chest pain"]):
        answer = (
            "If someone may have hypothermia or frostbite, or is confused, unusually drowsy, unconscious, "
            "or seriously unwell, seek urgent medical help immediately. Move them to a sheltered place, "
            "handle them gently, and follow emergency-service instructions. Do not rely on this assistant "
            "for diagnosis or treatment."
        )
    elif any(word in message for word in ["clothes", "dress", "wear", "clothing"]):
        answer = (
            f"For {city}, dress in adjustable layers: a base layer, an insulating middle layer and an outer "
            "layer suited to wind or rain. Keep socks and footwear dry, and cover exposed skin when conditions "
            "are cold. Check the latest forecast before heading out."
        )
    elif any(word in message for word in ["travel", "drive", "road", "journey"]):
        answer = (
            f"Before travelling from {city}, check official local weather and road advisories, allow extra "
            "time, carry water and essential supplies, and tell someone your route if conditions are poor. "
            "Do not travel through dangerous conditions just because this app shows a low risk."
        )
    elif any(word in message for word in ["elderly", "older", "senior", "baby", "child"]):
        answer = (
            "Check that children and older adults have suitable warm clothing, a comfortable indoor "
            "environment and access to help. People with health concerns should follow advice from their "
            "health professional and local public-health authorities."
        )
    elif any(word in message for word in ["checklist", "prepare", "preparation"]):
        answer = (
            "Your quick checklist: check the latest local forecast; prepare warm, dry layers; charge your "
            "phone; plan transport; keep essential medicines and contacts accessible; and check on people "
            "who may need extra support."
        )
    else:
        temp_text = f" The latest temperature supplied to the assistant is {temp:.1f}°C." if temp is not None else ""
        answer = (
            f"For {city}, the current FrostGuard assessment is {level.lower()} risk.{temp_text} "
            "Check the live dashboard for the factors behind the assessment. I can help with clothing, "
            "travel preparation, household readiness or a winter checklist."
        )

    return {
        "answer": answer,
        "mode": "FrostGuard guided safety assistant",
        "notice": "General information only. For emergencies, contact local emergency services.",
    }


# AWS Lambda entry point. Install mangum in requirements.txt.
try:
    from mangum import Mangum
    handler = Mangum(app)
except ImportError:
    handler = None
