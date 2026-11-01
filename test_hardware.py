#!/usr/bin/env python3
# test_hardware.py — Verify each sensor works independently before running main.py
# Usage: sudo python3 test_hardware.py

import sys
import time

PASS = "✅"
FAIL = "❌"
WARN = "⚠️ "

def section(title):
    print(f"\n{'─'*50}")
    print(f"  {title}")
    print(f"{'─'*50}")

def test_dht11():
    section("DHT11 — Temperature & Humidity (GPIO 4)")
    try:
        import adafruit_dht, board
        sensor = adafruit_dht.DHT11(board.D4, use_pulseio=False)
        for i in range(5):
            try:
                t = sensor.temperature
                h = sensor.humidity
                if t and h:
                    print(f"  {PASS} Temperature: {t}°C  Humidity: {h}%")
                    sensor.exit()
                    return True
            except RuntimeError:
                time.sleep(0.5)
        print(f"  {FAIL} DHT11 returned no data after 5 attempts")
        sensor.exit()
    except Exception as e:
        print(f"  {FAIL} {e}")
    return False

def test_mq135():
    section("MQ135 — Air Quality via MCP3008 SPI (CE0)")
    try:
        import spidev
        spi = spidev.SpiDev()
        spi.open(0, 0)
        spi.max_speed_hz = 1_350_000
        spi.mode = 0b00
        cmd  = [1, (8 + 0) << 4, 0]
        resp = spi.xfer2(cmd)
        val  = ((resp[1] & 3) << 8) | resp[2]
        spi.close()
        print(f"  {PASS} ADC Channel 0 raw value: {val} / 1023")
        return True
    except Exception as e:
        print(f"  {FAIL} {e}")
        print("  → Check SPI is enabled: sudo raspi-config → Interface Options → SPI")
    return False

def test_pms5003():
    section("PMS5003 — Particulates UART (/dev/ttyAMA0)")
    try:
        import serial
        s = serial.Serial("/dev/ttyAMA0", 9600, timeout=3)
        start = time.time()
        while time.time() - start < 5:
            byte = s.read(1)
            if byte == b'\x42':
                if s.read(1) == b'\x4d':
                    rest = s.read(30)
                    if len(rest) == 30:
                        import struct
                        data = struct.unpack(">HHHHHHHHHHHHH", rest[0:26])
                        print(f"  {PASS} PM1.0={data[3]}µg  PM2.5={data[4]}µg  PM10={data[5]}µg")
                        s.close()
                        return True
        print(f"  {FAIL} No valid frame received in 5 seconds")
        s.close()
    except Exception as e:
        print(f"  {FAIL} {e}")
        print("  → Check UART is enabled and BT is disabled in /boot/config.txt")
    return False

def test_microphone():
    section("USB Microphone — Ambient Noise")
    try:
        import pyaudio, numpy as np, math
        pa     = pyaudio.PyAudio()
        count  = pa.get_device_count()
        mics   = [(i, pa.get_device_info_by_index(i)['name'])
                  for i in range(count)
                  if pa.get_device_info_by_index(i).get('maxInputChannels', 0) > 0]
        print(f"  Found {len(mics)} input device(s):")
        for idx, name in mics:
            print(f"    [{idx}] {name}")

        stream = pa.open(format=pyaudio.paInt16, channels=1, rate=48000,
                         input=True, frames_per_buffer=1024)
        data   = np.frombuffer(stream.read(1024*5, exception_on_overflow=False), dtype=np.int16)
        rms    = math.sqrt(max(np.mean(data.astype(np.float32)**2), 1e-10))
        db     = 20 * math.log10(rms / 32768.0) + 90.0
        stream.stop_stream(); stream.close(); pa.terminate()
        print(f"  {PASS} Noise level: {db:.1f} dB")
        return True
    except Exception as e:
        print(f"  {FAIL} {e}")
    return False

def test_rtc():
    from datetime import datetime
    section("RTC Module — Disabled (using system time)")
    print(f"  ⚠️  RTC removed — system time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    return True

def test_leds():
    section("LED Ring — NeoPixel 90 LEDs (GPIO 18, Pi 5)")
    try:
        import board
        import adafruit_raspberry_pi5_neopixel_write as npw
        buf = bytearray(90 * 3)
        for i in range(90):
            buf[i*3]=0; buf[i*3+1]=0; buf[i*3+2]=255
        npw.neopixel_write(board.D18, buf)
        import time; time.sleep(1)
        npw.neopixel_write(board.D18, bytearray(90 * 3))
        print(f"  {PASS} LED ring lit blue for 1 second — did you see it?")
        return True
    except Exception as e:
        print(f"  {FAIL} {e}")
        return False

def test_ollama():
    section("Ollama AI — http://localhost:11434")
    try:
        import urllib.request, json
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=3) as r:
            body   = json.loads(r.read())
            models = [m['name'] for m in body.get('models', [])]
        if models:
            print(f"  {PASS} Ollama online. Models: {', '.join(models)}")
        else:
            print(f"  {WARN} Ollama online but no models pulled.")
            print("        Run: ollama pull llama3.2")
        return True
    except Exception as e:
        print(f"  {FAIL} Ollama not reachable: {e}")
        print("  → Start with: ollama serve")
        print("  → Pull model: ollama pull llama3.2")
    return False

if __name__ == "__main__":
    print("╔══════════════════════════════════════════════════╗")
    print("║   🏥  Health AI Machine — Hardware Test Suite    ║")
    print("╚══════════════════════════════════════════════════╝")

    results = {
        "DHT11":       test_dht11(),
        "MQ135":       test_mq135(),
        "PMS5003":     test_pms5003(),
        "Microphone":  test_microphone(),
        "RTC":         test_rtc(),
        "LEDs":        test_leds(),
        "Ollama":      test_ollama(),
    }

    section("SUMMARY")
    all_pass = True
    for name, ok in results.items():
        icon = PASS if ok else FAIL
        print(f"  {icon}  {name}")
        if not ok: all_pass = False

    print()
    if all_pass:
        print("  All systems nominal! Run: python main.py")
    else:
        print("  Some components failed. Fix issues above, then run: python main.py")
        print("  Note: main.py will use simulated data for failed sensors.")
