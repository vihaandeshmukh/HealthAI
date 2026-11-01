#!/usr/bin/env python3
# main.py — Predictive AI Health Machine launcher

import logging
import signal
import sys
import time

# ── Logging setup ──────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("/home/vihaandeshmukh/predictive-ai-health-machine/health_machine.log"),
    ],
)
logger = logging.getLogger("main")

# ── Imports ────────────────────────────────────────────────────────────────
from sensor_manager import SensorManager
from led_controller import LEDController
from alert_system   import AlertSystem
from ai_engine      import AIEngine
import api_server


def main():
    logger.info("=" * 60)
    logger.info("  🏥  Predictive AI Health Machine — Starting Up")
    logger.info("=" * 60)

    # Init subsystems
    sensors = SensorManager()
    leds    = LEDController()
    alerts  = AlertSystem()
    ai      = AIEngine()

    # Wire AI to sensor data source
    ai.set_data_source(sensors.read_all)

    # Start hardware
    leds.start()
    leds.set_mode("idle")

    # Startup chime
    alerts.play_startup_chime()

    # Start AI engine background loop
    ai.start()

    # Graceful shutdown
    def shutdown(sig, frame):
        logger.info("Shutting down…")
        ai.stop()
        leds.stop()
        alerts.cleanup()
        sensors.cleanup()
        sys.exit(0)

    signal.signal(signal.SIGINT,  shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    # Check Ollama
    if ai.is_online():
        models = ai.list_models()
        logger.info(f"Ollama online. Available models: {models}")
    else:
        logger.warning("Ollama not running. Start with: ollama serve")
        logger.warning("Pull a model with: ollama pull llama3.2")

    logger.info(f"Dashboard: http://localhost:5000")
    logger.info(f"API:       http://localhost:5000/api/status")

    # Run Flask (blocking)
    api_server.run(sensors, ai, alerts, leds)


if __name__ == "__main__":
    main()
