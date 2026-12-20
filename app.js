const API_BASE = (window.FROSTGUARD_CONFIG?.API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
let latest = null;

const $ = (id) => document.getElementById(id);
const showError = (message) => { $("error-box").textContent = message; $("error-box").classList.remove("hidden"); };
const clearError = () => { $("error-box").classList.add("hidden"); $("error-box").textContent = ""; };

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) }
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || `Request failed (${response.status})`);
  return data;
}

function setRisk(risk) {
  const el = $("risk-level");
  el.textContent = `${risk.level} risk`;
  el.className = `risk-level ${risk.level.toLowerCase()}`;
  $("risk-summary").textContent = risk.reasons.join(" ");
  $("risk-method").textContent = risk.method;
  const width = risk.level === "High" ? 100 : risk.level === "Moderate" ? 62 : 25;
  $("risk-meter-fill").style.width = `${width}%`;
  $("risk-meter-fill").style.background = risk.level === "High" ? "var(--red)" : risk.level === "Moderate" ? "var(--amber)" : "var(--green)";
}

function weatherDescription(code) {
  if (code === 0) return "Clear sky";
  if ([1,2,3].includes(code)) return "Mainly clear to overcast";
  if ([45,48].includes(code)) return "Foggy conditions";
  if ([51,53,55,56,57].includes(code)) return "Drizzle";
  if ([61,63,65,66,67,80,81,82].includes(code)) return "Rain showers";
  if ([71,73,75,77,85,86].includes(code)) return "Snow or snow showers";
  if ([95,96,99].includes(code)) return "Thunderstorm";
  return "Current conditions";
}

async function analyze(city) {
  clearError();
  $("loading").classList.remove("hidden");
  $("analyze-btn").disabled = true;
  try {
    const data = await request(`/api/analyze?city=${encodeURIComponent(city)}`);
    latest = data;
    const c = data.current;
    $("location-label").textContent = [data.location.name, data.location.admin1, data.location.country].filter(Boolean).join(", ");
    $("observed-at").textContent = data.observed_at ? `Observed ${data.observed_at}` : "Latest available";
    $("temperature").textContent = `${Math.round(c.temperature_c)}°`;
    $("weather-caption").textContent = weatherDescription(c.weather_code);
    $("feels-like").textContent = `${c.feels_like_c.toFixed(1)}°C`;
    $("humidity").textContent = `${c.humidity_percent ?? "--"}%`;
    $("wind").textContent = `${c.wind_kmh ?? "--"} km/h`;
    $("precipitation").textContent = `${c.precipitation_mm ?? "--"} mm`;
    $("min-temp").textContent = data.today.min_c == null ? "--°C" : `${data.today.min_c}°C`;
    $("max-temp").textContent = data.today.max_c == null ? "--°C" : `${data.today.max_c}°C`;
    $("rain-chance").textContent = data.today.precipitation_probability_max == null ? "--%" : `${data.today.precipitation_probability_max}%`;
    setRisk(data.risk);
    addMessage("bot", `I've analyzed ${data.location.name}. The current assessment is ${data.risk.level.toLowerCase()} risk. ${data.risk.recommendations.slice(0, 2).join(" ")}`);
  } catch (error) {
    showError(error.message + " Check your internet connection and confirm the backend is running.");
  } finally {
    $("loading").classList.add("hidden");
    $("analyze-btn").disabled = false;
  }
}

function addMessage(role, text) {
  const wrap = document.createElement("div");
  wrap.className = `message ${role}`;
  if (role === "bot") {
    const avatar = document.createElement("span");
    avatar.className = "avatar";
    avatar.textContent = "❄";
    const content = document.createElement("div");
    const title = document.createElement("b");
    title.textContent = "FrostGuard Assistant";
    const p = document.createElement("p");
    p.textContent = text;
    content.append(title, p);
    wrap.append(avatar, content);
  } else {
    const content = document.createElement("div");
    const p = document.createElement("p");
    p.textContent = text;
    content.append(p);
    wrap.append(content);
  }
  $("chat-messages").append(wrap);
  $("chat-messages").scrollTop = $("chat-messages").scrollHeight;
}

async function sendChat(message) {
  addMessage("user", message);
  try {
    const payload = {
      message,
      city: latest?.location?.name || $("city-input").value.trim() || null,
      risk_level: latest?.risk?.level || null,
      temperature_c: latest?.current?.temperature_c ?? null
    };
    const result = await request("/api/chat", { method: "POST", body: JSON.stringify(payload) });
    addMessage("bot", result.answer);
  } catch (error) {
    addMessage("bot", `I couldn't reach the assistant service: ${error.message}. Please try again.`);
  }
}

$("search-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const city = $("city-input").value.trim();
  if (city.length >= 2) analyze(city);
});
$("chat-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const input = $("chat-input");
  const message = input.value.trim();
  if (!message) return;
  input.value = "";
  sendChat(message);
});
document.querySelectorAll("[data-prompt]").forEach(button => {
  button.addEventListener("click", () => sendChat(button.dataset.prompt));
});
document.querySelectorAll(".check-item input").forEach(input => {
  input.addEventListener("change", () => {
    const total = document.querySelectorAll(".check-item input").length;
    const complete = document.querySelectorAll(".check-item input:checked").length;
    $("checklist-progress").textContent = `${complete} of ${total} completed`;
    $("progress-fill").style.width = `${complete / total * 100}%`;
  });
});

analyze("Rajkot");
