# bme680.py — Temperature, Humidity, Pressure & Gas (VOC) via BME680 (I2C)

import time
import logging

logger = logging.getLogger(__name__)

try:
    import board
    import busio
    import adafruit_bme680
    BME680_AVAILABLE = True
except ImportError:
    BME680_AVAILABLE = False
    logger.warning("adafruit-circuitpython-bme680 not installed — BME680 will return simulated data")


class BME680Sensor:
    """
    Reads temperature (°C), humidity (%RH), pressure (hPa),
    and gas resistance (Ω) from a BME680 over I2C.

    Default I2C address: 0x77 (SDO → 3.3V) or 0x76 (SDO → GND).
    """

    I2C_ADDRESS = 0x77  # Change to 0x76 if SDO is pulled LOW

    def __init__(self):
        self._sensor = None
        self._last = {
            "temperature": None,
            "humidity":    None,
            "pressure":    None,
            "gas":         None,
            "gas_label":   "Unknown",
        }
        self._init_sensor()

    def _init_sensor(self):
        if not BME680_AVAILABLE:
            return
        try:
            i2c = busio.I2C(board.SCL, board.SDA)
            self._sensor = adafruit_bme680.Adafruit_BME680_I2C(
                i2c, address=self.I2C_ADDRESS
            )
            # Tuning — sea level pressure for your area (hPa)
            self._sensor.sea_level_pressure = 1013.25
            # Higher oversampling = more accurate, slightly slower
            self._sensor.humidity_oversample    = 2
            self._sensor.temperature_oversample = 8
            self._sensor.pressure_oversample    = 4
            self._sensor.filter_size            = 3
            logger.info(f"BME680 initialized at I2C address 0x{self.I2C_ADDRESS:02X}")
        except Exception as e:
            logger.error(f"BME680 init failed: {e}")
            self._sensor = None

    def read(self) -> dict:
        """
        Returns:
          {
            'temperature': float,   # °C
            'humidity':    float,   # % RH
            'pressure':    float,   # hPa
            'gas':         float,   # Ω (higher = cleaner air)
            'gas_label':   str,     # Good / Moderate / Poor
          }
        """
        if self._sensor is None:
            return self._simulated()

        try:
            temp     = round(float(self._sensor.temperature), 1)
            humidity = round(float(self._sensor.humidity), 1)
            pressure = round(float(self._sensor.pressure), 1)
            gas      = round(float(self._sensor.gas), 0)

            self._last = {
                "temperature": temp,
                "humidity":    humidity,
                "pressure":    pressure,
                "gas":         gas,
                "gas_label":   self._gas_label(gas),
            }
            return dict(self._last)

        except Exception as e:
            logger.error(f"BME680 read error: {e}")
            if self._last["temperature"] is not None:
                return dict(self._last)
            return self._simulated()

    def _gas_label(self, gas_ohms: float) -> str:
        """
        Gas resistance: higher Ω = cleaner air (fewer VOCs).
        Typical values:
          >300k Ω  → Good
          100–300k → Moderate
          <100k Ω  → Poor
        These thresholds vary by environment; adjust if needed.
        """
        if gas_ohms > 300_000:
            return "Good"
        elif gas_ohms > 100_000:
            return "Moderate"
        else:
            return "Poor"

    def _simulated(self) -> dict:
        import random
        gas = round(random.gauss(250_000, 50_000), 0)
        gas = max(10_000, gas)
        return {
            "temperature": round(21.0 + random.uniform(-2, 2), 1),
            "humidity":    round(50.0 + random.uniform(-5, 5), 1),
            "pressure":    round(1013.0 + random.uniform(-3, 3), 1),
            "gas":         gas,
            "gas_label":   self._gas_label(gas),
        }

    def cleanup(self):
        pass