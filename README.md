# MQTT Telemetry Simulator

Generate repeatable temperature and humidity payloads for dashboards, ingestion
pipelines and MQTT experiments. Python 3.10+. Dry runs use only the standard library;
publishing uses the [Paho Python client](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html).

```bash
python -m pip install .
mqtt-sim --dry-run --devices 2 --count 3 --seed 42 > samples.jsonl
```

Each line has a `topic` and JSON `payload`:

```json
{"topic":"lab/sensors/sensor-001/telemetry","payload":{"device_id":"sensor-001","sequence":0,"temperature_c":25.67,"humidity_pct":31.0}}
```

The same seed, device count and frame count produce identical output. Payloads
contain synthetic values and a sequence number, with no wall-clock timestamp.
`--count` means readings **per device**; total messages = devices × count.
`--interval` pauses between frames, each of which contains one message per device.
Dry runs have no network activity or delays. This is a functional fixture generator,
not a throughput benchmark or a physical sensor model.

## Publish locally

Start the companion [MQTT Local Lab](https://github.com/MQTTLibs/mqtt-local-lab), then:

```bash
python -m pip install '.[mqtt]'
mqtt-sim --host localhost --port 1883 --devices 3 --count 10 --qos 1
```

Messages are non-retained. Output appears after Paho reports each publish complete
(broker acknowledgement for QoS 1/2, socket transmission for QoS 0; this does not
confirm subscriber processing). Connection and per-message waits are bounded.
Failures exit 1; interruption exits 130.

For a broker requiring authentication, supply `MQTT_USERNAME` and `MQTT_PASSWORD`
through your environment. For TLS use `--tls --port 8883`; add `--ca-file ca.pem`
for a private CA. Hostname and certificate verification remain enabled.
The local lab uses anonymous loopback access; configure your own authentication
and TLS before connecting across untrusted networks.

## Development

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

CI also performs a QoS 1 publish/subscribe check against a local Mosquitto broker.

## Türkçe

Sabit seed ile tekrarlanabilir sanal sensör mesajları üretir. `--dry-run` ile broker
olmadan JSONL veri hazırlayabilir, MQTT desteği kurulduğunda yerel brokera yayın
yapabilirsiniz. MQTT kullanıcı bilgilerini kaynak koda eklemeyin. MIT lisanslıdır.
