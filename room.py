
from database.db import get_connection

connection = get_connection()

print("=== HOUSES ===")

houses = connection.execute(
    "SELECT * FROM houses"
).fetchall()

for house in houses:
    print(dict(house))

print("\n=== ROOMS ===")

rooms = connection.execute(
    "SELECT * FROM rooms"
).fetchall()

for room in rooms:
    print(dict(room))




print("\n=== DEVICES ===")

devices = connection.execute(
    "SELECT * FROM devices"
).fetchall()

for device in devices:
    print(dict(device))


print("\n=== SENSORS ===")

sensors = connection.execute(
    "SELECT * FROM sensors"
).fetchall()

for sensor in sensors:
    print(dict(sensor))

connection.close()