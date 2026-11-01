# sensors/pms5003.py — Particulate Matter PM2.5 / PM10 via PMS5003

import struct
import logging
import threading
import time

logger = logging.getLogger(__name__)

try:
    import serial
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False
    logger.warning("pyserial not installed — PMS5003 will return simulated data")

from config import PMS5003_PORT, PMS5003_BAUDRATE

# PMS5003 sends 32-byte frames starting with 0x42 0x4d
FRAME_START = b'\x42\x4d'
FRAME_LENGTH = 32


class PMS5003Sensor:
    def __init__(self):
        self._serial = None
        self._lock = threading.Lock()
        self._last = None
        self._init_serial()

    def _init_serial(self):
        if not SERIAL_AVAILABLE:
            return
        try:
            self._serial = serial.Serial(
                port=PMS5003_PORT,
                baudrate=PMS5003_BAUDRATE,
                timeout=2,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
            )
            logger.info(f"PMS5003 initialized on {PMS5003_PORT}")
        except Exception as e:
            logger.error(f"PMS5003 serial init failed: {e}")
            self._serial = None

    def _read_frame(self) -> bytes | None:
        """Read one complete 32-byte frame from the sensor."""
        if self._serial is None:
            return None
        try:
            # Sync to start bytes
            for _ in range(100):
                if self._serial.read(1) == b'\x42':
                    if self._serial.read(1) == b'\x4d':
                        # Got start, read rest of frame
                        rest = self._serial.read(30)
                        if len(rest) == 30:
                            return FRAME_START + rest
            return None
        except Exception as e:
            logger.error(f"PMS5003 read error: {e}")
            return None

    def _parse_frame(self, frame: bytes) -> dict | None:
        """Parse 32-byte PMS5003 frame."""
        if len(frame) != FRAME_LENGTH:
            return None

        # Verify checksum
        checksum = sum(frame[:30]) & 0xFFFF
        frame_checksum = (frame[30] << 8) | frame[31]
        if checksum != frame_checksum:
            logger.warning("PMS5003 checksum mismatch")
            return None

        # Unpack 13 uint16 values (bytes 4–29)
        data = struct.unpack(">HHHHHHHHHHHHH", frame[4:30])
        return {
            "pm1_cf":  data[0],   # PM1.0 CF=1 µg/m³
            "pm25_cf": data[1],   # PM2.5 CF=1 µg/m³
            "pm10_cf": data[2],   # PM10  CF=1 µg/m³
            "pm1":     data[3],   # PM1.0 atmospheric µg/m³
            "pm25":    data[4],   # PM2.5 atmospheric µg/m³
            "pm10":    data[5],   # PM10  atmospheric µg/m³
        }

    def read(self) -> dict:
        """Returns {'pm25': float, 'pm10': float, 'pm1': float}"""
        with self._lock:
            frame = self._read_frame()
            if frame:
                parsed = self._parse_frame(frame)
                if parsed:
                    self._last = parsed
                    return parsed

            if self._last:
                return self._last
            return self._simulated()

    def _simulated(self) -> dict:
        import random
        return {
            "pm1":     round(random.uniform(2, 8),  1),
            "pm25":    round(random.uniform(4, 15), 1),
            "pm10":    round(random.uniform(8, 25), 1),
            "pm1_cf":  0, "pm25_cf": 0, "pm10_cf": 0,
        }

    def cleanup(self):
        if self._serial:
            try:
                self._serial.close()
            except:
                pass
