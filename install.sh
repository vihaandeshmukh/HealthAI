#!/bin/bash
# install.sh — Setup script for Predictive AI Health Machine
# Run as: sudo bash install.sh  (needs sudo for system packages)

set -e
echo "════════════════════════════════════════════════"
echo "  🏥  Health AI Machine — Setup Script"
echo "════════════════════════════════════════════════"

# ── System packages ────────────────────────────────────────
echo "[1/6] Installing system packages..."
apt-get update -q
apt-get install -y -q \
    python3-pip \
    python3-venv \
    python3-dev \
    portaudio19-dev \
    libatlas-base-dev \
    libjpeg-dev \
    espeak \
    alsa-utils \
    git \
    i2c-tools \
    python3-smbus \
    raspi-config

# ── Enable interfaces ──────────────────────────────────────
echo "[2/6] Enabling SPI, I2C, UART, Serial..."
raspi-config nonint do_spi 0
raspi-config nonint do_i2c 0
raspi-config nonint do_serial_hw 0
raspi-config nonint do_serial_cons 1  # Disable console on serial

# Disable Bluetooth UART conflict (needed for PMS5003 on /dev/ttyAMA0)
echo "Disabling Bluetooth UART conflict..."
if ! grep -q "dtoverlay=disable-bt" /boot/config.txt 2>/dev/null && \
   ! grep -q "dtoverlay=disable-bt" /boot/firmware/config.txt 2>/dev/null; then
    CONFIG_FILE="/boot/firmware/config.txt"
    [ -f "/boot/config.txt" ] && CONFIG_FILE="/boot/config.txt"
    echo "dtoverlay=disable-bt" >> "$CONFIG_FILE"
    echo "enable_uart=1"        >> "$CONFIG_FILE"
fi

# ── Python venv ────────────────────────────────────────────
echo "[3/6] Creating Python virtual environment..."
INSTALL_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$INSTALL_DIR"

python3 -m venv venv --system-site-packages
source venv/bin/activate

pip install --upgrade pip -q

# ── Python packages ────────────────────────────────────────
echo "[4/6] Installing Python packages..."

# Core web
pip install flask flask-cors -q

# Sensors
pip install adafruit-circuitpython-bme280 adafruit-blinka spidev pyserial smbus2 -q
# Audio
pip install pyaudio numpy -q

# LEDs (rpi_ws281x needs to be built)
pip install rpi-ws281x -q

# Misc
pip install RPi.GPIO -q

# ── Ollama ─────────────────────────────────────────────────
echo "[5/6] Installing Ollama..."
if ! command -v ollama &> /dev/null; then
    curl -fsSL https://ollama.com/install.sh | sh
else
    echo "  Ollama already installed: $(ollama --version)"
fi

echo ""
echo "  ┌─────────────────────────────────────────────┐"
echo "  │  Pull a model (recommended for Pi 5):        │"
echo "  │    ollama pull llama3.2                       │"
echo "  │  or smaller:                                  │"
echo "  │    ollama pull tinyllama                      │"
echo "  │    ollama pull phi3.5                         │"
echo "  └─────────────────────────────────────────────┘"

# ── Systemd service ────────────────────────────────────────
echo "[6/6] Creating systemd service..."

cat > /etc/systemd/system/health-machine.service << EOF
[Unit]
Description=Predictive AI Health Machine
After=network.target ollama.service
Wants=ollama.service

[Service]
Type=simple
User=pi
WorkingDirectory=${INSTALL_DIR}
ExecStart=${INSTALL_DIR}/venv/bin/python ${INSTALL_DIR}/main.py
Restart=always
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable health-machine.service

echo ""
echo "════════════════════════════════════════════════"
echo "  ✅  Setup complete!"
echo ""
echo "  Start service:   sudo systemctl start health-machine"
echo "  View logs:       journalctl -u health-machine -f"
echo "  Manual run:      source venv/bin/activate && python main.py"
echo "  Dashboard:       http://localhost:5000"
echo ""
echo "  ⚠  REBOOT RECOMMENDED to apply UART/SPI/I2C changes"
echo "      sudo reboot"
echo "════════════════════════════════════════════════"
