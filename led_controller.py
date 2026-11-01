# led_controller.py — NeoPixel LED Ring via adafruit_raspberry_pi5_neopixel_write
import logging, colorsys, threading, time
logger = logging.getLogger(__name__)

try:
    import board
    import adafruit_raspberry_pi5_neopixel_write as npw
    _PIN = board.D18
    HW_AVAILABLE = True
except ImportError:
    HW_AVAILABLE = False
    logger.warning("adafruit_raspberry_pi5_neopixel_write not available — LEDs simulated")

from config import LED_COUNT, LED_BRIGHTNESS

def _hsv(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h/360, s, v)
    return int(r*255), int(g*255), int(b*255)

class LEDController:
    def __init__(self):
        self._buf = bytearray(LED_COUNT * 3)
        self._simulated = not HW_AVAILABLE
        self._brightness = LED_BRIGHTNESS / 255.0
        self._mode = "off"
        self._step = 0
        self._running = False
        self._thread = None
        self._lock = threading.Lock()
        if HW_AVAILABLE:
            logger.info(f"LED ring ready: {LED_COUNT} LEDs on GPIO 18")

    def _write(self):
        if not self._simulated:
            npw.neopixel_write(_PIN, self._buf)

    def _set(self, i, r, g, b):
        br = self._brightness
        self._buf[i*3]   = int(r * br)
        self._buf[i*3+1] = int(g * br)
        self._buf[i*3+2] = int(b * br)

    def set_mode(self, mode):
        with self._lock:
            self._mode = mode
            self._step = 0
        logger.info(f"LED mode → {mode}")

    def off(self):
        self._buf = bytearray(LED_COUNT * 3)
        self._write()

    def solid(self, r, g, b):
        for i in range(LED_COUNT):
            self._set(i, r, g, b)
        self._write()

    def rainbow(self, step):
        for i in range(LED_COUNT):
            hue = (i * 360 // LED_COUNT + step * 2) % 360
            self._set(i, *_hsv(hue, 1.0, 1.0))
        self._write()

    def chase(self, step, r, g, b):
        for i in range(LED_COUNT):
            dist = (i - (step * 3) % LED_COUNT) % LED_COUNT
            fade = max(0, 1.0 - dist / 12)
            self._set(i, int(r*fade), int(g*fade), int(b*fade))
        self._write()

    def pulse(self, step, r, g, b):
        for i in range(LED_COUNT):
            dist = (i - (step // 2) % LED_COUNT) % LED_COUNT
            fade = max(0, 1.0 - dist / 20)
            self._set(i, int(r*fade), int(g*fade), int(b*fade))
        self._write()

    def _loop(self):
        while self._running:
            with self._lock:
                mode = self._mode
                step = self._step
                self._step += 1

            if mode == "off":
                self.off()
                time.sleep(0.1)
            elif mode in ("rainbow", "good"):
                self.rainbow(step)
                time.sleep(0.03)
            elif mode == "warning":
                self.chase(step, 255, 140, 0)
                time.sleep(0.04)
            elif mode == "danger":
                self.pulse(step, 255, 0, 0)
                time.sleep(0.02)
            elif mode == "idle":
                self.chase(step, 0, 80, 120)
                time.sleep(0.06)
            else:
                self.off()
                time.sleep(0.1)

    def start(self):
        if not self._running:
            self._running = True
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()
            logger.info("LED animation loop started")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=1)
        self.cleanup()

    def cleanup(self):
        self.off()