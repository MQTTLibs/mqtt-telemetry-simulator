import argparse
import json
import math
import os
import threading
import time

from . import readings


def parser():
    result = argparse.ArgumentParser(description="Generate seeded sensor JSON or publish it to MQTT")
    result.add_argument("--devices", type=int, default=3)
    result.add_argument("--count", type=int, default=10, help="readings per device")
    result.add_argument("--seed", type=int, default=42)
    result.add_argument("--interval", type=float, default=1.0, help="seconds between frames")
    result.add_argument("--prefix", default="lab/sensors")
    result.add_argument("--host", default="localhost")
    result.add_argument("--port", type=int, default=1883)
    result.add_argument("--qos", type=int, choices=(0, 1, 2), default=1)
    result.add_argument("--tls", action="store_true", help="use verified system CA certificates")
    result.add_argument("--ca-file", help="custom trusted CA; requires --tls")
    result.add_argument("--dry-run", action="store_true", help="emit JSONL without network or delays")
    return result


def validate(args):
    if not 1 <= args.devices <= 10000 or not 1 <= args.count <= 100000:
        raise ValueError("devices must be 1..10000; count must be 1..100000")
    if not math.isfinite(args.interval) or args.interval < 0:
        raise ValueError("interval must be finite and nonnegative")
    if not 1 <= args.port <= 65535:
        raise ValueError("port must be 1..65535")
    if not args.prefix or any(c in args.prefix for c in "+#\x00"):
        raise ValueError("prefix must be nonempty and cannot contain +, # or NUL")
    if len((args.prefix + "/sensor-10000/telemetry").encode("utf-8")) > 65535:
        raise ValueError("resulting MQTT topic exceeds 65535 bytes")
    if args.ca_file and not args.tls:
        raise ValueError("--ca-file requires --tls")


def records(args):
    for payload in readings(args.devices, args.count, args.seed):
        yield {"topic": f"{args.prefix}/{payload['device_id']}/telemetry", "payload": payload}


def publish(args):
    try:
        import paho.mqtt.client as mqtt
    except ImportError as exc:
        raise RuntimeError("install MQTT support: python -m pip install '.[mqtt]'") from exc
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    username = os.environ.get("MQTT_USERNAME")
    password = os.environ.get("MQTT_PASSWORD")
    if password is not None and not username:
        raise ValueError("MQTT_PASSWORD requires MQTT_USERNAME")
    if username:
        client.username_pw_set(username, password)
    if args.tls:
        client.tls_set(ca_certs=args.ca_file)
    connected = threading.Event()
    connection_errors = []

    def on_connect(_client, _userdata, _flags, reason_code, _properties):
        if reason_code.is_failure:
            connection_errors.append(str(reason_code))
        connected.set()

    client.on_connect = on_connect
    # Bound the blocking socket connection as well as the subsequent CONNACK wait.
    client.connect_timeout = 10.0
    try:
        client.connect(args.host, args.port, keepalive=30)
        client.loop_start()
        if not connected.wait(10):
            raise RuntimeError("broker did not acknowledge the connection within 10 seconds")
        if connection_errors:
            raise RuntimeError("broker rejected connection: " + connection_errors[0])
        for index, record in enumerate(records(args)):
            if index and index % args.devices == 0:
                time.sleep(args.interval)
            info = client.publish(record["topic"], json.dumps(record["payload"]), qos=args.qos, retain=False)
            if info.rc != mqtt.MQTT_ERR_SUCCESS:
                raise RuntimeError(f"publish failed with code {info.rc}")
            info.wait_for_publish(timeout=10)
            if not info.is_published():
                raise RuntimeError("publish acknowledgement timed out")
            print(json.dumps(record), flush=True)
    finally:
        client.disconnect()
        client.loop_stop()


def main(argv=None):
    cli = parser()
    args = cli.parse_args(argv)
    try:
        validate(args)
        if args.dry_run:
            for record in records(args):
                print(json.dumps(record))
        else:
            publish(args)
    except (ValueError, OSError, RuntimeError) as exc:
        cli.exit(1, f"mqtt-sim: {exc}\n")
    except KeyboardInterrupt:
        cli.exit(130, "mqtt-sim: interrupted\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
