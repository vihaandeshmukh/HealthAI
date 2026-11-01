# sensor_manager.py — Coordinates all sensor reads into one dict

import logging
from bme680_sensor import BME680Sensor
from mq135 import MQ135Sensor
from pms5003 import PMS5003Sensor
from microphone import MicrophoneSensor
from rtc import RTCModule

logger = logging.getLogger(__name__)


class SensorManager:
    def __init__(self):
        logger.info("Initializing sensors…")
        self.bme680 = BME680Sensor()
        self.mq135  = MQ135Sensor()
        self.pms    = PMS5003Sensor()
        self.mic    = MicrophoneSensor()
        self.rtc    = RTCModule()
        logger.info("All sensors initialized")

    def read_all(self) -> dict:
        """Poll all sensors and return unified dict."""
        readings = {}

        # Temperature, Humidity & Pressure (BME680)
        try:
            bme = self.bme680.read()
            readings["temperature"] = bme["temperature"]
            readings["humidity"]    = bme["humidity"]
            readings["pressure"]    = bme["pressure"]
            readings["gas"]         = bme["gas"]
            readings["gas_label"]   = bme["gas_label"]
        except Exception as e:
            logger.error(f"BME680 read error: {e}")
            readings["temperature"] = None
            readings["humidity"]    = None
            readings["pressure"]    = None
            readings["gas"]         = None
            readings["gas_label"]   = "Unknown"

        # Air Quality
        try:
            mq = self.mq135.read()
            readings["air_quality"]       = mq["raw"]
            readings["air_quality_aqi"]   = mq["aqi"]
            readings["air_quality_label"] = mq["label"]
        except Exception as e:
            logger.error(f"MQ135 read error: {e}")
            readings["air_quality"]       = None
            readings["air_quality_aqi"]   = None
            readings["air_quality_label"] = "Unknown"

        # Particulates
        try:
            pm = self.pms.read()
            readings["pm1"]  = pm["pm1"]
            readings["pm25"] = pm["pm25"]
            readings["pm10"] = pm["pm10"]
        except Exception as e:
            logger.error(f"PMS5003 read error: {e}")
            readings["pm1"]  = None
            readings["pm25"] = None
            readings["pm10"] = None

        # Noise
        try:
            mic = self.mic.read()
            readings["noise_db"]    = mic["db"]
            readings["noise_label"] = mic["label"]
        except Exception as e:
            logger.error(f"Microphone read error: {e}")
            readings["noise_db"]    = None
            readings["noise_label"] = "Unknown"

        # Timestamp from RTC
        readings["timestamp"] = self.rtc.timestamp()

        return readings

    def cleanup(self):
        for sensor in [self.bme680, self.mq135, self.pms, self.mic, self.rtc]:
            try:
                sensor.cleanup()
            except Exception:
                pass