#!/usr/bin/env sh
set -eu
tmpdir=$(mktemp -d)
port=${MQTT_TEST_PORT:-18884}
broker_pid=""
cleanup() {
  for pid in "$broker_pid"; do
    if [ -n "$pid" ]; then
      kill "$pid" 2>/dev/null || true
      wait "$pid" 2>/dev/null || true
    fi
  done
  rm -f "$tmpdir/broker.log"
  rmdir "$tmpdir"
}
trap cleanup 0
trap 'exit 130' INT
trap 'exit 143' TERM
# Mosquitto 2.x without a config uses anonymous, nonpersistent, loopback-only
# mode. Avoid a private /tmp config that packaged brokers may not be able to read.
mosquitto -p "$port" > "$tmpdir/broker.log" 2>&1 &
broker_pid=$!
ready=0
for attempt in 1 2 3 4 5 6 7 8 9 10; do
  if ! kill -0 "$broker_pid" 2>/dev/null; then
    cat "$tmpdir/broker.log" >&2
    exit 1
  fi
  if mosquitto_pub -h 127.0.0.1 -p "$port" -t lab/ready -m ok 2>/dev/null; then
    ready=1
    break
  fi
  sleep 1
done
[ "$ready" = 1 ] || { cat "$tmpdir/broker.log" >&2; exit 1; }
python "$(dirname "$0")/check_roundtrip.py" --port "$port"
