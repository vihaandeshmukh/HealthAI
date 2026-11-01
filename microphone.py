# sensors/microphone.py — Ambient Noise Level (dB) via USB Microphone

import logging
import math

logger = logging.getLogger(__name__)

try:
    import pyaudio
    import numpy as np
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False
    logger.warning("pyaudio/numpy not installed — microphone will return simulated data")

from config import MIC_DEVICE_INDEX, MIC_SAMPLE_RATE, MIC_CHUNK_SIZE, MIC_RECORD_SECONDS


class MicrophoneSensor:
    def __init__(self):
        self._pa = None
        self._device_index = MIC_DEVICE_INDEX
        self._init_audio()

    def _init_audio(self):
        if not AUDIO_AVAILABLE:
            return
        try:
            self._pa = pyaudio.PyAudio()
            # Auto-detect USB mic if no index given
            if self._device_index is None:
                self._device_index = self._find_usb_mic()
            logger.info(f"Microphone initialized (device index: {self._device_index})")
        except Exception as e:
            logger.error(f"PyAudio init failed: {e}")
            self._pa = None

    def _find_usb_mic(self) -> int | None:
        """Find first USB input device."""
        if not self._pa:
            return None
        count = self._pa.get_device_count()
        for i in range(count):
            info = self._pa.get_device_info_by_index(i)
            name = info.get("name", "").lower()
            if info.get("maxInputChannels", 0) > 0 and (
                "usb" in name or "microphone" in name or "mic" in name
            ):
                logger.info(f"Found USB mic: {info['name']} (index {i})")
                return i
        # Fall back to default input
        try:
            return self._pa.get_default_input_device_info()["index"]
        except:
            return 0

    def read(self) -> dict:
        """Returns {'db': float, 'label': str}"""
        if not AUDIO_AVAILABLE or self._pa is None:
            return self._simulated()

        try:
            stream = self._pa.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=MIC_SAMPLE_RATE,
                input=True,
                input_device_index=self._device_index,
                frames_per_buffer=MIC_CHUNK_SIZE,
            )

            frames = []
            n_chunks = int(MIC_SAMPLE_RATE / MIC_CHUNK_SIZE * MIC_RECORD_SECONDS)
            for _ in range(n_chunks):
                data = stream.read(MIC_CHUNK_SIZE, exception_on_overflow=False)
                frames.append(data)

            stream.stop_stream()
            stream.close()

            # Convert to numpy array
            audio = np.frombuffer(b"".join(frames), dtype=np.int16).astype(np.float32)

            # RMS → dB SPL (reference: 32768 = 0 dBFS → mapped ~90 dB SPL)
            rms = math.sqrt(max(np.mean(audio ** 2), 1e-10))
            db  = 20 * math.log10(rms / 32768.0) + 90.0
            db  = round(max(0.0, min(140.0, db)), 1)

            return {"db": db, "label": self._label(db)}

        except Exception as e:
            logger.error(f"Microphone read error: {e}")
            return self._simulated()

    def _label(self, db: float) -> str:
        if db < 40:   return "Very Quiet"
        if db < 55:   return "Quiet"
        if db < 70:   return "Moderate"
        if db < 85:   return "Loud"
        return "Very Loud"

    def _simulated(self) -> dict:
        import random
        db = round(random.gauss(45, 8), 1)
        db = max(20, min(120, db))
        return {"db": db, "label": self._label(db)}

    def cleanup(self):
        if self._pa:
            try:
                self._pa.terminate()
            except:
                pass
