
from flask import (
    Flask, render_template, request,
    redirect, url_for, session
)

from database.db import init_db, get_connection

from werkzeug.security import (
    generate_password_hash, check_password_hash
)


app = Flask(__name__)
app.secret_key = "maison-intelligente-secret-key"

init_db()


# ==========================================
# HOME / DASHBOARD
# ==========================================

@app.route('/')
def home():

    if 'user_id' not in session:
        return render_template(
            'index.html',
            logged_in=False,
            actuators=[],
            rooms=[],
            devices=[],
            sensor_count=0,
            online_devices=0
        )

    connection = get_connection()

    try:
        # 1. Get connected user
        user = connection.execute(
            "SELECT * FROM users WHERE id = ?",
            (session['user_id'],)
        ).fetchone()

        if user is None:
            session.clear()
            return redirect(url_for('login'))

        # 2. Get user's house
        house = connection.execute(
            "SELECT * FROM houses WHERE user_id = ?",
            (session['user_id'],)
        ).fetchone()

        if house is None:
            return redirect(url_for('configure_house'))

        # 3. Get rooms
        rooms_rows = connection.execute(
            """
            SELECT *
            FROM rooms
            WHERE house_id = ?
            ORDER BY id
            """,
            (house['id'],)
        ).fetchall()

        rooms = {
            room['id']: {
                **dict(room),
                'sensors': []
            }
            for room in rooms_rows
        }

        # 4. Get sensors and latest measurements
        sensors_rows = connection.execute(
            """
            SELECT
                s.id AS sensor_id,
                s.room_id,
                s.name AS sensor_name,
                s.sensor_type,
                s.status AS sensor_status,
                m.value,
                m.recorded_at

            FROM sensors s

            JOIN rooms r
                ON r.id = s.room_id

            LEFT JOIN measurements m
                ON m.id = (
                    SELECT id
                    FROM measurements
                    WHERE sensor_id = s.id
                    ORDER BY recorded_at DESC, id DESC
                    LIMIT 1
                )

            WHERE r.house_id = ?

            ORDER BY s.id
            """,
            (house['id'],)
        ).fetchall()

        # Associate sensors with their rooms
        for sensor in sensors_rows:

            room_id = sensor['room_id']

            if room_id in rooms:
                rooms[room_id]['sensors'].append({
                    'id': sensor['sensor_id'],
                    'name': sensor['sensor_name'],
                    'type': sensor['sensor_type'],
                    'status': sensor['sensor_status'],
                    'value': sensor['value'],
                    'recorded_at': sensor['recorded_at']
                })

        rooms = list(rooms.values())

        # 5. Get ESP32 devices
        devices = connection.execute(
            """
            SELECT *
            FROM devices
            WHERE house_id = ?
            """,
            (house['id'],)
        ).fetchall()

        # 6. Get actuators (Air conditioner, lights...)
        actuators = connection.execute(
            """
            SELECT
                a.*,
                r.name AS room_name,
                r.room_type

            FROM actuators a

            JOIN rooms r
                ON r.id = a.room_id

            WHERE r.house_id = ?

            ORDER BY a.id
            """,
            (house['id'],)
        ).fetchall()

        # 7. Calculate statistics
        sensor_count = sum(
            len(room['sensors'])
            for room in rooms
        )

        online_devices = sum(
            1 for device in devices
            if device['status'] == 'online'
        )

        # 8. Display Dashboard
        return render_template(
            'index.html',
            logged_in=True,
            house=house,
            rooms=rooms,
            devices=devices,
            actuators=actuators,
            sensor_count=sensor_count,
            online_devices=online_devices,
            session_user_name=user['name']
        )

    finally:
        connection.close()


# ==========================================
# REGISTER
# ==========================================

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']

        if not name or not email or len(password) < 8:
            return render_template(
                'register.html',
                error="Complete all fields. Password must have at least 8 characters."
            )

        password_hash = generate_password_hash(password)
        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                INSERT INTO users (name, email, password_hash)
                VALUES (?, ?, ?)
                """,
                (name, email, password_hash)
            )

            connection.commit()

            session['user_id'] = cursor.lastrowid

            return redirect(url_for('configure_house'))

        except Exception:
            return render_template(
                'register.html',
                error="This email is already registered."
            )

        finally:
            connection.close()

    return render_template('register.html')


# ==========================================
# LOGIN
# ==========================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email'].strip().lower()
        password = request.form['password']

        connection = get_connection()

        try:
            user = connection.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            ).fetchone()

        finally:
            connection.close()

        if user and check_password_hash(
            user['password_hash'], password
        ):
            session['user_id'] = user['id']
            return redirect(url_for('home'))

        return render_template(
            'login.html',
            error="Incorrect email or password."
        )

    return render_template('login.html')


# ==========================================
# HOUSE CONFIGURATION
# ==========================================

@app.route('/configure-house', methods=['GET', 'POST'])
def configure_house():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    connection = get_connection()

    existing_house = connection.execute(
        "SELECT id FROM houses WHERE user_id = ?",
        (session['user_id'],)
    ).fetchone()

    if existing_house:
        connection.close()
        return redirect(url_for('home'))

    if request.method == 'POST':

        house_name = request.form['house_name'].strip()
        home_type = request.form['home_type']

        room_types = {
            'Bedroom': 'bedrooms',
            'Kitchen': 'kitchens',
            'Living Room': 'living_rooms',
            'Bathroom': 'bathrooms',
            'Office': 'offices'
        }

        try:
            counts = {
                room: int(request.form.get(field, 0))
                for room, field in room_types.items()
            }

            if not house_name or any(
                count < 0 or count > 20
                for count in counts.values()
            ):
                raise ValueError

        except ValueError:
            connection.close()

            return render_template(
                'house.html',
                error="Please enter valid room numbers (0 to 20)."
            )

        try:
            cursor = connection.execute(
                """
                INSERT INTO houses (user_id, name, home_type)
                VALUES (?, ?, ?)
                """,
                (session['user_id'], house_name, home_type)
            )

            house_id = cursor.lastrowid

            for room_type, count in counts.items():

                for number in range(1, count + 1):

                    room_name = f"{room_type} {number}"

                    connection.execute(
                        """
                        INSERT INTO rooms
                        (house_id, name, room_type)
                        VALUES (?, ?, ?)
                        """,
                        (house_id, room_name, room_type)
                    )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

        return redirect(url_for('home'))

    connection.close()

    return render_template('house.html')


# ==========================================
# LOGOUT
# ==========================================

@app.route('/logout')
def logout():

    session.clear()

    return redirect(url_for('home'))


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == '__main__':
    app.run(debug=True)
