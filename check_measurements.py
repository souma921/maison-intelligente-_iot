from database.db import get_connection

connection = get_connection()

results = connection.execute("""
    SELECT
        sensors.name,
        sensors.sensor_type,
        measurements.value,
        measurements.recorded_at
    FROM measurements
    JOIN sensors
    ON measurements.sensor_id = sensors.id
    ORDER BY measurements.id DESC
    LIMIT 20
""").fetchall()

for row in results:
    print(dict(row))

connection.close()