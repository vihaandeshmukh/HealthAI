# config.py — All hardware pins, thresholds, and settings

# ─── GPIO Pins ────────────────────────────────────────────
DHT11_PIN = 17           # GPIO 4 (Pin 7)
LED_PIN   = 18          # GPIO 18 (PWM)
LED_COUNT = 90          # Number of LEDs in ring

# SPI (MCP3008) — hardware SPI via /dev/spidev0.0
MCP3008_CHANNEL = 0     # MQ135 connected to channel 0

# PMS5003 Serial
PMS5003_PORT     = "/dev/ttyAMA0"   # or /dev/ttyS0
PMS5003_BAUDRATE = 9600


# USB Mic — PortAudio device index (0 = default)
MIC_DEVICE_INDEX   = None   # None = auto-detect
MIC_SAMPLE_RATE    = 48000
MIC_CHUNK_SIZE     = 1024
MIC_RECORD_SECONDS = 1

# USB Speaker
SPEAKER_DEVICE = "default"

# ─── Sensor Thresholds ───────────────────────────────────
THRESHOLDS = {
    "temperature": {
        "good":    (18, 24),    # °C  ideal range
        "warning": (15, 28),
        "danger":  (10, 35),
    },
    "humidity": {
        "good":    (40, 60),    # % RH ideal
        "warning": (30, 70),
        "danger":  (20, 80),
    },
    "air_quality": {
        # MQ135 ADC raw value (0–1023); higher = worse air
        "good":    (0,   300),
        "warning": (300, 600),
        "danger":  (600, 1023),
    },
    "pm25": {
        # µg/m³ — WHO guidelines
        "good":    (0,  12),
        "warning": (12, 35),
        "danger":  (35, 500),
    },
    "pm10": {
        "good":    (0,  50),
        "warning": (50, 100),
        "danger":  (100, 600),
    },
    "noise_db": {
        "good":    (0,  55),    # dB
        "warning": (55, 70),
        "danger":  (70, 140),
    },
}

# ─── LED Colors ───────────────────────────────────────────
LED_BRIGHTNESS = 180    # 0–255

LED_COLORS = {
    "rainbow":  None,           # Animated rainbow
    "good":     (0, 255, 100),  # Emerald green
    "warning":  (255, 165, 0),  # Amber
    "danger":   (255, 30,  30), # Red
    "critical": (180, 0,  255), # Purple pulse
    "idle":     (20,  20,  60), # Dim blue
}

# ─── Ollama AI ────────────────────────────────────────────
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL    = "llama3.2"    # Change to any model you have pulled
OLLAMA_TIMEOUT = 600

AI_SYSTEM_PROMPT = """You are a predictive environmental health AI assistant built into a physical health monitoring device. 
You analyze real-time sensor data (temperature, humidity, air quality, particulates PM2.5/PM10, noise levels) 
and provide:
1. A brief health risk assessment (2-3 sentences)
2. Specific actionable recommendations to prevent illness
3. Predictions about potential health impacts if conditions persist

Be concise, practical, and science-based. Use plain language. 
Format your response with clear sections: ASSESSMENT | RECOMMENDATIONS | PREDICTION.
Never be alarmist — be helpful and reassuring where possible."""

# ─── Flask Server ─────────────────────────────────────────
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
FLASK_DEBUG = False

# How often sensors are polled (seconds)
SENSOR_POLL_INTERVAL = 5

# How often AI analysis runs (seconds)
AI_ANALYSIS_INTERVAL = 60
