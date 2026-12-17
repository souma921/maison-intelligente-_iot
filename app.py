import os
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)

from database.db import init_db, get_connection

from werkzeug.security import (
    generate_password_hash, check_password_hash
)

import paho.mqtt.publish as publish


app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY")


# ==========================================
# MQTT CONFIGURATION
# ==========================================

MQTT_BROKER = "broker.hivemq.com"
MQTT_PORT = 1883
DEVICE_ID = "ESP32_HOME_001"
BASE_TOPIC = f"smarthome/{DEVICE_ID}/"


def send_mqtt_command(topic, message):
    """Envoie une commande MQTT à l'ESP32."""
    try:
        publish.single(
            topic=BASE_TOPIC + topic,
            payload=str(message),
            hostname=MQTT_BROKER,
            port=MQTT_PORT
        )

        print(f"MQTT envoyé : {topic} -> {message}")
        return True

    except Exception as e:
        print("Erreur MQTT :", e)
        return False


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

init_db()


# ==========================================
# HOME / DASHBOARD
# ==========================================

@app.route("/")
def home():

    if "user_id" not in session:
        return render_template(
            "index.html",
            logged_in=False,
            house=None,
            rooms=[],
            sensor_count=0,
            online_devices=0,
            devices=[],
            actuators=[],
            session_user_name=None
        )

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # USER
        cursor.execute(
            "SELECT * FROM users WHERE id = ?",
            (session["user_id"],)
        )

        user = cursor.fetchone()

        if not user:
            session.clear()
            return redirect(url_for("login"))

        # HOUSE
        cursor.execute(
            "SELECT * FROM houses WHERE user_id = ?",
            (session["user_id"],)
        )

        house = cursor.fetchone()

        rooms = []
        devices = []
        actuators = []
        sensor_count = 0
        online_devices = 0

        if house:

            house_id = house["id"]

            # ROOMS
            cursor.execute("""
                SELECT *
                FROM rooms
                WHERE house_id = ?
            """, (house_id,))

            rooms = []

            for room in cursor.fetchall():
                room = dict(room)
                room["sensors"] = []
                rooms.append(room)

            # SENSORS COUNT
            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM sensors s
                JOIN rooms r ON s.room_id = r.id
                WHERE r.house_id = ?
            """, (house_id,))

            sensor_count = cursor.fetchone()["total"]

            # DEVICES
            cursor.execute("""
                SELECT *
                FROM devices
                WHERE house_id = ?
            """, (house_id,))

            devices = [
                dict(device)
                for device in cursor.fetchall()
            ]

            online_devices = sum(
                1 for device in devices
                if device["status"] == "online"
            )

            # SENSORS AND THEIR LATEST MEASUREMENTS
            for room in rooms:

                cursor.execute("""
                    SELECT
                        s.id AS sensor_id,
                        s.name,
                        s.sensor_type,
                        s.status,
                        m.value,
                        m.recorded_at

                    FROM sensors s

                    LEFT JOIN measurements m
                        ON m.id = (
                            SELECT m2.id
                            FROM measurements m2
                            WHERE m2.sensor_id = s.id
                            ORDER BY m2.recorded_at DESC, m2.id DESC
                            LIMIT 1
                        )

                    WHERE s.room_id = ?
                    ORDER BY s.id
                """, (room["id"],))

                room_sensors = []

                for sensor in cursor.fetchall():

                    sensor = dict(sensor)

                    # Compatibility with index.html
                    sensor["type"] = sensor["sensor_type"]

                    # Get the latest measurement
                    if sensor["value"] is not None:

                        sensor["latest_measurement"] = {
                            "value": sensor["value"],
                            "recorded_at": sensor["recorded_at"]
                        }

                    else:
                        sensor["latest_measurement"] = None

                    room_sensors.append(sensor)

                room["sensors"] = room_sensors

            # ACTUATORS
            cursor.execute("""
                SELECT
                    a.*,
                    r.name AS room_name
                FROM actuators a
                JOIN rooms r ON a.room_id = r.id
                WHERE r.house_id = ?
                ORDER BY a.id
            """, (house_id,))

            actuators = [
                dict(actuator)
                for actuator in cursor.fetchall()
            ]

        return render_template(
            "index.html",
            logged_in=True,
            house=house,
            rooms=rooms,
            sensor_count=sensor_count,
            online_devices=online_devices,
            devices=devices,
            actuators=actuators,
            session_user_name=user["name"]
        )

    finally:
        conn.close()


# ==========================================
# REGISTER
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Veuillez remplir tous les champs.")
            return redirect(url_for("register"))

        conn = get_connection()

        try:

            cursor = conn.cursor()

            cursor.execute(
                "SELECT id FROM users WHERE email = ?",
                (email,)
            )

            if cursor.fetchone():
                flash("Cet email existe déjà.")
                return redirect(url_for("register"))

            password_hash = generate_password_hash(password)

            cursor.execute("""
                INSERT INTO users (name, email, password_hash)
                VALUES (?, ?, ?)
            """, (name, email, password_hash))

            conn.commit()

            flash("Compte créé avec succès. Connectez-vous.")
            return redirect(url_for("login"))

        finally:
            conn.close()

    return render_template("register.html")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_connection()

        try:

            cursor = conn.cursor()

            cursor.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(
                user["password_hash"], password
            ):

                session.clear()
                session["user_id"] = user["id"]
                session["user_name"] = user["name"]

                return redirect(url_for("home"))

            flash("Email ou mot de passe incorrect.")

        finally:
            conn.close()

    return render_template("login.html")


# ==========================================
# CONFIGURE HOUSE
# ==========================================

@app.route("/configure-house", methods=["GET", "POST"])
def configure_house():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        house_name = request.form.get(
            "house_name", ""
        ).strip()

        home_type = request.form.get(
            "home_type", "house"
        ).strip()

        if not house_name:
            flash("Veuillez saisir le nom de la maison.")
            return redirect(url_for("configure_house"))

        conn = get_connection()

        try:

            cursor = conn.cursor()

            cursor.execute("""
                SELECT id
                FROM houses
                WHERE user_id = ?
            """, (session["user_id"],))

            existing_house = cursor.fetchone()

            if existing_house:

                cursor.execute("""
                    UPDATE houses
                    SET name = ?, home_type = ?
                    WHERE user_id = ?
                """, (
                    house_name,
                    home_type,
                    session["user_id"]
                ))

            else:

                cursor.execute("""
                    INSERT INTO houses (
                        user_id, name, home_type
                    )
                    VALUES (?, ?, ?)
                """, (
                    session["user_id"],
                    house_name,
                    home_type
                ))

            conn.commit()

            flash("Maison configurée avec succès.")
            return redirect(url_for("home"))

        finally:
            conn.close()

    return render_template("house.html")


# ==========================================
# CONTROL ACTUATORS
# ==========================================


@app.route(
    "/control-actuator/<int:actuator_id>",
    methods=["POST"]
)
def control_actuator(actuator_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    action = request.form.get("action")
    mode = request.form.get("mode", "auto")

    if action not in ["on", "off"]:
        flash("Commande invalide.")
        return redirect(url_for("home"))

    if mode not in ["cooling", "heating", "auto"]:
        flash("Mode de fonctionnement invalide.")
        return redirect(url_for("home"))

    conn = get_connection()

    try:
        cursor = conn.cursor()

        # Verify actuator ownership
        cursor.execute("""
            SELECT a.*, r.house_id
            FROM actuators a
            JOIN rooms r ON a.room_id = r.id
            JOIN houses h ON r.house_id = h.id
            WHERE a.id = ?
              AND h.user_id = ?
        """, (actuator_id, session["user_id"]))

        actuator = cursor.fetchone()

        if not actuator:
            flash("Actionneur introuvable.")
            return redirect(url_for("home"))

        actuator_type = actuator["actuator_type"].lower()
        actuator_name = actuator["name"]
        status = action

        # ==================================
        # LIGHT
        # ==================================

        if "light" in actuator_type:

            # Only the physical living-room light
            # is connected to the ESP32.
            if actuator_name != "Main Light":
                flash(
                    "Cette lumière n'est pas encore "
                    "connectée à un contrôleur physique."
                )
                return redirect(url_for("home"))

            mqtt_ok = send_mqtt_command(
                "light",
                "ON" if status == "on" else "OFF"
            )

            if not mqtt_ok:
                flash("Erreur de communication MQTT.")
                return redirect(url_for("home"))

            cursor.execute("""
                UPDATE actuators
                SET status = ?
                WHERE id = ?
            """, (status, actuator_id))

        # ==================================
        # DOOR
        # ==================================

        elif "door" in actuator_type:

            if actuator_name != "Smart Door":
                flash("Porte non connectée.")
                return redirect(url_for("home"))

            mqtt_ok = send_mqtt_command(
                "door",
                "OPEN" if status == "on" else "CLOSED"
            )

            if not mqtt_ok:
                flash("Erreur de communication MQTT.")
                return redirect(url_for("home"))

            cursor.execute("""
                UPDATE actuators
                SET status = ?
                WHERE id = ?
            """, (
                "open" if status == "on" else "closed",
                actuator_id
            ))

        # ==================================
        # AIR CONDITIONER
        # ==================================

        elif (
            "air" in actuator_type
            or "condition" in actuator_type
            or "clim" in actuator_type
        ):

            try:
                target_temperature = float(
                    request.form.get("target_temperature", 24)
                )

                if not 16 <= target_temperature <= 30:
                    raise ValueError

            except (ValueError, TypeError):
                flash("Température invalide (16-30 °C).")
                return redirect(url_for("home"))

            # Send target temperature first
            if status == "on":

                mqtt_ok = send_mqtt_command(
                    "temperature",
                    target_temperature
                )

                if not mqtt_ok:
                    flash("Erreur MQTT : température non envoyée.")
                    return redirect(url_for("home"))

            mqtt_ok = send_mqtt_command(
                "ac",
                "ON" if status == "on" else "OFF"
            )

            if not mqtt_ok:
                flash("Erreur MQTT : commande AC non envoyée.")
                return redirect(url_for("home"))

            cursor.execute("""
                UPDATE actuators
                SET status = ?,
                    target_temperature = ?,
                    mode = ?
                WHERE id = ?
            """, (
                status,
                target_temperature,
                mode,
                actuator_id
            ))

        else:
            flash("Type d'actionneur non reconnu.")
            return redirect(url_for("home"))

        conn.commit()

        flash("Commande MQTT envoyée avec succès.")

        return redirect(url_for("home"))

    except Exception as error:
        conn.rollback()
        print("Actuator control error:", error)
        flash("Une erreur est survenue.")

        return redirect(url_for("home"))

    finally:
        conn.close()


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()
    return redirect(url_for("home"))


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True,
        host="0.0.0.0",
        port=5000
    )
