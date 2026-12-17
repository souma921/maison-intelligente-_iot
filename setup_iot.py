
from database.db import get_connection

# ==========================================
# 1. HOUSE AND ROOM IDENTIFIERS
# ==========================================

HOUSE_ID = 3

BEDROOM_1_ID = 12
BEDROOM_2_ID = 13
KITCHEN_ID = 14
LIVING_ROOM_ID = 15
BATHROOM_ID = 16

DEVICE_UID = "ESP32_HOME_001"

connection = get_connection()

try:

    # ==========================================
    # 2. REGISTER THE ESP32
    # ==========================================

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

    if device is None:
        raise Exception("ESP32 device registration failed.")

    device_id = device["id"]

    # ==========================================
    # 3. REGISTER AND ASSIGN SENSORS
    # ==========================================

    sensors = [
        # Living room
        (LIVING_ROOM_ID, "DHT22 Temperature",
         "temperature", "DHT22_TEMP_001"),

        (LIVING_ROOM_ID, "PIR Motion",
         "motion", "PIR_001"),

        # Kitchen
        (KITCHEN_ID, "MQ2 Gas Detector",
         "gas", "MQ2_GAS_001"),

        # Bathroom - second DHT22
        (LIVING_ROOM_ID, "DHT22 Humidity",
 "humidity", "DHT22_HUM_001")
    ]

    for room_id, name, sensor_type, sensor_uid in sensors:

        existing = connection.execute("""
            SELECT id FROM sensors
            WHERE sensor_uid = ?
        """, (sensor_uid,)).fetchone()

        if existing:
            # Update the existing sensor instead of duplicating it
            connection.execute("""
                UPDATE sensors
                SET room_id = ?,
                    name = ?,
                    sensor_type = ?,
                    device_id = ?
                WHERE sensor_uid = ?
            """, (
                room_id,
                name,
                sensor_type,
                device_id,
                sensor_uid
            ))

        else:
            connection.execute("""
                INSERT INTO sensors
                (room_id, name, sensor_type, device_id, sensor_uid)
                VALUES (?, ?, ?, ?, ?)
            """, (
                room_id,
                name,
                sensor_type,
                device_id,
                sensor_uid
            ))

    # ==========================================
    # 4. REGISTER ACTUATORS
    # ==========================================

    actuators = [
        # Living room - existing actuators
        (LIVING_ROOM_ID, "Air Conditioner",
         "air_conditioner", "off"),

        (LIVING_ROOM_ID, "Main Light",
         "light", "off"),

        (LIVING_ROOM_ID, "Smart Door",
         "door", "closed"),

        # Bedroom 1
        (BEDROOM_1_ID, "Bedroom 1 Light",
         "light", "off"),

        # Bedroom 2
        (BEDROOM_2_ID, "Bedroom 2 Light",
         "light", "off")
    ]

    for room_id, name, actuator_type, initial_status in actuators:

        existing = connection.execute("""
            SELECT id FROM actuators
            WHERE room_id = ?
            AND name = ?
            AND actuator_type = ?
        """, (
            room_id,
            name,
            actuator_type
        )).fetchone()

        if existing is None:
            connection.execute("""
                INSERT INTO actuators
                (room_id, name, actuator_type, status)
                VALUES (?, ?, ?, ?)
            """, (
                room_id,
                name,
                actuator_type,
                initial_status
            ))

    # ==========================================
    # 5. SAVE CHANGES
    # ==========================================

    connection.commit()

    print("ESP32 registered successfully!")
    print("Sensors registered and assigned successfully!")
    print("Actuators registered and assigned successfully!")

    print("\n--- SENSOR DISTRIBUTION ---")

    for sensor in connection.execute("""
        SELECT sensors.name, sensors.sensor_type, rooms.name AS room
        FROM sensors
        JOIN rooms ON sensors.room_id = rooms.id
        WHERE sensors.device_id = ?
    """, (device_id,)):
        print(dict(sensor))

    print("\n--- ACTUATOR DISTRIBUTION ---")

    for actuator in connection.execute("""
        SELECT actuators.name, actuators.actuator_type,
               rooms.name AS room
        FROM actuators
        JOIN rooms ON actuators.room_id = rooms.id
        WHERE actuators.room_id IN (?, ?, ?, ?, ?)
    """, (
        BEDROOM_1_ID,
        BEDROOM_2_ID,
        KITCHEN_ID,
        LIVING_ROOM_ID,
        BATHROOM_ID
    )):
        print(dict(actuator))

except Exception as error:
    connection.rollback()
    print("Error:", error)

finally:
    connection.close()
