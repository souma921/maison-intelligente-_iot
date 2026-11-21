
from database.db import get_connection

connection = get_connection()

try:
    # Find the house
    house = connection.execute(
        "SELECT id FROM houses WHERE name = ?",
        ("my sweet home",)
    ).fetchone()

    if house is None:
        print("House not found!")
        raise SystemExit

    # Find the living room
    room = connection.execute(
        """
        SELECT id FROM rooms
        WHERE house_id = ? AND room_type = ?
        LIMIT 1
        """,
        (house["id"], "Living Room")
    ).fetchone()

    if room is None:
        print("Living room not found!")
        raise SystemExit

    # Add the air conditioner
    connection.execute(
        """
        INSERT INTO actuators
        (room_id, name, actuator_type, status,
         target_temperature, mode)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            room["id"],
            "Living Room AC",
            "air_conditioner",
            "off",
            24,
            "cooling"
        )
    )

    connection.commit()

    print("Air conditioner registered successfully!")

except Exception as e:
    connection.rollback()
    print("Error:", e)

finally:
    connection.close()
