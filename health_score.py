# health_score.py — Weighted health score from all sensor readings

from config import THRESHOLDS


def _score_value(key: str, value: float) -> tuple[float, str]:
    """
    Returns (score 0–100, status) for a single sensor value.
    100 = perfect, 0 = critical.
    """
    t = THRESHOLDS.get(key)
    if t is None:
        return 75.0, "unknown"

    good_lo,    good_hi    = t["good"]
    warn_lo,    warn_hi    = t["warning"]
    danger_lo,  danger_hi  = t["danger"]

    if good_lo <= value <= good_hi:
        # Score 80–100 based on how centered the value is in good range
        mid = (good_lo + good_hi) / 2
        half = (good_hi - good_lo) / 2
        dist = abs(value - mid) / (half + 1e-6)
        score = 100 - (dist * 20)
        return round(score, 1), "good"

    elif warn_lo <= value <= warn_hi:
        # Score 50–80
        if value < good_lo:
            ratio = (good_lo - value) / (good_lo - warn_lo + 1e-6)
        else:
            ratio = (value - good_hi) / (warn_hi - good_hi + 1e-6)
        score = 80 - (ratio * 30)
        return round(max(50.0, score), 1), "warning"

    elif danger_lo <= value <= danger_hi:
        # Score 10–50
        if value < warn_lo:
            ratio = (warn_lo - value) / (warn_lo - danger_lo + 1e-6)
        else:
            ratio = (value - warn_hi) / (danger_hi - warn_hi + 1e-6)
        score = 50 - (ratio * 40)
        return round(max(10.0, score), 1), "danger"

    else:
        return 0.0, "critical"


# Weights must sum to 1.0
WEIGHTS = {
    "pm25":        0.30,   # Highest health impact
    "pm10":        0.15,
    "air_quality": 0.20,
    "temperature": 0.15,
    "humidity":    0.10,
    "noise_db":    0.10,
}


def calculate(readings: dict) -> dict:
    """
    readings: {
      'temperature': float,
      'humidity':    float,
      'air_quality': int,   # raw ADC
      'pm25':        float,
      'pm10':        float,
      'noise_db':    float,
    }

    Returns:
    {
      'overall': float,         # 0–100
      'status':  str,           # good / warning / danger / critical
      'breakdown': { key: {'score': float, 'status': str} },
    }
    """
    breakdown = {}
    total_score = 0.0

    for key, weight in WEIGHTS.items():
        value = readings.get(key)
        if value is None:
            score, status = 75.0, "unknown"
        else:
            score, status = _score_value(key, float(value))
        breakdown[key] = {"score": score, "status": status, "weight": weight}
        total_score += score * weight

    overall = round(total_score, 1)

    if overall >= 80:
        status = "good"
    elif overall >= 60:
        status = "warning"
    elif overall >= 35:
        status = "danger"
    else:
        status = "critical"

    return {
        "overall": overall,
        "status":  status,
        "breakdown": breakdown,
    }
