# api_server.py — Flask REST API serving sensor data to the UI

import logging
import threading
import time
from datetime import datetime

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from config import (
    FLASK_HOST, FLASK_PORT, FLASK_DEBUG,
    SENSOR_POLL_INTERVAL,
)
import health_score as hs

logger = logging.getLogger(__name__)

# Global state store
_state = {
    "sensors":     {},
    "health":      {"overall": 0, "status": "initializing", "breakdown": {}},
    "ai":          {"assessment": "Starting up…", "recommendations": [], "prediction": ""},
    "history":     [],   # Last 60 readings
    "alerts":      [],   # Active alerts
    "uptime_start": datetime.now().isoformat(),
}
_state_lock = threading.Lock()
_led_override = threading.Event()  # set during emergency to block poll_sensors


def create_app(sensor_manager, ai_engine, alert_system, led_controller):
    app = Flask(__name__, static_folder="static", static_url_path="")
    CORS(app)

    # ── Background sensor polling ────────────────────────────────────────────

    def poll_sensors():
        while True:
            try:
                readings = sensor_manager.read_all()
                score    = hs.calculate(readings)

                # Merge labels into readings for AI
                readings["health_score"]       = score["overall"]
                readings["health_status"]      = score["status"]
                readings["air_quality_label"]  = readings.get("air_quality_label", "")
                readings["noise_label"]        = readings.get("noise_label", "")

                ai_data = ai_engine.get_last_analysis()

                # Update LED (skip if emergency override active)
                if not _led_override.is_set():
                    led_controller.set_mode(
                        "rainbow" if score["status"] == "good" else score["status"]
                    )
                    alert_system.update(score["status"])

                # Build alert list
                alerts = []
                for key, info in score["breakdown"].items():
                    if info["status"] in ("danger", "critical"):
                        val = readings.get(key, "?")
                        alerts.append({
                            "sensor": key,
                            "status": info["status"],
                            "value":  val,
                            "score":  info["score"],
                        })

                with _state_lock:
                    _state["sensors"] = readings
                    _state["health"]  = score
                    _state["ai"]      = ai_data
                    _state["alerts"]  = alerts
                    # Rolling history (last 60 readings)
                    _state["history"].append({
                        "timestamp": datetime.now().strftime("%H:%M:%S"),
                        **{k: readings.get(k) for k in [
                            "temperature", "humidity", "air_quality",
                            "pm25", "pm10", "noise_db"
                        ]},
                        "health_score": score["overall"],
                    })
                    if len(_state["history"]) > 60:
                        _state["history"].pop(0)

            except Exception as e:
                logger.error(f"Sensor poll error: {e}")

            time.sleep(SENSOR_POLL_INTERVAL)

    t = threading.Thread(target=poll_sensors, daemon=True)
    t.start()

    # ── Routes ───────────────────────────────────────────────────────────────

    @app.route("/")
    def index():
        return send_from_directory("static", "index.html")

    @app.route("/api/status")
    def api_status():
        with _state_lock:
            return jsonify({
                "sensors":      _state["sensors"],
                "health":       _state["health"],
                "ai":           _state["ai"],
                "alerts":       _state["alerts"],
                "uptime_start": _state["uptime_start"],
                "timestamp":    datetime.now().strftime("%H:%M:%S"),
                "ai_online":    ai_engine.is_online(),
            })

    @app.route("/api/history")
    def api_history():
        with _state_lock:
            return jsonify(_state["history"])

    @app.route("/api/analyze", methods=["POST"])
    def api_analyze():
        """Trigger an immediate AI analysis."""
        with _state_lock:
            readings = dict(_state["sensors"])
        result = ai_engine.analyze_now(readings)
        with _state_lock:
            _state["ai"] = result
        return jsonify(result)

    @app.route("/api/models")
    def api_models():
        return jsonify({"models": ai_engine.list_models()})

    @app.route("/api/led", methods=["POST"])
    def api_led():
        """Manually set LED mode."""
        data = request.get_json(silent=True) or {}
        mode = data.get("mode", "idle")
        led_controller.set_mode(mode)
        return jsonify({"ok": True, "mode": mode})

    @app.route("/api/health")
    def api_health_check():
        return jsonify({"status": "ok"})

    # ── Controls ─────────────────────────────────────────────────────────────

    @app.route("/api/emergency", methods=["POST"])
    def api_emergency():
        """Trigger emergency test mode for 10 seconds."""
        def _run():
            _led_override.set()
            # Flash red directly — bypasses the mode loop entirely
            alert_system._beep_pattern("critical")
            for _ in range(20):
                if not _led_override.is_set():
                    break
                led_controller.solid(255, 0, 0)
                time.sleep(0.3)
                led_controller.solid(0, 0, 0)
                time.sleep(0.2)
            _led_override.clear()
        threading.Thread(target=_run, daemon=True).start()
        return jsonify({"ok": True})

    @app.route("/api/idle", methods=["POST"])
    def api_idle():
        """Activate idle mode — blue chase LEDs."""
        led_controller.set_mode("idle")
        return jsonify({"ok": True})

    @app.route("/api/idle/exit", methods=["POST"])
    def api_idle_exit():
        """Exit idle mode — resume normal LED behavior."""
        with _state_lock:
            status = _state["health"].get("status", "good")
        led_controller.set_mode("rainbow" if status == "good" else status)
        return jsonify({"ok": True})

    return app


def run(sensor_manager, ai_engine, alert_system, led_controller):
    app = create_app(sensor_manager, ai_engine, alert_system, led_controller)
    logger.info(f"Starting Flask server on {FLASK_HOST}:{FLASK_PORT}")
    app.run(
        host=FLASK_HOST,
        port=FLASK_PORT,
        debug=FLASK_DEBUG,
        use_reloader=False,
        threaded=True,
    )