"""Deterministic virtual sensor payloads."""
import random


def readings(devices=3, count=10, seed=42):
    """Yield count frames, each containing one reading per virtual device."""
    if not 1 <= devices <= 10000 or not 1 <= count <= 100000:
        raise ValueError("devices must be 1..10000; count must be 1..100000")
    rng = random.Random(seed)
    for sequence in range(count):
        for index in range(devices):
            yield {
                "device_id": f"sensor-{index + 1:03d}",
                "sequence": sequence,
                "temperature_c": round(rng.uniform(18.0, 30.0), 2),
                "humidity_pct": round(rng.uniform(30.0, 70.0), 2),
            }
