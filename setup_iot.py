
from database.db import get_connection

# Our test house
HOUSE_ID = 3

# Living Room 1
ROOM_ID = 15

# ESP32 identifier
DEVICE_UID = "ESP32_HOME_001"

connection = get_connection()

try:
    # Register the ESP32
    connection.execute("""
        INSERT OR IGNORE INTO devices
        (house_id, device_uid, name, status)
        VALUES (?, ?, ?, ?)
    """, (
        HOUSE_ID,
        DEVICE_UID,
        "ESP32 Main Controller",
        "online"
    ))

    device = connection.execute("""
        SELECT id FROM devices
        WHERE device_uid = ?
    """, (DEVICE_UID,)).fetchone()

    device_id = device["id"]

    # Register the sensors
    sensors = [
        ("DHT22 Temperature", "temperature", "DHT22_TEMP_001"),
        ("DHT22 Humidity", "humidity", "DHT22_HUM_001"),
        ("PIR Motion", "motion", "PIR_001")
    ]

    for name, sensor_type, sensor_uid in sensors:
        connection.execute("""
            INSERT OR IGNORE INTO sensors
            (room_id, name, sensor_type, device_id, sensor_uid)
            VALUES (?, ?, ?, ?, ?)
        """, (
            ROOM_ID,
            name,
            sensor_type,
            device_id,
            sensor_uid
        ))

    connection.commit()
    print("ESP32 and sensors registered successfully!")

except Exception as error:
    connection.rollback()
    print("Error:", error)

finally:
    connection.close()
