# sensors/mq135.py — Air Quality via MQ135 + MCP3008 ADC

import logging

logger = logging.getLogger(__name__)

try:
    import spidev
    SPI_AVAILABLE = True
except ImportError:
    SPI_AVAILABLE = False
    logger.warning("spidev not installed — MQ135 will return simulated data")

from config import MCP3008_CHANNEL

class MQ135Sensor:
    """
    Reads MQ135 analog output through MCP3008 ADC via hardware SPI.
    Returns raw ADC value (0–1023) and estimated air quality index.
    """
    def __init__(self):
        self._spi = None
        self._init_spi()

    def _init_spi(self):
        if not SPI_AVAILABLE:
            return
        try:
            self._spi = spidev.SpiDev()
            self._spi.open(0, 0)         # Bus 0, Device 0 (CE0)
            self._spi.max_speed_hz = 1_350_000
            self._spi.mode = 0b00
            logger.info("MCP3008 SPI initialized")
        except Exception as e:
            logger.error(f"MCP3008 SPI init failed: {e}")
            self._spi = None

    def _read_adc(self, channel: int) -> int:
        """Read raw 10-bit value from MCP3008 channel (0–7)."""
        if self._spi is None:
            return -1
        if channel < 0 or channel > 7:
            raise ValueError("MCP3008 channel must be 0–7")
        cmd = [1, (8 + channel) << 4, 0]
        resp = self._spi.xfer2(cmd)
        value = ((resp[1] & 3) << 8) | resp[2]
        return value

    def read(self) -> dict:
        """Returns {'raw': int, 'aqi': float, 'label': str}"""
        raw = self._read_adc(MCP3008_CHANNEL)
        if raw == -1:
            return self._simulated()

        # Convert raw (0–1023) → approximate AQI-like 0–500 scale
        aqi = round((raw / 1023.0) * 500, 1)
        label = self._label(raw)

        return {"raw": raw, "aqi": aqi, "label": label}

    def _label(self, raw: int) -> str:
        if raw < 300:
            return "Good"
        elif raw < 600:
            return "Moderate"
        elif raw < 800:
            return "Unhealthy"
        else:
            return "Hazardous"

    def _simulated(self) -> dict:
        import random
        raw = int(random.gauss(250, 60))
        raw = max(0, min(1023, raw))
        return {"raw": raw, "aqi": round((raw/1023)*500, 1), "label": self._label(raw)}

    def cleanup(self):
        if self._spi:
            try:
                self._spi.close()
            except:
                pass
