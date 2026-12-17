from database.db import get_connection

connection = get_connection()

rooms = connection.execute("""
    SELECT id, name, room_type
    FROM rooms
    WHERE house_id = 3
    ORDER BY id
""").fetchall()

for room in rooms:
    print(dict(room))

connection.close()