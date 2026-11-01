# ai_engine.py — Ollama AI integration for predictive health analysis

import json
import logging
import threading
import time
import urllib.request
import urllib.error
from datetime import datetime

from config import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT, AI_SYSTEM_PROMPT, AI_ANALYSIS_INTERVAL

logger = logging.getLogger(__name__)


class AIEngine:
    def __init__(self):
        self._last_analysis = {
            "timestamp":    None,
            "status":       "Initializing…",
            "assessment":   "Waiting for first sensor readings…",
            "recommendations": [],
            "prediction":   "",
            "raw":          "",
        }
        self._lock = threading.Lock()
        self._running = False
        self._sensor_data_fn = None  # Callback to get latest readings

    def set_data_source(self, fn):
        """Pass a callable that returns the latest sensor dict."""
        self._sensor_data_fn = fn

    def start(self):
        self._running = True
        t = threading.Thread(target=self._analysis_loop, daemon=True)
        t.start()
        logger.info("AI engine started")

    def stop(self):
        self._running = False

    def get_last_analysis(self) -> dict:
        with self._lock:
            return dict(self._last_analysis)

    def analyze_now(self, readings: dict) -> dict:
        """Run immediate analysis (blocking). Returns analysis dict."""
        return self._run_analysis(readings)

    # ── Internal ────────────────────────────────────────────────────────────

    def _analysis_loop(self):
        time.sleep(10)  # Wait for sensors to warm up
        while self._running:
            if self._sensor_data_fn:
                try:
                    readings = self._sensor_data_fn()
                    result = self._run_analysis(readings)
                    with self._lock:
                        self._last_analysis = result
                except Exception as e:
                    logger.error(f"AI analysis loop error: {e}")
            time.sleep(AI_ANALYSIS_INTERVAL)

    def _run_analysis(self, readings: dict) -> dict:
        prompt = self._build_prompt(readings)
        raw_response = self._query_ollama(prompt)
        return self._parse_response(raw_response, readings)

    def _build_prompt(self, readings: dict) -> str:
        lines = [
            f"Current environmental sensor readings ({datetime.now().strftime('%H:%M:%S')}):",
            f"  • Temperature:   {readings.get('temperature', 'N/A')} °C",
            f"  • Humidity:      {readings.get('humidity', 'N/A')} %RH",
            f"  • Air Quality:   {readings.get('air_quality_label', 'N/A')} (raw ADC: {readings.get('air_quality', 'N/A')})",
            f"  • PM2.5:         {readings.get('pm25', 'N/A')} µg/m³",
            f"  • PM10:          {readings.get('pm10', 'N/A')} µg/m³",
            f"  • Noise Level:   {readings.get('noise_db', 'N/A')} dB ({readings.get('noise_label', '')})",
            f"  • Health Score:  {readings.get('health_score', 'N/A')}/100 ({readings.get('health_status', 'N/A')})",
            "",
            "Provide your ASSESSMENT, RECOMMENDATIONS, and PREDICTION based on these conditions.",
            "Keep each section to 2-3 sentences max. Use plain language.",
        ]
        return "\n".join(lines)

    def _query_ollama(self, prompt: str) -> str:
        """Send prompt to Ollama and return response text."""
        url = f"{OLLAMA_BASE_URL}/api/chat"
        payload = {
            "model":    OLLAMA_MODEL,
            "stream":   False,
            "options":  {"temperature": 0.4, "num_predict": 400},
            "messages": [
                {"role": "system",  "content": AI_SYSTEM_PROMPT},
                {"role": "user",    "content": prompt},
            ],
        }

        try:
            data = json.dumps(payload).encode("utf-8")
            req  = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return body.get("message", {}).get("content", "")
        except urllib.error.URLError as e:
            logger.error(f"Ollama unreachable: {e}")
            return "ASSESSMENT: Ollama AI is offline. Start it with: ollama serve\n" \
                   "RECOMMENDATIONS: Ensure ollama is running and the model is pulled.\n" \
                   "PREDICTION: Analysis will resume when AI service is restored."
        except Exception as e:
            logger.error(f"Ollama query error: {e}")
            return f"ASSESSMENT: AI analysis error: {e}\nRECOMMENDATIONS: Check logs.\nPREDICTION: N/A"

    def _parse_response(self, raw: str, readings: dict) -> dict:
        """Extract structured sections from AI response."""
        assessment      = ""
        recommendations = []
        prediction      = ""

        lines = raw.split("\n")
        current_section = None

        for line in lines:
            line = line.strip()
            if not line:
                continue
            upper = line.upper()
            if "ASSESSMENT" in upper:
                current_section = "assessment"
                # Grab text after the colon if on same line
                if ":" in line:
                    assessment = line.split(":", 1)[1].strip()
            elif "RECOMMENDATION" in upper:
                current_section = "recommendations"
                if ":" in line:
                    text = line.split(":", 1)[1].strip()
                    if text:
                        recommendations.append(text)
            elif "PREDICTION" in upper:
                current_section = "prediction"
                if ":" in line:
                    prediction = line.split(":", 1)[1].strip()
            else:
                if current_section == "assessment" and not assessment:
                    assessment = line
                elif current_section == "assessment" and assessment:
                    assessment += " " + line
                elif current_section == "recommendations":
                    # Strip leading bullets/numbers
                    clean = line.lstrip("•-*1234567890.). ")
                    if clean:
                        recommendations.append(clean)
                elif current_section == "prediction":
                    if prediction:
                        prediction += " " + line
                    else:
                        prediction = line

        # Fallback: use raw if parsing failed
        if not assessment:
            assessment = raw[:300] if raw else "No analysis available."

        return {
            "timestamp":       datetime.now().strftime("%H:%M:%S"),
            "assessment":      assessment or "No assessment available.",
            "recommendations": recommendations or ["Monitor conditions closely."],
            "prediction":      prediction or "Insufficient data for prediction.",
            "raw":             raw,
            "model":           OLLAMA_MODEL,
        }

    def list_models(self) -> list[str]:
        """Return list of models available in Ollama."""
        try:
            url = f"{OLLAMA_BASE_URL}/api/tags"
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=5) as resp:
                body = json.loads(resp.read().decode())
                return [m["name"] for m in body.get("models", [])]
        except:
            return []

    def is_online(self) -> bool:
        try:
            urllib.request.urlopen(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
            return True
        except:
            return False
