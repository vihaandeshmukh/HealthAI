# rtc.py — RTC hardware removed; uses system time
from datetime import datetime
import logging
logger = logging.getLogger(__name__)

class RTCModule:
    def __init__(self):
        logger.info("RTC disabled — using system time")

    def timestamp(self):
        return datetime.now().isoformat()

    def cleanup(self):
        pass
