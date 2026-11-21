
import json
import paho.mqtt.client as mqtt
from database.db import get_connection

# MQTT configuration
BROKER = "broker.hivemq.com"
PORT = 1883
TOPIC = "smarthome/ESP32_HOME_001/data"


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connecté au broker MQTT !")
        client.subscribe(TOPIC)
        print("En attente des données ESP32...")
    else:
        print("Erreur de connexion MQTT :", rc)


def on_message(client, userdata, message):

    payload = message.payload.decode("utf-8")

    try:
        data = json.loads(payload)

        device_uid = data["device_id"]

        print("\nNouvelle donnée reçue :")
        print(data)

        connection = get_connection()

        try:
            # Find the ESP32 in the database
            device = connection.execute("""
                SELECT id FROM devices
                WHERE device_uid = ?
            """, (device_uid,)).fetchone()

            if device is None:
                print("ESP32 inconnu :", device_uid)
                return

            device_id = device["id"]

            # Update device status
            connection.execute("""
                UPDATE devices
                SET status = 'online',
                    last_seen = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (device_id,))

            # Map JSON fields to sensor types
            measurements = {
                "temperature": data["temperature"],
                "humidity": data["humidity"],
                "motion": data["motion"]
            }

            for sensor_type, value in measurements.items():

                # Find the corresponding sensor
                sensor = connection.execute("""
                    SELECT id FROM sensors
                    WHERE device_id = ?
                    AND sensor_type = ?
                """, (device_id, sensor_type)).fetchone()

                if sensor is None:
                    print("Capteur introuvable :", sensor_type)
                    continue

                # Save measurement
                connection.execute("""
                    INSERT INTO measurements (sensor_id, value)
                    VALUES (?, ?)
                """, (sensor["id"], float(value)))

                print(sensor_type, ":", value, "-> enregistré")

            connection.commit()
            print("Mesures enregistrées dans SQLite !")

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    except (json.JSONDecodeError, KeyError, ValueError) as error:
        print("Erreur dans les données reçues :", error)

    except Exception as error:
        print("Erreur base de données :", error)


# MQTT client
client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION1
)

client.on_connect = on_connect
client.on_message = on_message

print("Connexion au broker MQTT...")
client.connect(BROKER, PORT, 60)

client.loop_forever()
