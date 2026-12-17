from database.db import get_connection

connection = get_connection()

print("\n===== HOUSES =====")
for row in connection.execute("SELECT * FROM houses"):
    print(dict(row))

print("\n===== ROOMS =====")
for row in connection.execute("SELECT * FROM rooms"):
    print(dict(row))

print("\n===== SENSORS =====")
for row in connection.execute("""
    SELECT
        s.id,
        s.name,
        s.sensor_type,
        s.room_id,
        s.device_id,
        r.house_id
    FROM sensors s
    LEFT JOIN rooms r ON r.id = s.room_id
"""):
    print(dict(row))

print("\n===== LATEST MEASUREMENTS =====")
for row in connection.execute("""
    SELECT
        s.name,
        s.sensor_type,
        m.value,
        m.recorded_at
    FROM measurements m
    JOIN sensors s ON m.sensor_id = s.id
    ORDER BY m.id DESC
    LIMIT 20
"""):
    print(dict(row))

connection.close()