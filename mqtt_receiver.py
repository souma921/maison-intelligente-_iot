
import json
import paho.mqtt.client as mqtt
from database.db import get_connection

# ==========================================
# MQTT CONFIGURATION
# ==========================================

BROKER = "broker.hivemq.com"
PORT = 1883

DEVICE_UID = "ESP32_HOME_001"
TOPIC = "smarthome/ESP32_HOME_001/data"


# ==========================================
# MQTT CONNECTION
# ==========================================

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to MQTT broker!")
        client.subscribe(TOPIC)
        print("Subscribed to:", TOPIC)
        print("Waiting for ESP32 data...")
        print("BROKER:", BROKER)
        print("PORT:", PORT)
        print("TOPIC:", TOPIC)
    else:
        print("MQTT connection error:", rc)


# ==========================================
# RECEIVE ESP32 DATA
# ==========================================

def on_message(client, userdata, message):

    connection = None

    try:
        payload = message.payload.decode("utf-8")
        data = json.loads(payload)

        print("\nNew MQTT data received:")
        print(data)

        device_uid = data.get("device_id")

        if device_uid != DEVICE_UID:
            print("Unknown device:", device_uid)
            return

        connection = get_connection()

        device = connection.execute("""
            SELECT id
            FROM devices
            WHERE device_uid = ?
        """, (device_uid,)).fetchone()

        if device is None:
            print("ESP32 not registered in database!")
            return

        device_id = device["id"]

        # Update device status
        connection.execute("""
            UPDATE devices
            SET status = 'online',
                last_seen = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (device_id,))

        # ==================================
        # SAVE SENSOR MEASUREMENTS
        # ==================================

        measurements = {
            "temperature": data.get("temperature"),
            "humidity": data.get("humidity"),
            "motion": data.get("motion"),
            "gas": data.get("gas")
        }

        for sensor_type, value in measurements.items():

            if value is None:
                continue

            sensor = connection.execute("""
                SELECT id
                FROM sensors
                WHERE device_id = ?
                  AND sensor_type = ?
            """, (device_id, sensor_type)).fetchone()

            if sensor is None:
                print("Sensor not found:", sensor_type)
                continue

            connection.execute("""
                INSERT INTO measurements (sensor_id, value)
                VALUES (?, ?)
            """, (sensor["id"], float(value)))

            print(f"{sensor_type}: {value} saved")

        # ==================================
        # UPDATE LIVING ROOM ACTUATORS
        # ==================================

        if "light" in data:
            connection.execute("""
                UPDATE actuators
                SET status = ?
                WHERE name = 'Main Light'
                  AND actuator_type = 'light'
            """, (
                "on" if int(data["light"]) == 1 else "off",
            ))

        if "ac" in data:
            connection.execute("""
                UPDATE actuators
                SET status = ?,
                    target_temperature = ?
                WHERE name = 'Air Conditioner'
                  AND actuator_type = 'air_conditioner'
            """, (
                "on" if int(data["ac"]) == 1 else "off",
                float(data.get("target_temperature", 24))
            ))

        if "door" in data:
            connection.execute("""
                UPDATE actuators
                SET status = ?
                WHERE name = 'Smart Door'
                  AND actuator_type = 'door'
            """, (
                "open" if int(data["door"]) == 1 else "closed",
            ))

        connection.commit()

        print("All data saved successfully in SQLite!")

    except (json.JSONDecodeError, ValueError, TypeError) as error:
        print("Invalid MQTT data:", error)

    except Exception as error:
        if connection:
            connection.rollback()

        print("Database error:", error)

    finally:
        if connection:
            connection.close()


# ==========================================
# MQTT CLIENT
# ==========================================

client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION1
)

client.on_connect = on_connect
client.on_message = on_message

print("Connecting to MQTT broker...")

client.connect(BROKER, PORT, 60)

client.loop_forever()
