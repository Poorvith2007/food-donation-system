import os
import time
import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")


# ---------- DB connection ----------
def get_db():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", 3307)),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "food_donation"),
    )


def wait_for_db(retries=10, delay=3):
    """Retry DB connection (useful in Docker where MySQL may start slower)."""
    for i in range(retries):
        try:
            conn = get_db()
            conn.close()
            print("✅ Database connected")
            return
        except mysql.connector.Error as e:
            print(f"⏳ Waiting for DB ({i+1}/{retries}): {e}")
            time.sleep(delay)
    raise RuntimeError("❌ Could not connect to database")


# ---------- Routes ----------
@app.route("/")
def index():
    return render_template("index.html")


# --- Donor registration ---
@app.route("/donor/register", methods=["GET", "POST"])
def donor_register():
    if request.method == "POST":
        data = (
            request.form["name"],
            request.form["email"],
            request.form["phone"],
            request.form["address"],
        )
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO donors (name, email, phone, address) VALUES (%s,%s,%s,%s)",
                data,
            )
            conn.commit()
            flash("Donor registered successfully!", "success")
        except mysql.connector.Error as e:
            flash(f"Error: {e}", "danger")
        finally:
            cur.close()
            conn.close()
        return redirect(url_for("donor_register"))
    return render_template("donor_register.html")


# --- Add donation ---
@app.route("/donation/add", methods=["GET", "POST"])
def add_donation():
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    if request.method == "POST":
        donor_id = request.form["donor_id"]
        food_type = request.form["food_type"]
        quantity = request.form["quantity"]
        pickup_address = request.form["pickup_address"]
        expiry_time = request.form["expiry_time"]
        try:
            cur.execute(
                """INSERT INTO donations
                   (donor_id, food_type, quantity, pickup_address, expiry_time)
                   VALUES (%s,%s,%s,%s,%s)""",
                (donor_id, food_type, quantity, pickup_address, expiry_time),
            )
            conn.commit()
            flash("Donation added successfully!", "success")
        except mysql.connector.Error as e:
            flash(f"Error: {e}", "danger")
        cur.close()
        conn.close()
        return redirect(url_for("add_donation"))

    cur.execute("SELECT id, name FROM donors ORDER BY id DESC")
    donors = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("add_donation.html", donors=donors)


# --- Recipient view ---
@app.route("/recipient")
def recipient_view():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        """SELECT d.id, d.food_type, d.quantity, d.pickup_address,
                  d.expiry_time, dn.name AS donor_name
           FROM donations d
           JOIN donors dn ON d.donor_id = dn.id
           WHERE d.status = 'available'
           ORDER BY d.expiry_time ASC"""
    )
    donations = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("recipient_view.html", donations=donations)


# --- Request a donation ---
@app.route("/request/<int:donation_id>", methods=["POST"])
def request_donation(donation_id):
    recipient_id = request.form["recipient_id"]
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO requests (donation_id, recipient_id) VALUES (%s,%s)",
            (donation_id, recipient_id),
        )
        cur.execute(
            "UPDATE donations SET status='requested' WHERE id=%s", (donation_id,)
        )
        conn.commit()
        flash("Request submitted!", "success")
    except mysql.connector.Error as e:
        flash(f"Error: {e}", "danger")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("recipient_view"))


# --- Admin dashboard ---
@app.route("/admin")
def admin_dashboard():
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        """SELECT d.id, d.food_type, d.quantity, d.status,
                  dn.name AS donor_name, r.name AS recipient_name
           FROM donations d
           JOIN donors dn ON d.donor_id = dn.id
           LEFT JOIN requests rq ON rq.donation_id = d.id
           LEFT JOIN recipients r ON rq.recipient_id = r.id
           ORDER BY d.id DESC"""
    )
    donations = cur.fetchall()

    cur.execute(
        """SELECT rq.id, r.name AS recipient_name, d.food_type, rq.status
           FROM requests rq
           JOIN recipients r ON rq.recipient_id = r.id
           JOIN donations d ON rq.donation_id = d.id
           ORDER BY rq.id DESC"""
    )
    requests_list = cur.fetchall()

    cur.close()
    conn.close()
    return render_template(
        "admin_dashboard.html", donations=donations, requests=requests_list
    )


@app.route("/admin/approve/<int:request_id>", methods=["POST"])
def approve_request(request_id):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE requests SET status='approved' WHERE id=%s", (request_id,)
        )
        cur.execute(
            """UPDATE donations d JOIN requests r
               ON d.id = r.donation_id
               SET d.status='distributed'
               WHERE r.id=%s""",
            (request_id,),
        )
        conn.commit()
        flash("Request approved & donation marked distributed.", "success")
    except mysql.connector.Error as e:
        flash(f"Error: {e}", "danger")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("admin_dashboard"))


# --- Health check (used by Docker / CI) ---
@app.route("/health")
def health():
    return {"status": "ok"}, 200


if __name__ == "__main__":
    wait_for_db()
    app.run(host="0.0.0.0", port=5000, debug=True)