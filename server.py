import json
import logging
import tornado.web
import tornado.websocket
import tornado.ioloop
import aiomqtt
import asyncio

BROKER = "test.mosquitto.org"

TOPICS = {
    "dmk_sensors/temperature": "temperature",
    "dmk_sensors/humidity": "humidity",
    "dmk_sensors/pressure": "pressure",
}

clientsPerSensor = {
    "temperature": set(),
    "humidity": set(),
    "pressure": set(),
}

SENSORS = {
    "temperature": {"label": "Temperatura", "unit": "°C"},
    "humidity": {"label": "Umidità", "unit": "%"},
    "pressure": {"label": "Pressione", "unit": "hPa"},
}

class SelectPageHandler(tornado.web.RequestHandler):
    def get(self):
        self.render("index.html")

class SensorPageHandler(tornado.web.RequestHandler):
    def get(self, sensor_id):
        sensor = SENSORS.get(sensor_id)
        if not sensor:
            self.set_status(404)
            self.write("Sensore non valido")
            return

        self.render(
            "sensor.html",
            sensor_id=sensor_id,
            sensor_label=sensor["label"],
            unit=sensor["unit"],
        )


class WSHandler(tornado.websocket.WebSocketHandler):
    def check_origin(self, origin):
        return True

    def open(self):
        self.sensor = None
        print("WebSocket opened")

    def on_message(self, message):
        msg = json.loads(message)

        if msg.get("action") == "subscribe":
            self.sensor = msg["sensor"]
            clientsPerSensor[self.sensor].add(self)

    def on_close(self):
        if self.sensor:
            clientsPerSensor[self.sensor].discard(self)
        print("WebSocket closed")


async def mqtt_listener():
    print("MQTT listener started")

    async with aiomqtt.Client(BROKER) as client:
        for topic in TOPICS:
            await client.subscribe(topic)

        async for message in client.messages:
            payload = json.loads(message.payload.decode())

            topic = message.topic.value
            sensor = TOPICS.get(topic)

            if not sensor:
                continue

            ws_message = json.dumps({
                "type": "sensor",
                "sensor": sensor,
                "data": payload,
            })

            for ws in list(clientsPerSensor[sensor]):
                ws.write_message(ws_message)


def main():
    logging.basicConfig(level=logging.INFO)

    app = tornado.web.Application(
        [
            (r"/select", SelectPageHandler),
            (r"/sensor/(.+)", SensorPageHandler),
            (r"/ws", WSHandler),
        ],
        template_path="templates",
    )

    app.listen(8888)
    print("Server running on http://localhost:8888/select")

    loop = tornado.ioloop.IOLoop.current()

    loop.spawn_callback(mqtt_listener)
    loop.start()


if __name__ == "__main__":
    main()
