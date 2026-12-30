import logging
from collections import deque
from config import LOG_LEVEL, LOG_FILE, METRICS_WINDOW_SECONDS


def create_logger():
    logger = logging.getLogger("VirtualMouse")
    level = getattr(logging, LOG_LEVEL, logging.INFO)
    logger.setLevel(level)
    logger.propagate = False

    if not logger.handlers:
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        file_handler.setFormatter(formatter)
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        logger.addHandler(stream_handler)

    return logger


class RuntimeMetrics:
    def __init__(self, window_seconds=METRICS_WINDOW_SECONDS):
        self.samples = deque()
        self.window_seconds = window_seconds

    def add(self, timestamp, processing_seconds):
        self.samples.append((timestamp, processing_seconds))
        cutoff = timestamp - self.window_seconds
        while self.samples and self.samples[0][0] < cutoff:
            self.samples.popleft()

    def fps(self):
        if len(self.samples) < 2:
            return 0.0
        elapsed = self.samples[-1][0] - self.samples[0][0]
        return (len(self.samples) - 1) / elapsed if elapsed > 0 else 0.0

    def latency_ms(self):
        if not self.samples:
            return 0.0
        values = sorted(x[1] * 1000 for x in self.samples)
        return values[len(values) // 2]
