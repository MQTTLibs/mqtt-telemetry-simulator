"""Check the installed simulator against a real local broker, using SUBACK readiness."""
import argparse
import json
import subprocess
import sys
import threading
import uuid

import paho.mqtt.client as mqtt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18884)
    args = parser.parse_args()
    prefix = f"lab/test-{uuid.uuid4().hex}"
    ready, received_all = threading.Event(), threading.Event()
    received, errors = [], []
    subscriber = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    subscriber.connect_timeout = 5.0

    def on_connect(client, _userdata, _flags, reason, _properties):
        if reason.is_failure:
            errors.append(str(reason))
            ready.set()
        else:
            client.subscribe(prefix + "/#", qos=1)

    def on_subscribe(_client, _userdata, _mid, reasons, _properties):
        if any(reason.is_failure for reason in reasons):
            errors.append("subscription rejected")
        ready.set()

    def on_message(_client, _userdata, message):
        received.append({"topic": message.topic, "payload": json.loads(message.payload)})
        if len(received) >= 4:
            received_all.set()

    subscriber.on_connect = on_connect
    subscriber.on_subscribe = on_subscribe
    subscriber.on_message = on_message
    try:
        subscriber.connect(args.host, args.port)
        subscriber.loop_start()
        if not ready.wait(5) or errors:
            raise RuntimeError(f"subscription not ready: {errors}")
        result = subprocess.run(
            [sys.executable, "-m", "mqtt_telemetry_simulator", "--host", args.host,
             "--port", str(args.port), "--devices", "2", "--count", "2",
             "--interval", "0", "--qos", "1", "--prefix", prefix],
            text=True, capture_output=True, timeout=30, check=True,
        )
        published = [json.loads(line) for line in result.stdout.splitlines()]
        if not received_all.wait(10):
            raise RuntimeError(f"expected four messages, received {len(received)}")
        if len(published) != 4 or received != published:
            raise RuntimeError(f"payload/topic mismatch: {received!r} != {published!r}")
        print("PASS: four QoS 1 messages received with exact topics and payloads")
    finally:
        subscriber.disconnect()
        subscriber.loop_stop()


if __name__ == "__main__":
    main()
