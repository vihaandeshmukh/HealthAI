# alert_system.py — Speaker beeps + alert management

import threading
import time
import logging
import math
import struct
import wave
import os
import tempfile
import subprocess

logger = logging.getLogger(__name__)

ALSA_DEVICE = "plughw:U0x19080x1331,0"
SAMPLE_RATE = 48000
CHANNELS = 2


class AlertSystem:
    def __init__(self):
        self._alert_active = False
        self._current_level = "good"
        self._lock = threading.Lock()
        logger.info("Alert audio system initialized")

    def update(self, status: str):
        with self._lock:
            if self._current_level == status:
                return
            self._current_level = status

        logger.info(f"Alert status → {status}")

        if status == "danger":
            threading.Thread(target=self._beep_pattern, args=("warning",), daemon=True).start()
        elif status == "critical":
            threading.Thread(target=self._beep_pattern, args=("critical",), daemon=True).start()

    def play_startup_chime(self):
        threading.Thread(target=self._startup_chime, daemon=True).start()

    def announce(self, text: str):
        try:
            os.system(f'espeak "{text}" 2>/dev/null &')
        except:
            pass

    def _generate_wav(self, freq: float, duration: float, volume: float = 0.6) -> str:
        n = int(SAMPLE_RATE * duration)
        samples = []
        fade = min(0.01, duration / 4)

        for i in range(n):
            t = i / SAMPLE_RATE
            envelope = 1.0
            if t < fade:
                envelope = t / fade
            elif t > duration - fade:
                envelope = (duration - t) / fade

            s = int(volume * envelope * math.sin(2 * math.pi * freq * t) * 32767)
            samples.extend([s, s])  # stereo

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = f.name

        with wave.open(path, "w") as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))

        return path

    def _play_wav(self, path: str):
        try:
            subprocess.run(
                ["aplay", "-D", ALSA_DEVICE, "-q", path],
                timeout=10
            )
        except Exception as e:
            logger.error(f"Audio playback error: {e}")
        finally:
            try:
                os.unlink(path)
            except:
                pass

    def _beep_pattern(self, pattern: str):
        if pattern == "warning":
            for _ in range(2):
                self._play_wav(self._generate_wav(880, 0.3, 0.5))
                time.sleep(0.2)

        elif pattern == "critical":
            for _ in range(3):
                for _ in range(3):
                    self._play_wav(self._generate_wav(1200, 0.15, 0.8))
                    time.sleep(0.08)
                time.sleep(0.4)

    def _startup_chime(self):
        notes = [523, 659, 784, 1047]
        for freq in notes:
            self._play_wav(self._generate_wav(freq, 0.18, 0.4))
            time.sleep(0.05)

    def cleanup(self):
        pass