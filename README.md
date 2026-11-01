# 🏥 Predictive AI Health Machine

## Project Structure
```
health_machine/
├── main.py                 # Main launcher
├── config.py               # All config/pin definitions
├── sensors/
│   ├── __init__.py
│   ├── dht11.py            # Temperature & humidity
│   ├── mq135.py            # Air quality (MCP3008 ADC)
│   ├── pms5003.py          # Particulate matter PM2.5/PM10
│   ├── microphone.py       # Ambient noise dB
│   └── rtc.py              # Real-time clock
├── led_controller.py       # NeoPixel LED ring
├── alert_system.py         # Speaker beeps + visual alerts
├── ai_engine.py            # Ollama AI integration
├── health_score.py         # Health score calculator
├── api_server.py           # Flask API backend
├── static/
│   ├── index.html          # Main dashboard UI
│   ├── style.css           # Styles
│   └── app.js              # Frontend JS
├── requirements.txt
└── install.sh              # Setup script
```

## Setup
```bash
chmod +x install.sh
./install.sh
python main.py
```

## Access UI
Open browser on Pi: http://localhost:5000
Or from another device: http://<pi-ip>:5000
# HealthAI
