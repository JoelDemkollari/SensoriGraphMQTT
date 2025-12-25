import time
import random
import json
import threading
import paho.mqtt.client as mqtt

BROKER = "test.mosquitto.org"

SENSORS = {
    "temperature": {
        "topic": "dmk_sensors/temperature",
        "unit": "°C",
        "min": 18,
        "max": 30,
        "interval": 1.0,
    },
    "humidity": {
        "topic": "dmk_sensors/humidity",
        "unit": "%",
        "min": 30,
        "max": 90,
        "interval": 2.0,
    },
    "pressure": {
        "topic": "dmk_sensors/pressure",
        "unit": "hPa",
        "min": 980,
        "max": 1050,
        "interval": 3.0,
    },
}

def generate_payload(sensor_name, cfg):
    value = round(random.uniform(cfg["min"], cfg["max"]), 2)
    return {
        "sensor": sensor_name,
        "value": value,
        "unit": cfg["unit"],
        "timestamp": time.time(),
    }

def sensor_loop(sensor_name, cfg, client):
    topic = cfg["topic"]
    while True:
        payload = generate_payload(sensor_name, cfg)
        client.publish(topic, json.dumps(payload))
        print(f"[{sensor_name}] Published:", payload)
        time.sleep(cfg["interval"])

def main():
    client = mqtt.Client()
    client.connect(BROKER, 1883)
    print("Sensor simulator started")

    for sensor_name, cfg in SENSORS.items():
        t = threading.Thread(
            target=sensor_loop,
            args=(sensor_name, cfg, client),
            daemon=True,
        )
        t.start()

    while True:
        time.sleep(5)

if __name__ == "__main__":
    main()
