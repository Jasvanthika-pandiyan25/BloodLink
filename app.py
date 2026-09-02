# ==========================================================
# BLOODLINK - COMPLETE CORRECTED APP.PY
# PART 1/5
# ==========================================================

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    jsonify
)

import sqlite3
import math
from datetime import datetime, date, timedelta
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# ==========================================================
# FLASK APPLICATION
# ==========================================================

app = Flask(__name__)

app.secret_key = "bloodlink_secret_key_change_this"


# ==========================================================
# DATABASE
# ==========================================================

DATABASE = "bloodlink.db"


def get_db_connection():

    connection = sqlite3.connect(
        DATABASE
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    return connection


# ==========================================================
# DATABASE CREATION
# ==========================================================

def create_database():

    connection = get_db_connection()

    cursor = connection.cursor()

    # ------------------------------------------------------
    # DONORS
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS donors (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            email TEXT UNIQUE NOT NULL,

            phone TEXT NOT NULL,

            blood_group TEXT NOT NULL,

            password TEXT NOT NULL,

            location TEXT,

            latitude REAL,

            longitude REAL,

            last_donation TEXT,

            verified INTEGER DEFAULT 0,

            available INTEGER DEFAULT 1,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)


    # ------------------------------------------------------
    # HOSPITALS
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS hospitals (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            hospital_name TEXT NOT NULL,

            email TEXT UNIQUE NOT NULL,

            phone TEXT NOT NULL,

            location TEXT,

            latitude REAL,

            longitude REAL,

            password TEXT NOT NULL,

            verified INTEGER DEFAULT 0,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)


    # ------------------------------------------------------
    # BLOOD BANKS
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS blood_banks (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            blood_bank_name TEXT NOT NULL,

            email TEXT UNIQUE NOT NULL,

            phone TEXT NOT NULL,

            location TEXT,

            password TEXT NOT NULL,

            verified INTEGER DEFAULT 0,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)


    # ------------------------------------------------------
    # BLOOD REQUESTS
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS blood_requests (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            hospital_id INTEGER NOT NULL,

            patient_name TEXT NOT NULL,

            blood_group TEXT NOT NULL,

            units_required INTEGER NOT NULL,

            urgency TEXT NOT NULL,

            location TEXT,

            latitude REAL,

            longitude REAL,

            reason TEXT,

            status TEXT DEFAULT 'Pending',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (
                hospital_id
            )
            REFERENCES hospitals(id)
        )
    """)


    # ------------------------------------------------------
    # DONOR RESPONSES
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS donor_responses (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            request_id INTEGER NOT NULL,

            donor_id INTEGER NOT NULL,

            response TEXT NOT NULL,

            response_time TEXT DEFAULT CURRENT_TIMESTAMP,

            UNIQUE (
                request_id,
                donor_id
            ),

            FOREIGN KEY (
                request_id
            )
            REFERENCES blood_requests(id),

            FOREIGN KEY (
                donor_id
            )
            REFERENCES donors(id)
        )
    """)


    # ------------------------------------------------------
    # NOTIFICATIONS
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            donor_id INTEGER NOT NULL,

            request_id INTEGER NOT NULL,

            message TEXT NOT NULL,

            is_read INTEGER DEFAULT 0,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (
                donor_id
            )
            REFERENCES donors(id),

            FOREIGN KEY (
                request_id
            )
            REFERENCES blood_requests(id)
        )
    """)


    # ------------------------------------------------------
    # ACTIVE DONATIONS
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS active_donations (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            request_id INTEGER NOT NULL,

            donor_id INTEGER NOT NULL,

            hospital_id INTEGER NOT NULL,

            status TEXT DEFAULT 'Waiting Admin',

            admin_approved INTEGER DEFAULT 0,

            tracking INTEGER DEFAULT 0,

            completed INTEGER DEFAULT 0,

            current_latitude REAL,

            current_longitude REAL,

            last_updated TEXT,

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (
                request_id
            )
            REFERENCES blood_requests(id),

            FOREIGN KEY (
                donor_id
            )
            REFERENCES donors(id),

            FOREIGN KEY (
                hospital_id
            )
            REFERENCES hospitals(id),

            UNIQUE (
                request_id,
                donor_id
            )
        )
    """)


    # ------------------------------------------------------
    # BLOOD INVENTORY
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS blood_inventory (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            blood_bank_id INTEGER NOT NULL,

            blood_group TEXT NOT NULL,

            units INTEGER DEFAULT 0,

            last_updated TEXT DEFAULT CURRENT_TIMESTAMP,

            UNIQUE (
                blood_bank_id,
                blood_group
            ),

            FOREIGN KEY (
                blood_bank_id
            )
            REFERENCES blood_banks(id)
        )
    """)


    # ------------------------------------------------------
    # BLOOD BANK SUPPORT
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS blood_bank_supports (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            blood_bank_id INTEGER NOT NULL,

            request_id INTEGER NOT NULL,

            support_status TEXT DEFAULT 'Supported',

            delivery_status TEXT
                DEFAULT 'Waiting for Hospital Confirmation',

            created_at TEXT DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (
                blood_bank_id
            )
            REFERENCES blood_banks(id),

            FOREIGN KEY (
                request_id
            )
            REFERENCES blood_requests(id),

            UNIQUE (
                blood_bank_id,
                request_id
            )
        )
    """)


    # ------------------------------------------------------
    # ADMIN
    # ------------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            username TEXT UNIQUE NOT NULL,

            password TEXT NOT NULL
        )
    """)


    # ------------------------------------------------------
    # CREATE DEFAULT ADMIN
    # ------------------------------------------------------

    admin = cursor.execute("""
        SELECT id
        FROM admins
        WHERE username = ?
    """, (
        "admin",
    )).fetchone()


    if admin is None:

        cursor.execute("""
            INSERT INTO admins (
                username,
                password
            )
            VALUES (?, ?)
        """, (
            "admin",
            generate_password_hash("admin123"),
        ))


    connection.commit()

    connection.close()


# ==========================================================
# DISTANCE CALCULATION
# ==========================================================

def calculate_distance(
    latitude1,
    longitude1,
    latitude2,
    longitude2
):

    try:

        latitude1 = float(latitude1)
        longitude1 = float(longitude1)

        latitude2 = float(latitude2)
        longitude2 = float(longitude2)

    except (
        TypeError,
        ValueError
    ):

        return None


    earth_radius = 6371.0

    lat1 = math.radians(
        latitude1
    )

    lat2 = math.radians(
        latitude2
    )

    delta_lat = math.radians(
        latitude2 - latitude1
    )

    delta_lon = math.radians(
        longitude2 - longitude1
    )


    a = (
        math.sin(delta_lat / 2) ** 2
        +
        math.cos(lat1)
        *
        math.cos(lat2)
        *
        math.sin(delta_lon / 2) ** 2
    )


    c = (
        2
        *
        math.atan2(
            math.sqrt(a),
            math.sqrt(1 - a)
        )
    )


    return round(
        earth_radius * c,
        2
    )


# ==========================================================
# DONOR ELIGIBILITY
# ==========================================================

def check_donor_eligibility(
    last_donation
):

    if not last_donation:

        return "Eligible"


    try:

        if isinstance(
            last_donation,
            datetime
        ):

            donation_date = (
                last_donation.date()
            )

        elif isinstance(
            last_donation,
            date
        ):

            donation_date = (
                last_donation
            )

        else:

            donation_text = str(
                last_donation
            ).strip()

            donation_date = (
                datetime
                .strptime(
                    donation_text[:10],
                    "%Y-%m-%d"
                )
                .date()
            )


        next_eligible_date = (
            donation_date
            +
            timedelta(days=56)
        )


        if date.today() >= next_eligible_date:

            return "Eligible"


        days_remaining = (
            next_eligible_date
            -
            date.today()
        ).days


        return (
            f"Not Eligible - "
            f"{days_remaining} day(s) remaining"
        )


    except Exception:

        return "Eligible"


# ==========================================================
# ADMIN LOGIN CHECK
# ==========================================================

def require_admin():

    return (
        session.get(
            "admin_logged_in"
        )
        is True
    )


# ==========================================================
# DONOR LOGIN CHECK
# ==========================================================

def require_donor(
    donor_id
):

    return (
        session.get(
            "donor_id"
        )
        == donor_id
    )


# ==========================================================
# HOSPITAL LOGIN CHECK
# ==========================================================

def require_hospital(
    hospital_id
):

    return (
        session.get(
            "hospital_id"
        )
        == hospital_id
    )


# ==========================================================
# BLOOD BANK LOGIN CHECK
# ==========================================================

def require_blood_bank(
    blood_bank_id
):

    return (
        session.get(
            "blood_bank_id"
        )
        == blood_bank_id
    )


# ==========================================================
# HOME
# ==========================================================

@app.route("/")
def home():

    return render_template(
        "home.html"
    )


# ==========================================================
# ADMIN LOGIN
# ==========================================================

@app.route(
    "/admin-login",
    methods=[
        "GET",
        "POST"
    ]
)
def admin_login():

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )


        connection = (
            get_db_connection()
        )


        admin = connection.execute(
            """
            SELECT *
            FROM admins
            WHERE username = ?
            """,
            (
                username,
            )
        ).fetchone()


        connection.close()


        if (
            admin is None
            or
            not check_password_hash(
                admin["password"],
                password
            )
        ):

            return render_template(
                "admin_login.html",
                error=(
                    "Invalid username "
                    "or password."
                )
            )


        session.clear()

        session[
            "admin_logged_in"
        ] = True

        session[
            "admin_id"
        ] = admin["id"]


        return redirect(
            url_for(
                "admin_dashboard"
            )
        )


    return render_template(
        "admin_login.html"
    )


# ==========================================================
# ADMIN LOGOUT
# ==========================================================

@app.route(
    "/admin-logout"
)
def admin_logout():

    session.clear()

    return redirect(
        url_for(
            "admin_login"
        )
    )
# ==========================================================
# BLOOD REQUEST ROUTES
# ==========================================================

@app.route("/hospital/<int:hospital_id>/create-request", methods=["GET", "POST"])
def create_blood_request(hospital_id):

    if not require_hospital(hospital_id):
        return redirect(url_for("hospital_login"))

    connection = get_db_connection()

    try:

        hospital = connection.execute(
            """
            SELECT *
            FROM hospitals
            WHERE id = ?
            """,
            (hospital_id,)
        ).fetchone()

        if hospital is None:
            return "Hospital not found", 404

        if request.method == "POST":

            print("========== CREATE REQUEST POST RECEIVED ==========")
            print("HOSPITAL ID:", hospital_id)
            print("FORM DATA:", dict(request.form))
            print("===================================================")

            patient_name = request.form.get(
                "patient_name", ""
            ).strip()

            blood_group = request.form.get(
                "blood_group", ""
            ).strip().upper()

            units_required_raw = request.form.get(
                "units_required", ""
            ).strip()

            urgency = request.form.get(
                "urgency", ""
            ).strip()

            reason = request.form.get(
                "reason", ""
            ).strip()

            location = request.form.get(
                "location", ""
            ).strip()

            # --------------------------------------------------
            # VALIDATE REQUIRED FIELDS
            # --------------------------------------------------

            if not patient_name or \
               not blood_group or \
               not units_required_raw or \
               not urgency or \
               not location:

                flash(
                    "Please fill all required fields.",
                    "danger"
                )

                return render_template(
                    "create_request.html",
                    hospital=hospital,
                    hospital_id=hospital_id
                )

            # --------------------------------------------------
            # VALIDATE UNITS
            # --------------------------------------------------

            try:

                units_required = int(
                    units_required_raw
                )

                if units_required <= 0:
                    raise ValueError

            except (ValueError, TypeError):

                flash(
                    "Units required must be a positive number.",
                    "danger"
                )

                return render_template(
                    "create_request.html",
                    hospital=hospital,
                    hospital_id=hospital_id
                )

            # --------------------------------------------------
            # VALIDATE BLOOD GROUP
            # --------------------------------------------------

            valid_groups = [
                "A+", "A-",
                "B+", "B-",
                "AB+", "AB-",
                "O+", "O-"
            ]

            if blood_group not in valid_groups:

                flash(
                    "Invalid blood group.",
                    "danger"
                )

                return render_template(
                    "create_request.html",
                    hospital=hospital,
                    hospital_id=hospital_id
                )

            # --------------------------------------------------
            # SAVE BLOOD REQUEST
            # --------------------------------------------------

            cursor = connection.execute(
                """
                INSERT INTO blood_requests
                (
                    hospital_id,
                    patient_name,
                    blood_group,
                    units_required,
                    urgency,
                    reason,
                    location,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hospital_id,
                    patient_name,
                    blood_group,
                    units_required,
                    urgency,
                    reason,
                    location,
                    "Pending"
                )
            )

            request_id = cursor.lastrowid

            print(
                "NEW BLOOD REQUEST ID:",
                request_id
            )

            # --------------------------------------------------
            # FIND MATCHING ELIGIBLE DONORS
            #
            # Rules:
            # 1. Same blood group
            # 2. Available = 1
            # 3. Eligible according to 56-day rule
            #
            # verified is NOT required here because donor
            # registration already sets verified = 1.
            # --------------------------------------------------

            donors = connection.execute(
                """
                SELECT *
                FROM donors
                WHERE blood_group = ?
                  AND available = 1
                ORDER BY id ASC
                """,
                (blood_group,)
            ).fetchall()

            matched_donors = []

            for donor in donors:

                eligibility = check_donor_eligibility(
                    donor["last_donation"]
                )

                print(
                    "DONOR CHECK:",
                    donor["id"],
                    donor["name"],
                    donor["blood_group"],
                    "available=",
                    donor["available"],
                    "eligibility=",
                    eligibility
                )

                if eligibility == "Eligible":

                    matched_donors.append(
                        donor
                    )

            # --------------------------------------------------
            # CREATE NOTIFICATIONS
            # --------------------------------------------------

            notification_message = (
                f"Emergency blood request: "
                f"{blood_group}, "
                f"{units_required} unit(s), "
                f"{urgency} urgency."
            )

            for donor in matched_donors:

                # Avoid duplicate notification for same
                # donor + request.

                existing_notification = connection.execute(
                    """
                    SELECT id
                    FROM notifications
                    WHERE donor_id = ?
                      AND request_id = ?
                    """,
                    (
                        donor["id"],
                        request_id
                    )
                ).fetchone()

                if existing_notification is None:

                    connection.execute(
                        """
                        INSERT INTO notifications
                        (
                            donor_id,
                            request_id,
                            message,
                            is_read,
                            created_at
                        )
                        VALUES
                        (
                            ?,
                            ?,
                            ?,
                            0,
                            CURRENT_TIMESTAMP
                        )
                        """,
                        (
                            donor["id"],
                            request_id,
                            notification_message
                        )
                    )

                    print(
                        "NOTIFICATION CREATED FOR DONOR:",
                        donor["id"],
                        donor["name"]
                    )

            # --------------------------------------------------
            # COMMIT EVERYTHING
            # --------------------------------------------------

            connection.commit()

            print(
                "========== REQUEST SAVED SUCCESSFULLY =========="
            )

            print(
                "REQUEST ID:",
                request_id
            )

            print(
                "MATCHING DONORS:",
                len(matched_donors)
            )

            print(
                "MATCHED DONOR IDS:",
                [d["id"] for d in matched_donors]
            )

            print(
                "================================================="
            )

            if matched_donors:

                flash(
                    f"Blood request created successfully. "
                    f"{len(matched_donors)} matching donor(s) notified.",
                    "success"
                )

            else:

                flash(
                    "Blood request created successfully, "
                    "but no eligible matching donors are currently available.",
                    "warning"
                )

            return redirect(
                url_for(
                    "my_requests",
                    hospital_id=hospital_id
                )
            )

        return render_template(
            "create_request.html",
            hospital=hospital,
            hospital_id=hospital_id
        )

    except Exception as error:

        connection.rollback()

        print(
            "========================================"
        )

        print(
            "CREATE BLOOD REQUEST ERROR:",
            repr(error)
        )

        print(
            "========================================"
        )

        flash(
            f"Unable to create blood request: {error}",
            "danger"
        )

        return render_template(
            "create_request.html",
            hospital=hospital,
            hospital_id=hospital_id
        )

    finally:

        connection.close()


# ==========================================================
# DONOR NOTIFICATIONS
# ==========================================================

@app.route(
    "/donor-notifications/<int:donor_id>"
)
def donor_notifications(donor_id):

    if not require_donor(donor_id):
        return redirect(
            url_for("donor_login")
        )

    connection = get_db_connection()

    try:

        notifications = connection.execute(
            """
            SELECT
                notifications.*,

                blood_requests.blood_group,

                blood_requests.units_required,

                blood_requests.urgency,

                blood_requests.location,

                blood_requests.latitude,

                blood_requests.longitude,

                blood_requests.patient_name,

                blood_requests.reason

            FROM notifications

            JOIN blood_requests
                ON notifications.request_id =
                   blood_requests.id

            WHERE notifications.donor_id = ?

            ORDER BY notifications.id DESC
            """,
            (donor_id,)
        ).fetchall()

        return render_template(
            "donor_notifications.html",
            notifications=notifications,
            donor_id=donor_id
        )

    finally:

        connection.close()


# ==========================================================
# VIEW NOTIFICATION
# ==========================================================

@app.route(
    "/notification/<int:notification_id>/<int:donor_id>"
)
def view_notification(
    notification_id,
    donor_id
):

    if not require_donor(donor_id):
        return redirect(
            url_for("donor_login")
        )

    connection = get_db_connection()

    try:

        notification = connection.execute(
            """
            SELECT *
            FROM notifications

            WHERE id = ?
              AND donor_id = ?
            """,
            (
                notification_id,
                donor_id
            )
        ).fetchone()

        if notification is None:

            return (
                "Notification not found",
                404
            )

        connection.execute(
            """
            UPDATE notifications

            SET is_read = 1

            WHERE id = ?
              AND donor_id = ?
            """,
            (
                notification_id,
                donor_id
            )
        )

        connection.commit()

        return redirect(
            url_for(
                "donor_requests",
                donor_id=donor_id
            )
        )

    finally:

        connection.close()


# ==========================================================
# MARK ALL NOTIFICATIONS READ
# ==========================================================

@app.route(
    "/mark-notifications-read/<int:donor_id>"
)
def mark_notifications_read(donor_id):

    if not require_donor(donor_id):
        return redirect(
            url_for("donor_login")
        )

    connection = get_db_connection()

    try:

        connection.execute(
            """
            UPDATE notifications

            SET is_read = 1

            WHERE donor_id = ?
            """,
            (donor_id,)
        )

        connection.commit()

        return redirect(
            url_for(
                "donor_dashboard",
                donor_id=donor_id
            )
        )

    finally:

        connection.close()


# ==========================================================
# DONOR REQUESTS
# ==========================================================

@app.route(
    "/donor-requests/<int:donor_id>"
)
def donor_requests(donor_id):

    if not require_donor(donor_id):

        return redirect(
            url_for("donor_login")
        )

    connection = get_db_connection()

    try:

        # --------------------------------------------------
        # GET DONOR
        # --------------------------------------------------

        donor = connection.execute(
            """
            SELECT *
            FROM donors
            WHERE id = ?
            """,
            (donor_id,)
        ).fetchone()

        if donor is None:

            return (
                "Donor not found",
                404
            )

        # --------------------------------------------------
        # GET MATCHING PENDING REQUESTS
        #
        # IMPORTANT:
        # Do NOT hide requests when donor is temporarily
        # ineligible. Matching requests should still appear.
        # The response page will prevent acceptance.
        # --------------------------------------------------

        requests_list = connection.execute(
            """
            SELECT *
            FROM blood_requests
            WHERE blood_group = ?
              AND status = 'Pending'
            ORDER BY id DESC
            """,
            (
                donor["blood_group"],
            )
        ).fetchall()

        # --------------------------------------------------
        # DONOR ELIGIBILITY
        # --------------------------------------------------

        eligibility = check_donor_eligibility(
            donor["last_donation"]
        )

        # --------------------------------------------------
        # SEND DATA TO TEMPLATE
        # --------------------------------------------------

        return render_template(
            "donor_requests.html",
            requests=requests_list,
            donor_id=donor_id,
            donor=donor,
            eligibility=eligibility
        )

    finally:

        connection.close()


# ==========================================================
# DONOR RESPONSE
# ==========================================================

@app.route(
    "/donor-request/<int:request_id>/<int:donor_id>",
    methods=["GET", "POST"]
)
def donor_request_response(
    request_id,
    donor_id
):

    if not require_donor(donor_id):

        return redirect(
            url_for("donor_login")
        )

    connection = get_db_connection()

    try:

        # --------------------------------------------------
        # GET REQUEST
        # --------------------------------------------------

        blood_request = connection.execute(
            """
            SELECT *
            FROM blood_requests
            WHERE id = ?
            """,
            (request_id,)
        ).fetchone()

        if blood_request is None:
            return (
                "Blood request not found.",
                404
            )

        # --------------------------------------------------
        # GET DONOR
        # --------------------------------------------------

        donor = connection.execute(
            """
            SELECT *
            FROM donors
            WHERE id = ?
            """,
            (donor_id,)
        ).fetchone()

        if donor is None:
            return (
                "Donor not found.",
                404
            )

        # --------------------------------------------------
        # GET HOSPITAL
        # --------------------------------------------------

        hospital = connection.execute(
            """
            SELECT *
            FROM hospitals
            WHERE id = ?
            """,
            (
                blood_request["hospital_id"],
            )
        ).fetchone()

        # --------------------------------------------------
        # POST RESPONSE
        # --------------------------------------------------

        if request.method == "POST":

            donor_response = (
                request.form.get(
                    "response",
                    ""
                )
                .strip()
                .lower()
            )

            if donor_response not in [
                "accepted",
                "declined"
            ]:

                return (
                    "Invalid donor response.",
                    400
                )

            # --------------------------------------------------
            # ACCEPT
            # --------------------------------------------------

            if donor_response == "accepted":

                if int(
                    donor["available"] or 0
                ) != 1:

                    return render_template(
                        "donor_response_success.html",
                        response="Unavailable",
                        donor=donor,
                        blood_request=blood_request,
                        hospital=hospital
                    )

                if (
                    check_donor_eligibility(
                        donor["last_donation"]
                    )
                    != "Eligible"
                ):

                    return render_template(
                        "donor_response_success.html",
                        response="Not Eligible",
                        donor=donor,
                        blood_request=blood_request,
                        hospital=hospital
                    )

                response_text = "Accepted"

            else:

                response_text = "Declined"

            # --------------------------------------------------
            # CHECK EXISTING RESPONSE
            # --------------------------------------------------

            existing_response = connection.execute(
                """
                SELECT id
                FROM donor_responses

                WHERE request_id = ?
                  AND donor_id = ?
                """,
                (
                    request_id,
                    donor_id
                )
            ).fetchone()

            # --------------------------------------------------
            # INSERT
            # --------------------------------------------------

            if existing_response is None:

                connection.execute(
                    """
                    INSERT INTO donor_responses
                    (
                        request_id,
                        donor_id,
                        response,
                        response_time
                    )

                    VALUES
                    (
                        ?,
                        ?,
                        ?,
                        CURRENT_TIMESTAMP
                    )
                    """,
                    (
                        request_id,
                        donor_id,
                        response_text
                    )
                )

            # --------------------------------------------------
            # UPDATE
            # --------------------------------------------------

            else:

                connection.execute(
                    """
                    UPDATE donor_responses

                    SET
                        response = ?,
                        response_time =
                            CURRENT_TIMESTAMP

                    WHERE request_id = ?
                      AND donor_id = ?
                    """,
                    (
                        response_text,
                        request_id,
                        donor_id
                    )
                )

            # --------------------------------------------------
            # MARK NOTIFICATION READ
            # --------------------------------------------------

            connection.execute(
                """
                UPDATE notifications

                SET is_read = 1

                WHERE donor_id = ?
                  AND request_id = ?
                """,
                (
                    donor_id,
                    request_id
                )
            )

            # --------------------------------------------------
            # ACCEPTED DONOR -> CREATE ACTIVE DONATION
            #
            # No admin/hospital approval is required.
            # Once donor accepts, the donation becomes active.
            # --------------------------------------------------

            if response_text == "Accepted":

                existing_active = connection.execute(
                    """
                    SELECT id
                    FROM active_donations
                    WHERE request_id = ?
                      AND donor_id = ?
                      AND completed = 0
                    """,
                    (
                        request_id,
                        donor_id
                    )
                ).fetchone()

                if existing_active is None:

                    connection.execute(
                        """
                        INSERT INTO active_donations
                        (
                            request_id,
                            donor_id,
                            hospital_id,
                            status,
                            admin_approved,
                            tracking,
                            completed,
                            current_latitude,
                            current_longitude,
                            last_updated
                        )
                        VALUES
                        (
                            ?,
                            ?,
                            ?,
                            'Donor Confirmed',
                            1,
                            0,
                            0,
                            NULL,
                            NULL,
                            NULL
                        )
                        """,
                        (
                            request_id,
                            donor_id,
                            blood_request["hospital_id"]
                        )
                    )

                # --------------------------------------------------
                # MARK REQUEST AS DONOR CONFIRMED
                # --------------------------------------------------

                connection.execute(
                    """
                    UPDATE blood_requests
                    SET status = 'Donor Confirmed'
                    WHERE id = ?
                    """,
                    (request_id,)
                )

                # --------------------------------------------------

            connection.commit()

            return render_template(
                "donor_response_success.html",

                response=response_text,

                donor=donor,

                blood_request=blood_request,

                hospital=hospital
            )

        # --------------------------------------------------
        # GET RESPONSE PAGE
        # --------------------------------------------------

        return render_template(
            "donor_request_response.html",

            blood_request=blood_request,

            donor=donor,

            hospital=hospital,

            eligibility=check_donor_eligibility(
                donor["last_donation"]
            )
        )

    except Exception as error:

        connection.rollback()

        print(
            "DONOR RESPONSE ERROR:",
            error
        )

        return (
            "Database error while saving donor response: "
            + str(error),
            500
        )

    finally:

        connection.close()


# ==========================================================
# DONOR RESPONSES
# ==========================================================

@app.route(
    "/donor-responses/<int:donor_id>"
)
def donor_responses(donor_id):

    if not require_donor(donor_id):
        return redirect(
            url_for("donor_login")
        )

    connection = get_db_connection()

    try:

        responses = connection.execute(
            """
            SELECT

                blood_requests.id
                    AS request_id,

                blood_requests.patient_name,

                blood_requests.blood_group,

                blood_requests.units_required,

                blood_requests.urgency,

                blood_requests.location,

                blood_requests.status
                    AS request_status,

                donor_responses.response,

                donor_responses.response_time,

                active_donations.id
                    AS donation_id,

                active_donations.status
                    AS donation_status,


                active_donations.tracking,

                active_donations.completed

            FROM donor_responses

            JOIN blood_requests
                ON donor_responses.request_id =
                   blood_requests.id

            LEFT JOIN active_donations
                ON active_donations.request_id =
                   donor_responses.request_id

               AND active_donations.donor_id =
                   donor_responses.donor_id

            WHERE donor_responses.donor_id = ?

            ORDER BY donor_responses.id DESC
            """,
            (donor_id,)
        ).fetchall()

        return render_template(
            "donor_responses.html",
            responses=responses,
            donor_id=donor_id
        )

    finally:

        connection.close()


# ==========================================================
# DONOR ACCEPT / REJECT REQUEST
#
# IMPORTANT:
# This route uses the SAME response system above.
# It does NOT create duplicate active donations.
# ==========================================================

@app.route(
    "/respond-request/"
    "<int:request_id>/"
    "<int:donor_id>/"
    "<response>"
)
def respond_request(
    request_id,
    donor_id,
    response
):

    if not require_donor(donor_id):

        return redirect(
            url_for("donor_login")
        )

    response = response.strip().capitalize()

    if response not in [
        "Accepted",
        "Rejected"
    ]:

        return (
            "Invalid response",
            400
        )

    connection = get_db_connection()

    try:

        donor = connection.execute(
            """
            SELECT *
            FROM donors
            WHERE id = ?
            """,
            (donor_id,)
        ).fetchone()

        blood_request = connection.execute(
            """
            SELECT *
            FROM blood_requests
            WHERE id = ?
            """,
            (request_id,)
        ).fetchone()

        if donor is None:

            return (
                "Donor not found",
                404
            )

        if blood_request is None:

            return (
                "Blood request not found",
                404
            )

        # --------------------------------------------------
        # BLOOD GROUP CHECK
        # --------------------------------------------------

        if (
            donor["blood_group"]
            !=
            blood_request["blood_group"]
        ):

            return (
                "This request does not match your blood group.",
                403
            )

        # --------------------------------------------------
        # ACCEPT VALIDATION
        # --------------------------------------------------

        if response == "Accepted":

            if int(
                donor["available"] or 0
            ) != 1:

                flash(
                    "Your availability is currently turned off.",
                    "warning"
                )

                return redirect(
                    url_for(
                        "donor_requests",
                        donor_id=donor_id
                    )
                )

            if (
                check_donor_eligibility(
                    donor["last_donation"]
                )
                != "Eligible"
            ):

                flash(
                    "You are not currently eligible to donate.",
                    "warning"
                )

                return redirect(
                    url_for(
                        "donor_requests",
                        donor_id=donor_id
                    )
                )

        # --------------------------------------------------
        # CHECK EXISTING RESPONSE
        # --------------------------------------------------

        existing_response = connection.execute(
            """
            SELECT id
            FROM donor_responses

            WHERE request_id = ?
              AND donor_id = ?
            """,
            (
                request_id,
                donor_id
            )
        ).fetchone()

        # --------------------------------------------------
        # SAVE RESPONSE
        # --------------------------------------------------

        if existing_response:

            connection.execute(
                """
                UPDATE donor_responses

                SET
                    response = ?,
                    response_time =
                        CURRENT_TIMESTAMP

                WHERE request_id = ?
                  AND donor_id = ?
                """,
                (
                    response,
                    request_id,
                    donor_id
                )
            )

        else:

            connection.execute(
                """
                INSERT INTO donor_responses
                (
                    request_id,
                    donor_id,
                    response,
                    response_time
                )

                VALUES
                (
                    ?,
                    ?,
                    ?,
                    CURRENT_TIMESTAMP
                )
                """,
                (
                    request_id,
                    donor_id,
                    response
                )
            )

        # --------------------------------------------------
        # MARK NOTIFICATION AS READ
        # --------------------------------------------------

        connection.execute(
            """
            UPDATE notifications
            SET is_read = 1
            WHERE donor_id = ?
              AND request_id = ?
            """,
            (
                donor_id,
                request_id
            )
        )

        # --------------------------------------------------
        # ACCEPTED DONOR -> CREATE ACTIVE DONATION
        #
        # No separate admin approval is required.
        # Once donor accepts, the donation becomes active.
        # --------------------------------------------------

        if response == "Accepted":

            existing_active = connection.execute(
                """
                SELECT id
                FROM active_donations
                WHERE request_id = ?
                  AND donor_id = ?
                  AND completed = 0
                """,
                (
                    request_id,
                    donor_id
                )
            ).fetchone()

            if existing_active is None:

                connection.execute(
                    """
                    INSERT INTO active_donations
                    (
                        request_id,
                        donor_id,
                        hospital_id,
                        status,
                        admin_approved,
                        tracking,
                        completed,
                        current_latitude,
                        current_longitude,
                        last_updated
                    )
                    VALUES
                    (
                        ?,
                        ?,
                        ?,
                        'Donor Confirmed',
                        1,
                        0,
                        0,
                        NULL,
                        NULL,
                        NULL
                    )
                    """,
                    (
                        request_id,
                        donor_id,
                        blood_request["hospital_id"]
                    )
                )

            # --------------------------------------------------
            # UPDATE BLOOD REQUEST
            # --------------------------------------------------

            connection.execute(
                """
                UPDATE blood_requests
                SET status = 'Donor Confirmed'
                WHERE id = ?
                """,
                (request_id,)
            )

            # --------------------------------------------------

        connection.commit()

        flash(
            f"Request {response.lower()} successfully.",
            "success"
        )

        return redirect(
            url_for(
                "donor_responses",
                donor_id=donor_id
            )
        )

    except Exception as error:

        connection.rollback()

        print(
            "DONOR RESPONSE ERROR:",
            error
        )

        flash(
            f"Unable to process response: {error}",
            "danger"
        )

        return redirect(
            url_for(
                "donor_requests",
                donor_id=donor_id
            )
        )

    finally:

        connection.close()



# ==========================================================
# HOSPITAL - VIEW MY BLOOD REQUESTS
# ==========================================================

@app.route(
    "/hospital/<int:hospital_id>/my-requests"
)
def my_requests(hospital_id):

    # ------------------------------------------------------
    # CHECK HOSPITAL LOGIN
    # ------------------------------------------------------

    if not require_hospital(hospital_id):
        return redirect(
            url_for("hospital_login")
        )

    connection = get_db_connection()

    try:

        # --------------------------------------------------
        # GET HOSPITAL
        # --------------------------------------------------

        hospital = connection.execute(
            """
            SELECT *
            FROM hospitals
            WHERE id = ?
            """,
            (hospital_id,)
        ).fetchone()

        if hospital is None:

            return (
                "Hospital not found",
                404
            )

        # --------------------------------------------------
        # GET REQUESTS
        # --------------------------------------------------

        requests = connection.execute(
            """
            SELECT *
            FROM blood_requests

            WHERE hospital_id = ?

            ORDER BY id DESC
            """,
            (hospital_id,)
        ).fetchall()

        return render_template(
            "my_requests.html",

            hospital=hospital,

            hospital_id=hospital_id,

            requests=requests
        )

    finally:

        connection.close()


# ==========================================================
# HOSPITAL - VIEW MATCHING DONORS
# ==========================================================

@app.route(
    "/hospital/<int:hospital_id>/"
    "request/<int:request_id>/matching-donors"
)
def matching_donors(hospital_id, request_id):

    if not require_hospital(hospital_id):
        return redirect(url_for("hospital_login"))

    connection = get_db_connection()

    try:

        hospital = connection.execute(
            """
            SELECT *
            FROM hospitals
            WHERE id = ?
            """,
            (hospital_id,)
        ).fetchone()

        if hospital is None:
            return "Hospital not found", 404

        blood_request = connection.execute(
            """
            SELECT *
            FROM blood_requests
            WHERE id = ?
              AND hospital_id = ?
            """,
            (request_id, hospital_id)
        ).fetchone()

        if blood_request is None:
            return "Blood request not found", 404

        donor_rows = connection.execute(
            """
            SELECT *
            FROM donors
            WHERE blood_group = ?
              AND available = 1
            ORDER BY id ASC
            """,
            (blood_request["blood_group"],)
        ).fetchall()

        # ==================================================
        # FIND ELIGIBLE DONORS
        # ==================================================

        matching_donors_list = []

        for donor_row in donor_rows:

            last_donation = donor_row["last_donation"]

            eligibility = check_donor_eligibility(
                last_donation
            )

            print(
                "MATCH CHECK:",
                donor_row["id"],
                donor_row["name"],
                last_donation,
                eligibility
            )

            if eligibility != "Eligible":
                continue

            donor = dict(donor_row)

            donor["distance"] = calculate_distance(
                hospital["latitude"],
                hospital["longitude"],
                donor.get("latitude"),
                donor.get("longitude")
            )

            donor["eligibility"] = "Eligible"

            matching_donors_list.append(donor)


        # ==================================================
        # PRIORITY MATCHING
        #
        # Example:
        # units_required = 3
        #
        # nearest 3 eligible donors -> Accepted
        # remaining eligible donors -> Hold
        # ==================================================

        try:
            required_units = int(
                blood_request["units_required"] or 1
            )
        except (ValueError, TypeError):
            required_units = 1

        required_units = max(
            1,
            required_units
        )


        # Nearest donors first
        matching_donors_list.sort(
            key=lambda donor: (
                donor.get("distance")
                if donor.get("distance") is not None
                else float("inf")
            )
        )


        for index, donor in enumerate(
            matching_donors_list
        ):

            if index < required_units:

                donor["match_status"] = "Accepted"

            else:

                donor["match_status"] = "Hold"


        print(
            "MATCH PRIORITY:",
            [
                (
                    d["id"],
                    d["name"],
                    d.get("distance"),
                    d.get("match_status")
                )
                for d in matching_donors_list
            ]
        )

        print(
            "FINAL MATCHING DONORS:",
            [
                (d["id"], d["name"], d["last_donation"])
                for d in matching_donors_list
            ]
        )

        responses = connection.execute(
            """
            SELECT *
            FROM donor_responses
            WHERE request_id = ?
            """,
            (request_id,)
        ).fetchall()

        response_map = {
            row["donor_id"]: row["response"]
            for row in responses
        }

        return render_template(
            "matching_donors.html",
            hospital=hospital,
            blood_request=blood_request,
            donors=matching_donors_list,
            matching_donors=matching_donors_list,
            response_map=response_map,
            hospital_id=hospital_id,
            request_id=request_id
        )

    except Exception as error:

        print(
            "MATCHING DONORS ERROR:",
            repr(error)
        )

        raise

    finally:
        connection.close()


# ==========================================================
# HOSPITAL - VIEW DONORS WHO RESPONDED
# ==========================================================

@app.route(
    "/hospital/<int:hospital_id>/"
    "request/<int:request_id>/responses"
)
def hospital_request_responses(
    hospital_id,
    request_id
):

    # ------------------------------------------------------
    # CHECK HOSPITAL LOGIN
    # ------------------------------------------------------

    if not require_hospital(hospital_id):
        return redirect(
            url_for("hospital_login")
        )

    connection = get_db_connection()

    try:

        # --------------------------------------------------
        # GET REQUEST
        # --------------------------------------------------

        blood_request = connection.execute(
            """
            SELECT *
            FROM blood_requests

            WHERE id = ?
              AND hospital_id = ?
            """,
            (
                request_id,
                hospital_id
            )
        ).fetchone()

        if blood_request is None:

            return (
                "Blood request not found",
                404
            )

        # --------------------------------------------------
        # GET HOSPITAL
        # --------------------------------------------------

        hospital = connection.execute(
            """
            SELECT *
            FROM hospitals
            WHERE id = ?
            """,
            (hospital_id,)
        ).fetchone()

        # --------------------------------------------------
        # GET DONOR RESPONSES
        # --------------------------------------------------

        responses = connection.execute(
            """
            SELECT

                donor_responses.id
                    AS response_id,

                donor_responses.response,

                donor_responses.response_time,

                donors.id
                    AS donor_id,

                donors.name
                    AS donor_name,

                donors.blood_group,

                donors.phone,

                donors.email,

                donors.latitude,

                donors.longitude,

                donors.available,

                donors.verified

            FROM donor_responses

            JOIN donors
                ON donor_responses.donor_id =
                   donors.id

            WHERE donor_responses.request_id = ?

            ORDER BY
                CASE
                    WHEN donor_responses.response =
                        'Accepted'
                    THEN 1

                    ELSE 2
                END,

                donor_responses.id DESC
            """,
            (request_id,)
        ).fetchall()

        return render_template(
            "hospital_request_responses.html",

            hospital=hospital,

            blood_request=blood_request,

            responses=responses,

            hospital_id=hospital_id,

            request_id=request_id
        )

    finally:

        connection.close()


# ==========================================================
# HOSPITAL CONFIRM DONOR FLOW REMOVED - donor acceptance now creates active donation directly.


# ADMIN DASHBOARD
# ==========================================================

@app.route(
    "/admin-dashboard"
)
def admin_dashboard():

    if not require_admin():

        return redirect(
            url_for("admin_login")
        )

    connection = get_db_connection()

    try:

        # --------------------------------------------------
        # DONORS
        # --------------------------------------------------

        donors = connection.execute(
            """
            SELECT *
            FROM donors
            ORDER BY id DESC
            """
        ).fetchall()

        # --------------------------------------------------
        # HOSPITALS
        # --------------------------------------------------

        hospitals = connection.execute(
            """
            SELECT *
            FROM hospitals
            ORDER BY id DESC
            """
        ).fetchall()

        # --------------------------------------------------
        # BLOOD BANKS
        # --------------------------------------------------

        blood_banks = connection.execute(
            """
            SELECT *
            FROM blood_banks
            ORDER BY id DESC
            """
        ).fetchall()

        # --------------------------------------------------
        # ACTIVE DONATIONS
        # --------------------------------------------------

        active_donations = connection.execute(
            """
            SELECT

                active_donations.*,

                donors.name
                    AS donor_name,

                donors.blood_group,

                donors.phone
                    AS donor_phone,

                hospitals.hospital_name,

                hospitals.phone
                    AS hospital_phone,

                blood_requests.patient_name,

                blood_requests.blood_group
                    AS requested_blood_group,

                blood_requests.units_required,

                blood_requests.urgency

            FROM active_donations

            JOIN donors
                ON active_donations.donor_id =
                   donors.id

            JOIN hospitals
                ON active_donations.hospital_id =
                   hospitals.id

            JOIN blood_requests
                ON active_donations.request_id =
                   blood_requests.id

            ORDER BY active_donations.id DESC
            """
        ).fetchall()

        # --------------------------------------------------
        # PENDING BLOOD BANKS
        # --------------------------------------------------

        pending_blood_banks = connection.execute(
            """
            SELECT *
            FROM blood_banks

            WHERE verified = 0

            ORDER BY id DESC
            """
        ).fetchall()
        return render_template(
            "admin_dashboard.html",

            donors=donors,

            hospitals=hospitals,

            blood_banks=blood_banks,

            active_donations=active_donations,

            pending_blood_banks=
                pending_blood_banks,

            pending_donations=
                pending_donations
        )

    finally:

        connection.close()


# ==========================================================
# DONOR - START JOURNEY / LIVE TRACKING
# ==========================================================

@app.route(
    "/start-donation/"
    "<int:donation_id>/"
    "<int:donor_id>"
)
def start_donation(
    donation_id,
    donor_id
):

    # ------------------------------------------------------
    # CHECK DONOR LOGIN
    # ------------------------------------------------------

    if not require_donor(donor_id):

        return redirect(
            url_for("donor_login")
        )

    connection = get_db_connection()

    try:

        # --------------------------------------------------
        # GET DONATION
        # --------------------------------------------------

        donation = connection.execute(
            """
            SELECT *

            FROM active_donations

            WHERE id = ?

              AND donor_id = ?
            """,
            (
                donation_id,
                donor_id
            )
        ).fetchone()

        if donation is None:

            return (
                "Donation not found",
                404
            )

        # --------------------------------------------------
        # ALREADY COMPLETED
        # --------------------------------------------------

        if donation["completed"] == 1:

            flash(
                "This donation has already been completed.",
                "warning"
            )

            return redirect(
                url_for(
                    "donor_responses",
                    donor_id=donor_id
                )
            )

        

        # --------------------------------------------------
        # START TRACKING
        # --------------------------------------------------

        connection.execute(
            """
            UPDATE active_donations

            SET
                tracking = 1,
                status = 'Donor On The Way'

            WHERE id = ?

              AND donor_id = ?

              AND completed = 0
            """,
            (
                donation_id,
                donor_id
            )
        )

        # --------------------------------------------------
        # UPDATE REQUEST
        # --------------------------------------------------

        connection.execute(
            """
            UPDATE blood_requests

            SET status = 'Donor On The Way'

            WHERE id = ?
            """,
            (
                donation["request_id"],
            )
        )

        connection.commit()

        flash(
            "Live location sharing started.",
            "success"
        )

        return redirect(
            url_for(
                "donor_tracking",
                donor_id=donor_id,
                donation_id=donation_id
            )
        )
    except Exception as error:

        connection.rollback()

        print(
            "START DONATION ERROR:",
            error
        )

        flash(
            f"Unable to start tracking: {error}",
            "danger"
        )

        return redirect(
            url_for(
                "donor_responses",
                donor_id=donor_id
            )
        )

    finally:

        connection.close()


# ==========================================================
# ==========================================================
# DONOR LIVE TRACKING PAGE
# ==========================================================

@app.route(
    "/donor-tracking/<int:donor_id>/<int:donation_id>"
)
def donor_tracking(
    donor_id,
    donation_id
):

    if not require_donor(donor_id):

        return redirect(
            url_for("donor_login")
        )

    connection = get_db_connection()

    try:

        donation = connection.execute(
            """
            SELECT

                active_donations.*,

                blood_requests.patient_name,

                blood_requests.blood_group,

                blood_requests.units_required,

                blood_requests.location,

                hospitals.hospital_name,

                hospitals.location
                    AS hospital_location,

                hospitals.latitude
                    AS hospital_latitude,

                hospitals.longitude
                    AS hospital_longitude

            FROM active_donations

            JOIN blood_requests
                ON active_donations.request_id =
                   blood_requests.id

            JOIN hospitals
                ON active_donations.hospital_id =
                   hospitals.id

            WHERE active_donations.id = ?

              AND active_donations.donor_id = ?

            """,
            (
                donation_id,
                donor_id
            )
        ).fetchone()

        if donation is None:

            flash(
                "Donation not found.",
                "danger"
            )

            return redirect(
                url_for(
                    "donor_responses",
                    donor_id=donor_id
                )
            )

        return render_template(
            "donor_tracking.html",
            donation=donation,
            donor_id=donor_id,
            donation_id=donation_id
        )

    finally:

        connection.close()


# ==========================================================# GET DONOR LIVE LOCATION
# ==========================================================

@app.route(
    "/get-location/<int:donation_id>"
)
def get_location(donation_id):

    connection = get_db_connection()

    try:

        row = connection.execute(
            """
            SELECT

                current_latitude,

                current_longitude,

                last_updated,

                status,

                tracking,

                completed

            FROM active_donations

            WHERE id = ?
            """,
            (donation_id,)
        ).fetchone()

        if row is None:

            return jsonify(
                {
                    "latitude": None,
                    "longitude": None,
                    "status": "Not Found",
                    "tracking": 0,
                    "completed": 0
                }
            ), 404

        return jsonify(
            {
                "latitude":
                    row["current_latitude"],

                "longitude":
                    row["current_longitude"],

                "last_updated":
                    row["last_updated"],

                "status":
                    row["status"],

                "tracking":
                    row["tracking"],

                "completed":
                    row["completed"]
            }
        )

    finally:

        connection.close()


# ==========================================================
# DONOR - UPDATE LIVE LOCATION
# ==========================================================

@app.route(
    "/update-location",
    methods=["POST"]
)
def update_location():

    donor_id = request.form.get(
        "donor_id"
    )

    donation_id = request.form.get(
        "donation_id"
    )

    latitude = request.form.get(
        "latitude"
    )

    longitude = request.form.get(
        "longitude"
    )

    # ------------------------------------------------------
    # VALIDATE INPUT
    # ------------------------------------------------------

    if (
        not donor_id
        or not latitude
        or not longitude
    ):

        return jsonify(
            {
                "success": False,
                "error":
                    "Missing donor or location"
            }
        ), 400

    try:

        donor_id = int(
            donor_id
        )

        donation_id = (
            int(donation_id)
            if donation_id
            else None
        )

        latitude = float(
            latitude
        )

        longitude = float(
            longitude
        )

    except (ValueError, TypeError):

        return jsonify(
            {
                "success": False,
                "error":
                    "Invalid location values"
            }
        ), 400

    # ------------------------------------------------------
    # CHECK DONOR SESSION
    # ------------------------------------------------------

    if session.get("donor_id") != donor_id:

        return jsonify(
            {
                "success": False,
                "error":
                    "Unauthorized"
            }
        ), 401

    connection = get_db_connection()

    try:

        # --------------------------------------------------
        # UPDATE SPECIFIC DONATION
        # --------------------------------------------------

        if donation_id is not None:

            cursor = connection.execute(
                """
                UPDATE active_donations

                SET
                    current_latitude = ?,

                    current_longitude = ?,

                    last_updated =
                        CURRENT_TIMESTAMP

                WHERE id = ?

                  AND donor_id = ?

                  AND tracking = 1

                  AND completed = 0
                """,
                (
                    latitude,
                    longitude,
                    donation_id,
                    donor_id
                )
            )

        # --------------------------------------------------
        # UPDATE DONOR'S ACTIVE DONATION
        # --------------------------------------------------

        else:

            cursor = connection.execute(
                """
                UPDATE active_donations

                SET
                    current_latitude = ?,

                    current_longitude = ?,

                    last_updated =
                        CURRENT_TIMESTAMP

                WHERE donor_id = ?

                  AND tracking = 1

                  AND completed = 0
                """,
                (
                    latitude,
                    longitude,
                    donor_id
                )
            )

        connection.commit()

        if cursor.rowcount == 0:

            return jsonify(
                {
                    "success": False,
                    "error":
                        "No active tracking session found"
                }
            ), 404

        return jsonify(
            {
                "success": True
            }
        )

    except Exception as error:

        connection.rollback()

        print(
            "UPDATE LOCATION ERROR:",
            error
        )

        return jsonify(
            {
                "success": False,
                "error": str(error)
            }
        ), 500

    finally:

        connection.close()


# ==========================================================
# HOSPITAL - TRACK DONOR
# ==========================================================

@app.route(
    "/hospital/<int:hospital_id>/"
    "track-donation/<int:donation_id>"
)
def hospital_track_donation(
    hospital_id,
    donation_id
):

    if not require_hospital(hospital_id):

        return redirect(
            url_for("hospital_login")
        )

    connection = get_db_connection()

    try:

        donation = connection.execute(
            """
            SELECT

                active_donations.*,

                donors.name
                    AS donor_name,

                donors.phone
                    AS donor_phone,

                donors.blood_group,

                blood_requests.patient_name,

                blood_requests.blood_group
                    AS requested_blood_group,

                blood_requests.units_required,

                blood_requests.location,

                blood_requests.latitude
                    AS hospital_latitude,

                blood_requests.longitude
                    AS hospital_longitude

            FROM active_donations

            JOIN donors
                ON active_donations.donor_id =
                   donors.id

            JOIN blood_requests
                ON active_donations.request_id =
                   blood_requests.id

            WHERE active_donations.id = ?

              AND active_donations.hospital_id = ?
            """,
            (
                donation_id,
                hospital_id
            )
        ).fetchone()

        if donation is None:

            return (
                "Donation not found",
                404
            )

        hospital = connection.execute(
            """
            SELECT *
            FROM hospitals
            WHERE id = ?
            """,
            (hospital_id,)
        ).fetchone()

        return render_template(
            "track_donation.html",

            donation=donation,

            hospital=hospital,

            hospital_id=hospital_id,

            donation_id=donation_id
        )

    finally:

        connection.close()


# ==========================================================
# ADMIN - COMPLETE DONATION
# ==========================================================

@app.route(
    "/complete-donation/<int:donation_id>"
)
def complete_donation(donation_id):

    if not require_admin():

        return redirect(
            url_for("admin_login")
        )

    connection = get_db_connection()

    try:

        # --------------------------------------------------
        # GET DONATION
        # --------------------------------------------------

        donation = connection.execute(
            """
            SELECT *
            FROM active_donations
            WHERE id = ?
            """,
            (donation_id,)
        ).fetchone()

        if donation is None:

            return (
                "Donation not found",
                404
            )

        # --------------------------------------------------
        # ALREADY COMPLETED
        # --------------------------------------------------

        if donation["completed"] == 1:

            flash(
                "Donation is already completed.",
                "warning"
            )

            return redirect(
                url_for("admin_dashboard")
            )

        # --------------------------------------------------
        # COMPLETE DONATION
        # --------------------------------------------------

        connection.execute(
            """
            UPDATE active_donations

            SET
                completed = 1,

                tracking = 0,

                status = 'Completed'

            WHERE id = ?
            """,
            (donation_id,)
        )

        # --------------------------------------------------
        # COMPLETE BLOOD REQUEST
        # --------------------------------------------------

        connection.execute(
            """
            UPDATE blood_requests

            SET status = 'Completed'

            WHERE id = ?
            """,
            (
                donation["request_id"],
            )
        )

        # --------------------------------------------------
        # MARK DONOR AS TEMPORARILY UNAVAILABLE
        #
        # The donor has completed the current donation and must wait 56 days.
        # --------------------------------------------------

        connection.execute(
            """
            UPDATE donors

            SET
                last_donation = DATE('now'),
                available = 0

            WHERE id = ?
            """,
            (
                donation["donor_id"],
            )
        )

        # --------------------------------------------------
        # SAVE
        # --------------------------------------------------

        connection.commit()

        flash(
            "Donation marked as completed. "
            "Donor is temporarily unavailable for 56 days.",
            "success"
        )

        return redirect(
            url_for("admin_dashboard")
        )

    except Exception as error:

        connection.rollback()

        print(
            "COMPLETE DONATION ERROR:",
            error
        )

        flash(
            f"Unable to complete donation: {error}",
            "danger"
        )

        return redirect(
            url_for("admin_dashboard")
        )

    finally:

        connection.close()


# ==========================================================
# API - UNREAD DONOR NOTIFICATIONS
# ==========================================================

@app.route(
    "/api/notifications/<int:donor_id>"
)
def api_notifications(donor_id):

    if not require_donor(donor_id):

        return jsonify(
            {
                "error": "Unauthorized"
            }
        ), 401

    connection = get_db_connection()

    try:

        notifications = connection.execute(
            """
            SELECT *

            FROM notifications

            WHERE donor_id = ?

              AND is_read = 0

            ORDER BY id DESC
            """,
            (donor_id,)
        ).fetchall()

        result = []

        for notification in notifications:

            result.append(
                {
                    "id":
                        notification["id"],

                    "message":
                        notification["message"],

                    "request_id":
                        notification["request_id"],

                    "created_at":
                        notification["created_at"]
                }
            )

        return jsonify(
            {
                "count": len(result),

                "notifications":
                    result
            }
        )

    finally:

        connection.close()


# ==========================================================
# REGISTERED DONORS
# ==========================================================

@app.route(
    "/donors"
)
def donors():

    connection = get_db_connection()

    try:

        donor_list = connection.execute(
            """
            SELECT *
            FROM donors
            ORDER BY id DESC
            """
        ).fetchall()

        donors_with_status = []

        for donor in donor_list:

            donor_data = dict(
                donor
            )

            donor_data[
                "eligibility_status"
            ] = check_donor_eligibility(
                donor["last_donation"]
            )

            donors_with_status.append(
                donor_data
            )

        return render_template(
            "donors.html",

            donors=donors_with_status
        )

    finally:

        connection.close()


# ==========================================================
# CHECK SAVED BLOOD REQUESTS
# ==========================================================

@app.route(
    "/check-requests"
)
def check_requests():

    connection = get_db_connection()

    try:

        blood_requests = connection.execute(
            """
            SELECT *
            FROM blood_requests
            ORDER BY id DESC
            """
        ).fetchall()

        output = ""

        for blood_request in blood_requests:

            output += (
                f"ID: "
                f"{blood_request['id']}"
                f"<br>"

                f"Hospital ID: "
                f"{blood_request['hospital_id']}"
                f"<br>"

                f"Patient: "
                f"{blood_request['patient_name']}"
                f"<br>"

                f"Blood Group: "
                f"{blood_request['blood_group']}"
                f"<br>"

                f"Status: "
                f"{blood_request['status']}"
                f"<br>"

                f"<hr>"
            )

        if output == "":

            output = (
                "No blood requests found "
                "in the database."
            )

        return output

    finally:

        connection.close()
# ==========================================================
# DONOR REGISTRATION
# ==========================================================

@app.route(
    "/donor-register",
    methods=["GET", "POST"]
)
def donor_register():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        blood_group = request.form.get(
            "blood_group",
            ""
        ).strip().upper()

        age = request.form.get(
            "age",
            ""
        ).strip()

        weight = request.form.get(
            "weight",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        location = request.form.get(
            "location",
            ""
        ).strip()

        latitude = request.form.get(
            "latitude",
            ""
        ).strip()

        longitude = request.form.get(
            "longitude",
            ""
        ).strip()

        last_donation = request.form.get(
            "last_donation",
            ""
        ).strip()


        if not all([
            name,
            email,
            phone,
            blood_group,
            password
        ]):

            flash(
                "Please fill all required fields.",
                "danger"
            )

            return render_template(
                "donor_register.html"
            )


        valid_groups = [
            "A+",
            "A-",
            "B+",
            "B-",
            "AB+",
            "AB-",
            "O+",
            "O-"
        ]


        if blood_group not in valid_groups:

            flash(
                "Invalid blood group.",
                "danger"
            )

            return render_template(
                "donor_register.html"
            )


        age_value = None
        weight_value = None

        try:

            if age:
                age_value = int(age)

            if weight:
                weight_value = float(weight)

        except ValueError:

            age_value = None
            weight_value = None


        latitude_value = None
        longitude_value = None


        try:

            if latitude:
                latitude_value = float(
                    latitude
                )

            if longitude:
                longitude_value = float(
                    longitude
                )

        except ValueError:

            latitude_value = None
            longitude_value = None


        hashed_password = (
            generate_password_hash(
                password
            )
        )


        connection = get_db_connection()

        try:

            connection.execute(
                """
                INSERT INTO donors
                (
                    name,
                    email,
                    phone,
                    blood_group,
                    password,
                    location,
                    latitude,
                    longitude,
                    last_donation,
                    age,
                    weight,
                    verified,
                    available
                )
                VALUES
                (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1
                )
                """,
                (
                    name,
                    email,
                    phone,
                    blood_group,
                    hashed_password,
                    location,
                    latitude_value,
                    longitude_value,
                    last_donation,
                    age_value,
                    weight_value
                )
            )

            connection.commit()

            flash(
                "Registration successful. You can login now.",
                "success"
            )

            return redirect(
                url_for(
                    "donor_login"
                )
            )

        except sqlite3.IntegrityError as e:
            connection.rollback()
            flash(f"Registration failed: {e}", "error")

            flash(
                "Email already registered.",
                "danger"
            )

            return render_template(
                "donor_register.html"
            )

        except Exception as error:

            connection.rollback()

            print(
                "DONOR REGISTER ERROR:",
                error
            )

            flash(
                "Registration failed.",
                "danger"
            )

            return render_template(
                "donor_register.html"
            )

        finally:

            connection.close()


    return render_template(
        "donor_register.html"
    )


# ==========================================================
# DONOR LOGIN
# ==========================================================

@app.route(
    "/donor-login",
    methods=["GET", "POST"]
)
def donor_login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )


        connection = get_db_connection()

        try:

            donor = connection.execute(
                """
                SELECT *
                FROM donors
                WHERE email = ?
                """,
                (email,)
            ).fetchone()

        finally:

            connection.close()


        if donor is None:

            return render_template(
                "donor_login.html",
                error="Invalid email or password."
            )


        if not check_password_hash(
            donor["password"],
            password
        ):

            return render_template(
                "donor_login.html",
                error="Invalid email or password."
            )




        session.clear()

        session[
            "donor_id"
        ] = donor["id"]

        session[
            "donor_name"
        ] = donor["name"]


        return redirect(
            url_for(
                "donor_dashboard",
                donor_id=donor["id"]
            )
        )


    return render_template(
        "donor_login.html"
    )


# ==========================================================
# DONOR DASHBOARD
# ==========================================================

@app.route(
    "/donor-dashboard/<int:donor_id>"
)
def donor_dashboard(donor_id):

    if not require_donor(donor_id):

        return redirect(
            url_for(
                "donor_login"
            )
        )


    connection = get_db_connection()

    try:

        donor = connection.execute(
            """
            SELECT *
            FROM donors
            WHERE id = ?
            """,
            (donor_id,)
        ).fetchone()


        if donor is None:

            session.clear()

            return redirect(
                url_for(
                    "donor_login"
                )
            )


        unread_count = connection.execute(
            """
            SELECT COUNT(*) AS count
            FROM notifications
            WHERE donor_id = ?
              AND is_read = 0
            """,
            (donor_id,)
        ).fetchone()["count"]


        response_count = connection.execute(
            """
            SELECT COUNT(*) AS count
            FROM donor_responses
            WHERE donor_id = ?
            """,
            (donor_id,)
        ).fetchone()["count"]


        active_donation = connection.execute(
            """
            SELECT

                active_donations.*,

                blood_requests.patient_name,

                blood_requests.blood_group,

                blood_requests.units_required,

                blood_requests.urgency,

                blood_requests.location

            FROM active_donations

            JOIN blood_requests

                ON active_donations.request_id =
                   blood_requests.id

            WHERE active_donations.donor_id = ?

              AND active_donations.completed = 0

            ORDER BY active_donations.id DESC

            LIMIT 1
            """,
            (donor_id,)
        ).fetchone()


        eligibility = (
            check_donor_eligibility(
                donor["last_donation"]
            )
        )


        return render_template(
            "donor_dashboard.html",

            donor=donor,

            donor_id=donor_id,

            unread_count=unread_count,
            unread_notifications=unread_count,

            response_count=response_count,

            active_donation=active_donation,

            eligibility=eligibility
        )

    finally:

        connection.close()


# ==========================================================
# DONOR LOGOUT
# ==========================================================

@app.route(
    "/donor-logout"
)
def donor_logout():

    session.clear()

    return redirect(
        url_for(
            "donor_login"
        )
    )


# ==========================================================
# DONOR AVAILABILITY
# ==========================================================

@app.route(
    "/donor/<int:donor_id>/toggle-availability",
    methods=["POST", "GET"]
)
def toggle_donor_availability(donor_id):

    if not require_donor(donor_id):

        return redirect(
            url_for(
                "donor_login"
            )
        )


    connection = get_db_connection()

    try:

        donor = connection.execute(
            """
            SELECT *
            FROM donors
            WHERE id = ?
            """,
            (donor_id,)
        ).fetchone()


        if donor is None:

            return (
                "Donor not found.",
                404
            )


        current_status = int(
            donor["available"] or 0
        )


        # --------------------------------------------------
        # DO NOT ALLOW TURNING OFF AVAILABILITY
        # WHILE AN ACTIVE DONATION EXISTS
        # --------------------------------------------------

        active = connection.execute(
            """
            SELECT id
            FROM active_donations

            WHERE donor_id = ?

              AND completed = 0
            """,
            (donor_id,)
        ).fetchone()


        if active is not None:

            flash(
                "You cannot change availability "
                "while a donation is active.",
                "warning"
            )

            return redirect(
                url_for(
                    "donor_dashboard",
                    donor_id=donor_id
                )
            )


        new_status = (
            0
            if current_status == 1
            else 1
        )



        # --------------------------------------------------
        # CHECK 56-DAY ELIGIBILITY BEFORE TURNING ON
        # --------------------------------------------------

        if new_status == 1:

            eligibility = check_donor_eligibility(
                donor["last_donation"]
            )

            if eligibility != "Eligible":

                flash(
                    "You cannot become available yet. "
                    + eligibility,
                    "warning"
                )

                return redirect(
                    url_for(
                        "donor_dashboard",
                        donor_id=donor_id
                    )
                )


        connection.execute(
            """
            UPDATE donors

            SET available = ?

            WHERE id = ?
            """,
            (
                new_status,
                donor_id
            )
        )


        connection.commit()


        if new_status == 1:

            flash(
                "You are now available for blood requests.",
                "success"
            )

        else:

            flash(
                "You are now unavailable.",
                "warning"
            )


        return redirect(
            url_for(
                "donor_dashboard",
                donor_id=donor_id
            )
        )

    except Exception as error:

        connection.rollback()

        print(
            "TOGGLE AVAILABILITY ERROR:",
            error
        )

        flash(
            "Unable to update availability.",
            "danger"
        )

        return redirect(
            url_for(
                "donor_dashboard",
                donor_id=donor_id
            )
        )

    finally:

        connection.close()


# ==========================================================
# HOSPITAL REGISTRATION
# ==========================================================

@app.route(
    "/hospital-register",
    methods=["GET", "POST"]
)
def hospital_register():

    if request.method == "POST":

        hospital_name = request.form.get(
            "hospital_name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        location = request.form.get(
            "location",
            ""
        ).strip()

        latitude = request.form.get(
            "latitude",
            ""
        ).strip()

        longitude = request.form.get(
            "longitude",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )


        if not all([
            hospital_name,
            email,
            phone,
            password
        ]):

            flash(
                "Please fill all required fields.",
                "danger"
            )

            return render_template(
                "hospital_register.html"
            )


        latitude_value = None
        longitude_value = None


        try:

            if latitude:
                latitude_value = float(
                    latitude
                )

            if longitude:
                longitude_value = float(
                    longitude
                )

        except ValueError:

            latitude_value = None
            longitude_value = None


        hashed_password = (
            generate_password_hash(
                password
            )
        )


        connection = get_db_connection()

        try:

            connection.execute(
                """
                INSERT INTO hospitals
                (
                    hospital_name,
                    email,
                    phone,
                    location,
                    latitude,
                    longitude,
                    password,
                    verified
                )

                VALUES
                (
                    ?, ?, ?, ?, ?, ?, ?, 1
                )
                """,
                (
                    hospital_name,
                    email,
                    phone,
                    location,
                    latitude_value,
                    longitude_value,
                    hashed_password
                )
            )

            connection.commit()


            flash(
                "Hospital registration successful. "
                "You can now login.",
                "success"
            )


            return redirect(
                url_for(
                    "hospital_login"
                )
            )

        except sqlite3.IntegrityError as e:
            connection.rollback()
            flash(f"Registration failed: {e}", "error")

            flash(
                "This email is already registered.",
                "danger"
            )

            return render_template(
                "hospital_register.html"
            )

        except Exception as error:

            connection.rollback()

            print(
                "HOSPITAL REGISTER ERROR:",
                error
            )

            flash(
                "Hospital registration failed.",
                "danger"
            )

            return render_template(
                "hospital_register.html"
            )

        finally:

            connection.close()


    return render_template(
        "hospital_register.html"
    )


# ==========================================================
# HOSPITAL LOGIN
# ==========================================================

@app.route(
    "/hospital-login",
    methods=["GET", "POST"]
)
def hospital_login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )


        connection = get_db_connection()

        try:

            hospital = connection.execute(
                """
                SELECT *
                FROM hospitals
                WHERE email = ?
                """,
                (email,)
            ).fetchone()

        finally:

            connection.close()


        if hospital is None:

            return render_template(
                "hospital_login.html",
                error="Invalid email or password."
            )


        if not check_password_hash(
            hospital["password"],
            password
        ):

            return render_template(
                "hospital_login.html",
                error="Invalid email or password."
            )




        session.clear()

        session[
            "hospital_id"
        ] = hospital["id"]

        session[
            "hospital_name"
        ] = hospital["hospital_name"]


        return redirect(
            url_for(
                "hospital_dashboard",
                hospital_id=hospital["id"]
            )
        )


    return render_template(
        "hospital_login.html"
    )

# ==========================================================
# HOSPITAL EMERGENCY REQUEST STATUS
# ==========================================================

@app.route(
    "/hospital/<int:hospital_id>/emergency-request-status"
)
def hospital_emergency_request_status(hospital_id):

    if not require_hospital(hospital_id):
        return redirect(url_for("hospital_login"))

    connection = get_db_connection()

    try:
        hospital = connection.execute(
            """
            SELECT *
            FROM hospitals
            WHERE id = ?
            """,
            (hospital_id,)
        ).fetchone()

        if hospital is None:
            flash("Hospital not found.", "danger")
            return redirect(url_for("hospital_login"))

        # Get this hospital's blood requests
        requests = connection.execute(
            """
            SELECT *
            FROM blood_requests
            WHERE hospital_id = ?
            ORDER BY id DESC
            """,
            (hospital_id,)
        ).fetchall()

        return render_template(
            "hospital_emergency_status.html",
            hospital=hospital,
            requests=requests,
            hospital_id=hospital_id
        )

    finally:
        connection.close()
# ==========================================================
# HOSPITAL DASHBOARD
# ==========================================================

@app.route(
    "/hospital/<int:hospital_id>/dashboard"
)
def hospital_dashboard(hospital_id):

    if not require_hospital(hospital_id):

        return redirect(
            url_for(
                "hospital_login"
            )
        )


    connection = get_db_connection()

    try:

        hospital = connection.execute(
            """
            SELECT *
            FROM hospitals
            WHERE id = ?
            """,
            (hospital_id,)
        ).fetchone()


        if hospital is None:

            session.clear()

            return redirect(
                url_for(
                    "hospital_login"
                )
            )


        requests_count = connection.execute(
            """
            SELECT COUNT(*) AS count

            FROM blood_requests

            WHERE hospital_id = ?
            """,
            (hospital_id,)
        ).fetchone()["count"]


        pending_count = connection.execute(
            """
            SELECT COUNT(*) AS count

            FROM blood_requests

            WHERE hospital_id = ?

              AND status IN (
                  'Pending',
                  'Donor Confirmed',

                  'Donor On The Way'
              )
            """,
            (hospital_id,)
        ).fetchone()["count"]


        active_donations = connection.execute(
            """
            SELECT

                active_donations.*,

                donors.name
                    AS donor_name,

                donors.phone
                    AS donor_phone,

                donors.blood_group,

                blood_requests.patient_name,

                blood_requests.blood_group
                    AS requested_blood_group,

                blood_requests.units_required,

                blood_requests.urgency

            FROM active_donations

            JOIN donors

                ON active_donations.donor_id =
                   donors.id

            JOIN blood_requests

                ON active_donations.request_id =
                   blood_requests.id

            WHERE active_donations.hospital_id = ?

              AND active_donations.completed = 0

            ORDER BY active_donations.id DESC
            """,
            (hospital_id,)
        ).fetchall()


        return render_template(
            "hospital_dashboard.html",

            hospital=hospital,

            hospital_id=hospital_id,

            requests_count=requests_count,

            pending_count=pending_count,

            active_donations=active_donations
        )

    finally:

        connection.close()


# ==========================================================
# HOSPITAL LOGOUT
# ==========================================================

@app.route(
    "/hospital-logout"
)
def hospital_logout():

    session.clear()

    return redirect(
        url_for(
            "hospital_login"
        )
    )


# ==========================================================
# BLOOD BANK REGISTRATION
# ==========================================================

@app.route(
    "/blood-bank-register",
    methods=["GET", "POST"]
)
def blood_bank_register():

    if request.method == "POST":

        blood_bank_name = request.form.get(
            "blood_bank_name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        location = request.form.get(
            "location",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )


        if not all([
            blood_bank_name,
            email,
            phone,
            password
        ]):

            flash(
                "Please fill all required fields.",
                "danger"
            )

            return render_template(
                "blood_bank_register.html"
            )


        hashed_password = (
            generate_password_hash(
                password
            )
        )


        connection = get_db_connection()

        try:

            connection.execute(
                """
                INSERT INTO blood_banks
                (
                    blood_bank_name,
                    email,
                    phone,
                    location,
                    password,
                    verified
                )

                VALUES
                (
                    ?, ?, ?, ?, ?, 1
                )
                """,
                (
                    blood_bank_name,
                    email,
                    phone,
                    location,
                    hashed_password
                )
            )

            connection.commit()


            flash(
                "Blood bank registered successfully. "
                "You can now login.",
                "success"
            )


            return redirect(
                url_for(
                    "blood_bank_login"
                )
            )

        except sqlite3.IntegrityError as e:
            connection.rollback()
            flash(f"Registration failed: {e}", "error")

            flash(
                "This email is already registered.",
                "danger"
            )

            return render_template(
                "blood_bank_register.html"
            )

        except Exception as error:

            connection.rollback()

            print(
                "BLOOD BANK REGISTER ERROR:",
                error
            )

            flash(
                "Blood bank registration failed.",
                "danger"
            )

            return render_template(
                "blood_bank_register.html"
            )

        finally:

            connection.close()


    return render_template(
        "blood_bank_register.html"
    )


# ==========================================================
# BLOOD BANK LOGIN
# ==========================================================

@app.route(
    "/blood-bank-login",
    methods=["GET", "POST"]
)
def blood_bank_login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )


        connection = get_db_connection()

        try:

            blood_bank = connection.execute(
                """
                SELECT *
                FROM blood_banks
                WHERE email = ?
                """,
                (email,)
            ).fetchone()

        finally:

            connection.close()


        if blood_bank is None:

            return render_template(
                "blood_bank_login.html",
                error="Invalid email or password."
            )


        if not check_password_hash(
            blood_bank["password"],
            password
        ):

            return render_template(
                "blood_bank_login.html",
                error="Invalid email or password."
            )




        session.clear()

        session[
            "blood_bank_id"
        ] = blood_bank["id"]

        session[
            "blood_bank_name"
        ] = blood_bank[
            "blood_bank_name"
        ]


        return redirect(
            url_for(
                "blood_bank_dashboard",
                blood_bank_id=blood_bank["id"]
            )
        )


    return render_template(
        "blood_bank_login.html"
    )


# ==========================================================
# BLOOD BANK DASHBOARD
# ==========================================================

@app.route(
    "/blood-bank/<int:blood_bank_id>/dashboard"
)
def blood_bank_dashboard(
    blood_bank_id
):

    if not require_blood_bank(
        blood_bank_id
    ):

        return redirect(
            url_for(
                "blood_bank_login"
            )
        )


    connection = get_db_connection()

    try:

        blood_bank = connection.execute(
            """
            SELECT *
            FROM blood_banks
            WHERE id = ?
            """,
            (blood_bank_id,)
        ).fetchone()


        if blood_bank is None:

            session.clear()

            return redirect(
                url_for(
                    "blood_bank_login"
                )
            )


        inventory_rows = connection.execute(
            """
            SELECT blood_group, units
            FROM blood_inventory
            WHERE blood_bank_id = ?
            ORDER BY blood_group
            """,
            (blood_bank_id,)
        ).fetchall()


        inventory = {
            row["blood_group"]: row["units"]
            for row in inventory_rows
        }


        return render_template(


        
            "blood_bank_dashboard.html",

            blood_bank=blood_bank,

            blood_bank_id=blood_bank_id,

            inventory=inventory
        )

    finally:

        connection.close()
# ==========================================================
# ==========================================================
# BLOOD BANK INVENTORY
# ==========================================================

@app.route(
    "/blood-bank/<int:blood_bank_id>/inventory",
    methods=["GET", "POST"]
)
def blood_bank_inventory(blood_bank_id):

    if not require_blood_bank(blood_bank_id):
        return redirect(url_for("blood_bank_login"))

    connection = get_db_connection()

    try:

        blood_bank = connection.execute(
            """
            SELECT *
            FROM blood_banks
            WHERE id = ?
            """,
            (blood_bank_id,)
        ).fetchone()

        if blood_bank is None:
            session.clear()
            return redirect(url_for("blood_bank_login"))

        # ================================================
        # SAVE INVENTORY
        # ================================================

        if request.method == "POST":

            blood_groups = [
                "A+", "A-",
                "B+", "B-",
                "AB+", "AB-",
                "O+", "O-"
            ]

            for blood_group in blood_groups:

                units = request.form.get(f"units_{blood_group}", "0")

                try:
                    units = int(units)
                    if units < 0:
                        units = 0
                except (TypeError, ValueError):
                    units = 0

                existing = connection.execute(
                    """
                    SELECT id
                    FROM blood_inventory
                    WHERE blood_bank_id = ?
                    AND blood_group = ?
                    """,
                    (blood_bank_id, blood_group)
                ).fetchone()

                if existing:

                    connection.execute(
                        """
                        UPDATE blood_inventory
                        SET units = ?,
                            last_updated = CURRENT_TIMESTAMP
                        WHERE id = ?
                        """,
                        (units, existing["id"])
                    )

                else:

                    connection.execute(
                        """
                        INSERT INTO blood_inventory
                        (
                            blood_bank_id,
                            blood_group,
                            units,
                            last_updated
                        )
                        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                        """,
                        (blood_bank_id, blood_group, units)
                    )

            connection.commit()

            flash(
                "Blood inventory updated successfully.",
                "success"
            )

            return redirect(
                url_for(
                    "blood_bank_inventory",
                    blood_bank_id=blood_bank_id
                )
            )

        # ================================================
        # LOAD INVENTORY
        # ================================================

        inventory_rows = connection.execute(
            """
            SELECT blood_group, units
            FROM blood_inventory
            WHERE blood_bank_id = ?
            ORDER BY blood_group
            """,
            (blood_bank_id,)
        ).fetchall()

        inventory = {
            row["blood_group"]: row["units"]
            for row in inventory_rows
        }

        return render_template(
            "blood_inventory.html",
            blood_bank=blood_bank,
            blood_bank_id=blood_bank_id,
            inventory=inventory
        )

    finally:
        connection.close()

# BLOOD BANK - RESPOND TO EMERGENCY REQUEST
# ==========================================================

@app.route(
    "/blood-bank/<int:blood_bank_id>/emergency/<int:request_id>/respond",
    methods=["POST"]
)
def respond_to_emergency_request(
    blood_bank_id,
    request_id
):

    if not require_blood_bank(
        blood_bank_id
    ):

        return redirect(
            url_for(
                "blood_bank_login"
            )
        )

    response = request.form.get(
        "response",
        ""
    ).strip().lower()

    if response not in [
        "accepted",
        "rejected"
    ]:

        flash(
            "Invalid response.",
            "danger"
        )

        return redirect(
            url_for(
                "blood_bank_emergency_support",
                blood_bank_id=blood_bank_id
            )
        )

    connection = get_db_connection()

    try:

        blood_request = connection.execute(
            """
            SELECT *
            FROM blood_requests
            WHERE id = ?
            """,
            (request_id,)
        ).fetchone()

        if blood_request is None:

            flash(
                "Emergency request not found.",
                "danger"
            )

            return redirect(
                url_for(
                    "blood_bank_emergency_support",
                    blood_bank_id=blood_bank_id
                )
            )

        existing = connection.execute(
            """
            SELECT id
            FROM blood_bank_supports
            WHERE blood_bank_id = ?
              AND request_id = ?
            """,
            (
                blood_bank_id,
                request_id
            )
        ).fetchone()

        if response == "accepted":

            if existing:

                connection.execute(
                    """
                    UPDATE blood_bank_supports

                    SET
                        support_status = 'Supported',
                        delivery_status =
                            'Waiting for Hospital Confirmation'

                    WHERE blood_bank_id = ?
                      AND request_id = ?
                    """,
                    (
                        blood_bank_id,
                        request_id
                    )
                )

            else:

                connection.execute(
                    """
                    INSERT INTO blood_bank_supports (
                        blood_bank_id,
                        request_id,
                        support_status,
                        delivery_status
                    )

                    VALUES (
                        ?,
                        ?,
                        'Supported',
                        'Waiting for Hospital Confirmation'
                    )
                    """,
                    (
                        blood_bank_id,
                        request_id
                    )
                )

            flash(
                "Blood bank support provided successfully.",
                "success"
            )

        else:

            if existing:

                connection.execute(
                    """
                    UPDATE blood_bank_supports

                    SET
                        support_status =
                            'Unable to Support',
                        delivery_status =
                            'Support Declined'

                    WHERE blood_bank_id = ?
                      AND request_id = ?
                    """,
                    (
                        blood_bank_id,
                        request_id
                    )
                )

            else:

                connection.execute(
                    """
                    INSERT INTO blood_bank_supports (
                        blood_bank_id,
                        request_id,
                        support_status,
                        delivery_status
                    )

                    VALUES (
                        ?,
                        ?,
                        'Unable to Support',
                        'Support Declined'
                    )
                    """,
                    (
                        blood_bank_id,
                        request_id
                    )
                )

            flash(
                "Unable to support this emergency request.",
                "warning"
            )

        connection.commit()

    except Exception as error:

        connection.rollback()

        print(
            "BLOOD BANK RESPONSE ERROR:",
            error
        )

        flash(
            "Unable to process response.",
            "danger"
        )

    finally:

        connection.close()

    return redirect(
        url_for(
            "blood_bank_emergency_support",
            blood_bank_id=blood_bank_id
        )
    )

# ==========================================================
# BLOOD BANK EMERGENCY SUPPORT
# ==========================================================

@app.route(
    "/blood-bank/<int:blood_bank_id>/emergency-support"
)
def blood_bank_emergency_support(
    blood_bank_id
):

    if not require_blood_bank(
        blood_bank_id
    ):

        return redirect(
            url_for(
                "blood_bank_login"
            )
        )

    connection = get_db_connection()

    try:

        blood_bank = connection.execute(
            """
            SELECT *
            FROM blood_banks
            WHERE id = ?
            """,
            (blood_bank_id,)
        ).fetchone()

        if blood_bank is None:

            session.clear()

            return redirect(
                url_for(
                    "blood_bank_login"
                )
            )

        emergency_requests = connection.execute(
            """
            SELECT
                br.id,
                br.patient_name,
                br.blood_group,
                br.units_required,
                br.urgency,
                br.location,
                br.status,
                h.hospital_name,
                h.phone AS hospital_phone,

                COALESCE(
                    bi.units,
                    0
                ) AS available_units,

                COALESCE(
                    bbs.support_status,
                    'No Response'
                ) AS support_status,

                COALESCE(
                    bbs.delivery_status,
                    'Waiting for Blood Bank Response'
                ) AS delivery_status

            FROM blood_requests br

            JOIN hospitals h
                ON h.id = br.hospital_id

            LEFT JOIN blood_inventory bi
                ON bi.blood_bank_id = ?
                AND bi.blood_group = br.blood_group

            LEFT JOIN blood_bank_supports bbs
                ON bbs.blood_bank_id = ?
                AND bbs.request_id = br.id

            WHERE br.status = 'Pending'

            ORDER BY
                CASE br.urgency
                    WHEN 'Critical' THEN 1
                    WHEN 'Urgent' THEN 2
                    WHEN 'High' THEN 3
                    ELSE 4
                END,
                br.id DESC
            """,
            (
                blood_bank_id,
                blood_bank_id
            )
        ).fetchall()

        return render_template(
            "blood_bank_emergency_support.html",
            blood_bank=blood_bank,
            blood_bank_id=blood_bank_id,
            emergency_requests=emergency_requests
        )

    finally:

        connection.close()

# ==========================================================
# BLOOD BANK LOGOUT
# ==========================================================

@app.route(
    "/blood-bank-logout"
)
def blood_bank_logout():

    session.clear()

    return redirect(
        url_for(
            "blood_bank_login"
        )
    )

# ==========================================================
# BLOOD BANK - START PREPARING BLOOD
# ==========================================================

@app.route(
    "/blood-bank/<int:blood_bank_id>/emergency/<int:request_id>/prepare",
    methods=["POST"]
)
def start_preparing_blood(
    blood_bank_id,
    request_id
):

    if not require_blood_bank(blood_bank_id):
        return redirect(
            url_for("blood_bank_login")
        )

    connection = get_db_connection()

    try:

        connection.execute(
            """
            UPDATE blood_bank_supports
            SET delivery_status =
                'Blood Being Prepared'
            WHERE blood_bank_id = ?
              AND request_id = ?
            """,
            (
                blood_bank_id,
                request_id
            )
        )

        connection.commit()

        flash(
            "Blood preparation started.",
            "success"
        )

    except Exception as error:

        connection.rollback()

        print(
            "START PREPARING ERROR:",
            error
        )

        flash(
            "Unable to start preparation.",
            "danger"
        )

    finally:

        connection.close()

    return redirect(
        url_for(
            "blood_bank_emergency_support",
            blood_bank_id=blood_bank_id
        )
    )


# ==========================================================
# BLOOD BANK - READY FOR DELIVERY
# ==========================================================

@app.route(
    "/blood-bank/<int:blood_bank_id>/emergency/<int:request_id>/ready",
    methods=["POST"]
)
def ready_for_delivery(
    blood_bank_id,
    request_id
):

    if not require_blood_bank(blood_bank_id):
        return redirect(
            url_for("blood_bank_login")
        )

    connection = get_db_connection()

    try:

        connection.execute(
            """
            UPDATE blood_bank_supports
            SET delivery_status =
                'Ready For Delivery'
            WHERE blood_bank_id = ?
              AND request_id = ?
            """,
            (
                blood_bank_id,
                request_id
            )
        )

        connection.commit()

        flash(
            "Blood is ready for delivery.",
            "success"
        )

    except Exception as error:

        connection.rollback()

        print(
            "READY FOR DELIVERY ERROR:",
            error
        )

        flash(
            "Unable to update delivery status.",
            "danger"
        )

    finally:

        connection.close()

    return redirect(
        url_for(
            "blood_bank_emergency_support",
            blood_bank_id=blood_bank_id
        )
    )


# ==========================================================
# BLOOD BANK - START DELIVERY
# ==========================================================

@app.route(
    "/blood-bank/<int:blood_bank_id>/emergency/<int:request_id>/delivery",
    methods=["POST"]
)
def start_blood_delivery(
    blood_bank_id,
    request_id
):

    if not require_blood_bank(blood_bank_id):
        return redirect(
            url_for("blood_bank_login")
        )

    connection = get_db_connection()

    try:

        connection.execute(
            """
            UPDATE blood_bank_supports
            SET delivery_status =
                'Out For Delivery'
            WHERE blood_bank_id = ?
              AND request_id = ?
            """,
            (
                blood_bank_id,
                request_id
            )
        )

        connection.commit()

        flash(
            "Blood delivery started.",
            "success"
        )

    except Exception as error:

        connection.rollback()

        print(
            "START DELIVERY ERROR:",
            error
        )

        flash(
            "Unable to start delivery.",
            "danger"
        )

    finally:

        connection.close()

    return redirect(
        url_for(
            "blood_bank_emergency_support",
            blood_bank_id=blood_bank_id
        )
    )


# ==========================================================
# BLOOD BANK - MARK DELIVERED
# ==========================================================

@app.route(
    "/blood-bank/<int:blood_bank_id>/emergency/<int:request_id>/delivered",
    methods=["POST"]
)
def mark_delivered(
    blood_bank_id,
    request_id
):

    if not require_blood_bank(blood_bank_id):
        return redirect(
            url_for("blood_bank_login")
        )

    connection = get_db_connection()

    try:

        connection.execute(
            """
            UPDATE blood_bank_supports
            SET delivery_status =
                'Delivered'
            WHERE blood_bank_id = ?
              AND request_id = ?
            """,
            (
                blood_bank_id,
                request_id
            )
        )

        connection.execute(
            """
            UPDATE blood_requests
            SET status = 'Completed'
            WHERE id = ?
            """,
            (request_id,)
        )

        connection.commit()

        flash(
            "Blood successfully delivered.",
            "success"
        )

    except Exception as error:

        connection.rollback()

        print(
            "MARK DELIVERED ERROR:",
            error
        )

        flash(
            "Unable to mark request as delivered.",
            "danger"
        )

    finally:

        connection.close()

    return redirect(
        url_for(
            "blood_bank_emergency_support",
            blood_bank_id=blood_bank_id
        )
    )
# ==========================================================
# INITIALIZE DATABASE
# ==========================================================


# ==========================================================
# DATABASE MIGRATION
# ==========================================================

def migrate_database():

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("PRAGMA table_info(donors)")
    columns = [row[1] for row in cursor.fetchall()]

    if "age" not in columns:
        cursor.execute("ALTER TABLE donors ADD COLUMN age INTEGER")

    if "weight" not in columns:
        cursor.execute("ALTER TABLE donors ADD COLUMN weight REAL")

    connection.commit()
    connection.close()

create_database()
migrate_database()
# ==========================================================
# APPROVE BLOOD BANK
# ==========================================================

@app.route(
    "/admin/approve-blood-bank/<int:blood_bank_id>",
    methods=["POST", "GET"]
)
def approve_blood_bank(blood_bank_id):

    connection = get_db_connection()

    try:

        blood_bank = connection.execute(
            """
            SELECT *
            FROM blood_banks
            WHERE id = ?
            """,
            (blood_bank_id,)
        ).fetchone()

        if blood_bank is None:

            flash(
                "Blood bank not found.",
                "error"
            )

            return redirect(
                url_for("admin_dashboard")
            )

        connection.execute(
            """
            UPDATE blood_banks
            SET verified = 1
            WHERE id = ?
            """,
            (blood_bank_id,)
        )

        connection.commit()

        flash(
            "Blood bank approved successfully.",
            "success"
        )

        return redirect(
            url_for("admin_dashboard")
        )

    except Exception as error:

        connection.rollback()

        print(
            "APPROVE BLOOD BANK ERROR:",
            error
        )

        flash(
            f"Unable to approve blood bank: {error}",
            "error"
        )

        return redirect(
            url_for("admin_dashboard")
        )

    finally:

        connection.close()
# ==========================================================
# ADMIN - REJECT BLOOD BANK
# ==========================================================

@app.route(
    "/admin/reject-blood-bank/<int:blood_bank_id>",
    methods=["POST", "GET"]
)
def reject_blood_bank(blood_bank_id):

    connection = get_db_connection()

    try:

        # --------------------------------------------------
        # CHECK BLOOD BANK
        # --------------------------------------------------

        blood_bank = connection.execute(
            """
            SELECT *
            FROM blood_banks
            WHERE id = ?
            """,
            (blood_bank_id,)
        ).fetchone()

        if blood_bank is None:

            return (
                "Blood bank not found.",
                404
            )


        # --------------------------------------------------
        # UPDATE STATUS
        # --------------------------------------------------

        connection.execute(
            """
            UPDATE blood_banks

            SET status = 'Rejected'

            WHERE id = ?
            """,
            (blood_bank_id,)
        )


        connection.commit()


        # --------------------------------------------------
        # RETURN TO ADMIN DASHBOARD
        # --------------------------------------------------

        return redirect(
            url_for("admin_dashboard")
        )


    except Exception as error:

        connection.rollback()

        print(
            "REJECT BLOOD BANK ERROR:",
            error
        )

        return (
            f"Error rejecting blood bank: {error}",
            500
        )


    finally:

        connection.close()
# ==========================================================
# RUN APPLICATION
# ==========================================================
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )



























