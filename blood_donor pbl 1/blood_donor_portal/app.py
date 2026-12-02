import os
import sqlite3
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from functools import wraps
from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash, jsonify)
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'blood_donor_portal_secret_2024')

DATABASE = os.path.join(os.path.dirname(__file__), 'database.db')

LOW_STOCK_THRESHOLD = 10  # units

# ---------------------------------------------------------------------------
# DATABASE HELPERS
# ---------------------------------------------------------------------------

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS admin (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS donors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        mobile TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        age INTEGER NOT NULL,
        gender TEXT NOT NULL,
        blood_group TEXT NOT NULL,
        state TEXT NOT NULL,
        district TEXT NOT NULL,
        city TEXT NOT NULL,
        address TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS donation_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        donor_id INTEGER NOT NULL,
        donor_name TEXT NOT NULL,
        donor_email TEXT NOT NULL,
        blood_group TEXT NOT NULL,
        donation_date TEXT NOT NULL,
        contact_number TEXT NOT NULL,
        location TEXT NOT NULL,
        additional_info TEXT,
        status TEXT NOT NULL DEFAULT 'PENDING',
        admin_note TEXT,
        submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        decided_at TIMESTAMP,
        email_sent INTEGER DEFAULT 0,
        FOREIGN KEY (donor_id) REFERENCES donors(id)
    );

    CREATE TABLE IF NOT EXISTS emergency_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_name TEXT NOT NULL,
        blood_group TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        hospital_name TEXT NOT NULL,
        city TEXT NOT NULL,
        contact_number TEXT NOT NULL,
        email TEXT NOT NULL,
        description TEXT,
        status TEXT NOT NULL DEFAULT 'PENDING',
        submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        decided_at TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS blood_stock (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        blood_group TEXT NOT NULL UNIQUE,
        quantity INTEGER NOT NULL DEFAULT 0,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipient_email TEXT NOT NULL,
        subject TEXT NOT NULL,
        message TEXT NOT NULL,
        sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT NOT NULL DEFAULT 'SENT',
        related_request_id INTEGER
    );
    """)

    # Seed default admin
    cur.execute("SELECT id FROM admin WHERE email=?", ('admin@bloodportal.com',))
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO admin (username, email, password_hash) VALUES (?,?,?)",
            ('admin', 'admin@bloodportal.com',
             generate_password_hash('Admin@123'))
        )

    # Seed blood stock
    blood_groups = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
    for bg in blood_groups:
        cur.execute(
            "INSERT OR IGNORE INTO blood_stock (blood_group, quantity) VALUES (?,?)",
            (bg, 0)
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# EMAIL HELPER
# ---------------------------------------------------------------------------

def send_email(to_email, subject, body):
    """Send email via Gmail SMTP. Returns (success: bool, error: str)."""
    gmail_user = os.environ.get('GMAIL_USER')
    gmail_pass = os.environ.get('GMAIL_APP_PASSWORD')

    if not gmail_user or not gmail_pass:
        return False, "Gmail credentials not configured in .env file."

    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = gmail_user
        msg['To'] = to_email
        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=15) as smtp:
            smtp.login(gmail_user, gmail_pass)
            smtp.sendmail(gmail_user, to_email, msg.as_string())
        return True, ""
    except Exception as e:
        return False, str(e)


# ---------------------------------------------------------------------------
# LOW-STOCK EMAIL ALERT
# ---------------------------------------------------------------------------

def check_and_alert_low_stock():
    conn = get_db()
    low = conn.execute(
        "SELECT blood_group, quantity FROM blood_stock WHERE quantity < ?",
        (LOW_STOCK_THRESHOLD,)
    ).fetchall()
    conn.close()

    if not low:
        return

    admin_email = os.environ.get('ADMIN_EMAIL', 'admin@bloodportal.com')
    groups_text = "\n".join(
        f"  {r['blood_group']}: {r['quantity']} units" for r in low
    )
    body = (
        f"LOW BLOOD STOCK ALERT\n\n"
        f"The following blood groups are running low (< {LOW_STOCK_THRESHOLD} units):\n\n"
        f"{groups_text}\n\n"
        f"Please arrange replenishment immediately.\n\n"
        f"Blood Donor and Emergency Availability Portal Team"
    )
    send_email(admin_email, "⚠️ Low Blood Stock Alert - Blood Donor Portal", body)


# ---------------------------------------------------------------------------
# DECORATORS
# ---------------------------------------------------------------------------

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Please log in as admin to access this page.', 'danger')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated


def donor_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'donor_id' not in session:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('donor_login'))
        return f(*args, **kwargs)
    return decorated


# ---------------------------------------------------------------------------
# PUBLIC ROUTES
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    conn = get_db()
    stock = conn.execute("SELECT * FROM blood_stock ORDER BY blood_group").fetchall()
    conn.close()
    return render_template('index.html', stock=stock)


@app.route('/blood_availability')
def blood_availability():
    conn = get_db()
    stock = conn.execute(
        "SELECT * FROM blood_stock ORDER BY blood_group"
    ).fetchall()
    conn.close()
    return render_template('blood_availability.html', stock=stock,
                           threshold=LOW_STOCK_THRESHOLD)


@app.route('/find_donors')
def find_donors():
    blood_group = request.args.get('blood_group', '')
    city = request.args.get('city', '')
    state = request.args.get('state', '')

    conn = get_db()
    query = """SELECT full_name, blood_group, city, state, district, mobile
               FROM donors WHERE 1=1"""
    params = []
    if blood_group:
        query += " AND blood_group=?"
        params.append(blood_group)
    if city:
        query += " AND LOWER(city) LIKE ?"
        params.append(f'%{city.lower()}%')
    if state:
        query += " AND LOWER(state) LIKE ?"
        params.append(f'%{state.lower()}%')
    query += " ORDER BY full_name"
    donors = conn.execute(query, params).fetchall()
    conn.close()
    return render_template('find_donors.html', donors=donors,
                           blood_group=blood_group, city=city, state=state)


@app.route('/emergency_request', methods=['GET', 'POST'])
def emergency_request():
    if request.method == 'POST':
        data = {
            'patient_name': request.form['patient_name'].strip(),
            'blood_group': request.form['blood_group'],
            'quantity': int(request.form['quantity']),
            'hospital_name': request.form['hospital_name'].strip(),
            'city': request.form['city'].strip(),
            'contact_number': request.form['contact_number'].strip(),
            'email': request.form['email'].strip(),
            'description': request.form.get('description', '').strip(),
        }
        conn = get_db()
        conn.execute("""
            INSERT INTO emergency_requests
            (patient_name, blood_group, quantity, hospital_name, city,
             contact_number, email, description)
            VALUES (:patient_name,:blood_group,:quantity,:hospital_name,
                    :city,:contact_number,:email,:description)
        """, data)
        conn.commit()
        conn.close()
        flash('Emergency blood request submitted successfully! Admin will contact you shortly.', 'success')
        return redirect(url_for('emergency_request'))
    return render_template('emergency_request.html')


# ---------------------------------------------------------------------------
# ADMIN AUTH
# ---------------------------------------------------------------------------

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if 'admin_id' in session:
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password']

        conn = get_db()
        admin = conn.execute(
            "SELECT * FROM admin WHERE email=?", (email,)
        ).fetchone()
        conn.close()

        if admin and check_password_hash(admin['password_hash'], password):
            session['admin_id'] = admin['id']
            session['admin_email'] = admin['email']
            session['admin_username'] = admin['username']
            flash('Welcome back, Admin!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'danger')

    return render_template('admin_login.html')


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    session.pop('admin_email', None)
    session.pop('admin_username', None)
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))


# ---------------------------------------------------------------------------
# ADMIN DASHBOARD
# ---------------------------------------------------------------------------

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    conn = get_db()

    stats = {
        'total_donors': conn.execute("SELECT COUNT(*) FROM donors").fetchone()[0],
        'pending_requests': conn.execute(
            "SELECT COUNT(*) FROM donation_requests WHERE status='PENDING'"
        ).fetchone()[0],
        'approved_requests': conn.execute(
            "SELECT COUNT(*) FROM donation_requests WHERE status='APPROVED'"
        ).fetchone()[0],
        'rejected_requests': conn.execute(
            "SELECT COUNT(*) FROM donation_requests WHERE status='REJECTED'"
        ).fetchone()[0],
        'emergency_requests': conn.execute(
            "SELECT COUNT(*) FROM emergency_requests WHERE status='PENDING'"
        ).fetchone()[0],
    }

    pending = conn.execute("""
        SELECT dr.*, d.mobile FROM donation_requests dr
        JOIN donors d ON dr.donor_id = d.id
        WHERE dr.status='PENDING' ORDER BY dr.submitted_at DESC
    """).fetchall()

    stock = conn.execute("SELECT * FROM blood_stock ORDER BY blood_group").fetchall()
    low_stock = [s for s in stock if s['quantity'] < LOW_STOCK_THRESHOLD]
    emergency = conn.execute(
        "SELECT * FROM emergency_requests ORDER BY submitted_at DESC LIMIT 10"
    ).fetchall()

    conn.close()
    return render_template('admin_dashboard.html', stats=stats,
                           pending=pending, stock=stock, low_stock=low_stock,
                           emergency=emergency, threshold=LOW_STOCK_THRESHOLD)


@app.route('/admin/donors')
@admin_required
def admin_donors():
    name = request.args.get('name', '')
    blood_group = request.args.get('blood_group', '')
    city = request.args.get('city', '')

    conn = get_db()
    query = "SELECT * FROM donors WHERE 1=1"
    params = []
    if name:
        query += " AND LOWER(full_name) LIKE ?"
        params.append(f'%{name.lower()}%')
    if blood_group:
        query += " AND blood_group=?"
        params.append(blood_group)
    if city:
        query += " AND LOWER(city) LIKE ?"
        params.append(f'%{city.lower()}%')
    query += " ORDER BY created_at DESC"
    donors = conn.execute(query, params).fetchall()
    conn.close()
    return render_template('admin_donors.html', donors=donors,
                           name=name, blood_group=blood_group, city=city)


@app.route('/admin/requests')
@admin_required
def admin_requests():
    status_filter = request.args.get('status', 'ALL')
    conn = get_db()
    if status_filter == 'ALL':
        requests_list = conn.execute(
            "SELECT * FROM donation_requests ORDER BY submitted_at DESC"
        ).fetchall()
    else:
        requests_list = conn.execute(
            "SELECT * FROM donation_requests WHERE status=? ORDER BY submitted_at DESC",
            (status_filter,)
        ).fetchall()
    conn.close()
    return render_template('admin_requests.html',
                           requests_list=requests_list,
                           status_filter=status_filter)


@app.route('/admin/approve/<int:req_id>', methods=['POST'])
@admin_required
def approve_request(req_id):
    conn = get_db()
    req = conn.execute(
        "SELECT * FROM donation_requests WHERE id=?", (req_id,)
    ).fetchone()

    if not req:
        conn.close()
        flash('Request not found.', 'danger')
        return redirect(url_for('admin_requests'))

    if req['status'] != 'PENDING':
        conn.close()
        flash('This request has already been processed.', 'warning')
        return redirect(url_for('admin_requests'))

    # Update status
    conn.execute("""
        UPDATE donation_requests
        SET status='APPROVED', decided_at=CURRENT_TIMESTAMP
        WHERE id=?
    """, (req_id,))
    conn.commit()

    # Send email
    subject = "Blood Donation Request Approved - Blood Donor Portal"
    body = f"""Dear {req['donor_name']},

Congratulations!

Your blood donation request has been APPROVED by the administrator of the Blood Donor and Emergency Availability Portal.

Thank you for your willingness to donate blood and save lives.

Your contribution can make a difference in someone's life.

Please coordinate with the authorized blood bank or hospital before donating.

Thank you for being a lifesaver!

Regards,
Blood Donor and Emergency Availability Portal Team."""

    success, error = send_email(req['donor_email'], subject, body)

    if success:
        conn.execute("""
            UPDATE donation_requests SET email_sent=1 WHERE id=?
        """, (req_id,))
        conn.execute("""
            INSERT INTO notifications (recipient_email, subject, message, status, related_request_id)
            VALUES (?,?,?,?,?)
        """, (req['donor_email'], subject, body, 'SENT', req_id))
        conn.commit()
        flash(f'Request APPROVED and notification email sent to {req["donor_email"]}.', 'success')
    else:
        conn.execute("""
            INSERT INTO notifications (recipient_email, subject, message, status, related_request_id)
            VALUES (?,?,?,?,?)
        """, (req['donor_email'], subject, body, 'FAILED', req_id))
        conn.commit()
        flash(f'Request APPROVED but email delivery failed: {error}', 'warning')

    conn.close()
    return redirect(url_for('admin_requests'))


@app.route('/admin/reject/<int:req_id>', methods=['POST'])
@admin_required
def reject_request(req_id):
    conn = get_db()
    req = conn.execute(
        "SELECT * FROM donation_requests WHERE id=?", (req_id,)
    ).fetchone()

    if not req:
        conn.close()
        flash('Request not found.', 'danger')
        return redirect(url_for('admin_requests'))

    if req['status'] != 'PENDING':
        conn.close()
        flash('This request has already been processed.', 'warning')
        return redirect(url_for('admin_requests'))

    admin_note = request.form.get('admin_note', '').strip()

    conn.execute("""
        UPDATE donation_requests
        SET status='REJECTED', decided_at=CURRENT_TIMESTAMP, admin_note=?
        WHERE id=?
    """, (admin_note, req_id))
    conn.commit()

    subject = "Blood Donation Request Update"
    body = f"""Dear {req['donor_name']},

Thank you for registering as a blood donor.

We regret to inform you that your blood donation request has not been approved at this time.

Please log in to your donor dashboard to check the status or contact the administrator for further information.

Thank you for your interest in saving lives.

Regards,
Blood Donor and Emergency Availability Portal Team."""

    success, error = send_email(req['donor_email'], subject, body)

    if success:
        conn.execute("UPDATE donation_requests SET email_sent=1 WHERE id=?", (req_id,))
        conn.execute("""
            INSERT INTO notifications (recipient_email, subject, message, status, related_request_id)
            VALUES (?,?,?,?,?)
        """, (req['donor_email'], subject, body, 'SENT', req_id))
        conn.commit()
        flash(f'Request REJECTED and notification email sent to {req["donor_email"]}.', 'success')
    else:
        conn.execute("""
            INSERT INTO notifications (recipient_email, subject, message, status, related_request_id)
            VALUES (?,?,?,?,?)
        """, (req['donor_email'], subject, body, 'FAILED', req_id))
        conn.commit()
        flash(f'Request REJECTED but email delivery failed: {error}', 'warning')

    conn.close()
    return redirect(url_for('admin_requests'))


@app.route('/admin/blood_stock', methods=['GET', 'POST'])
@admin_required
def admin_blood_stock():
    conn = get_db()
    if request.method == 'POST':
        blood_group = request.form['blood_group']
        quantity = int(request.form['quantity'])
        conn.execute("""
            UPDATE blood_stock SET quantity=?, updated_at=CURRENT_TIMESTAMP
            WHERE blood_group=?
        """, (quantity, blood_group))
        conn.commit()
        flash(f'Blood stock for {blood_group} updated to {quantity} units.', 'success')
        # Check low stock and email alert
        check_and_alert_low_stock()

    stock = conn.execute("SELECT * FROM blood_stock ORDER BY blood_group").fetchall()
    low_stock = [s for s in stock if s['quantity'] < LOW_STOCK_THRESHOLD]
    conn.close()
    return render_template('admin_blood_stock.html', stock=stock,
                           low_stock=low_stock, threshold=LOW_STOCK_THRESHOLD)


@app.route('/admin/emergency_requests')
@admin_required
def admin_emergency():
    conn = get_db()
    emergencies = conn.execute(
        "SELECT * FROM emergency_requests ORDER BY submitted_at DESC"
    ).fetchall()
    conn.close()
    return render_template('admin_emergency.html', emergencies=emergencies)


@app.route('/admin/emergency/approve/<int:req_id>', methods=['POST'])
@admin_required
def approve_emergency(req_id):
    conn = get_db()
    conn.execute("""
        UPDATE emergency_requests SET status='APPROVED', decided_at=CURRENT_TIMESTAMP
        WHERE id=?
    """, (req_id,))
    conn.commit()
    conn.close()
    flash('Emergency request approved.', 'success')
    return redirect(url_for('admin_emergency'))


@app.route('/admin/emergency/reject/<int:req_id>', methods=['POST'])
@admin_required
def reject_emergency(req_id):
    conn = get_db()
    conn.execute("""
        UPDATE emergency_requests SET status='REJECTED', decided_at=CURRENT_TIMESTAMP
        WHERE id=?
    """, (req_id,))
    conn.commit()
    conn.close()
    flash('Emergency request rejected.', 'success')
    return redirect(url_for('admin_emergency'))


@app.route('/admin/notifications')
@admin_required
def admin_notifications():
    conn = get_db()
    notifications = conn.execute(
        "SELECT * FROM notifications ORDER BY sent_at DESC"
    ).fetchall()
    conn.close()
    return render_template('admin_notifications.html', notifications=notifications)


# ---------------------------------------------------------------------------
# DONOR AUTH
# ---------------------------------------------------------------------------

@app.route('/donor/register', methods=['GET', 'POST'])
def donor_register():
    if request.method == 'POST':
        full_name = request.form['full_name'].strip()
        email = request.form['email'].strip().lower()
        mobile = request.form['mobile'].strip()
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        age = request.form['age']
        gender = request.form['gender']
        blood_group = request.form['blood_group']
        state = request.form['state'].strip()
        district = request.form['district'].strip()
        city = request.form['city'].strip()
        address = request.form['address'].strip()

        # Validation
        errors = []
        if not full_name:
            errors.append('Full name is required.')
        if not email or '@' not in email:
            errors.append('Valid email is required.')
        if not mobile or len(mobile) < 10:
            errors.append('Valid mobile number is required.')
        if len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if password != confirm_password:
            errors.append('Passwords do not match.')
        if not age or int(age) < 18 or int(age) > 65:
            errors.append('Age must be between 18 and 65.')
        if not blood_group:
            errors.append('Blood group is required.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('donor_register.html',
                                   form_data=request.form)

        conn = get_db()
        existing = conn.execute(
            "SELECT id FROM donors WHERE email=?", (email,)
        ).fetchone()
        if existing:
            conn.close()
            flash('An account with this email already exists. Please log in.', 'danger')
            return render_template('donor_register.html', form_data=request.form)

        conn.execute("""
            INSERT INTO donors
            (full_name, email, mobile, password_hash, age, gender,
             blood_group, state, district, city, address)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (full_name, email, mobile, generate_password_hash(password),
              int(age), gender, blood_group, state, district, city, address))
        conn.commit()
        conn.close()

        flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('donor_login'))

    return render_template('donor_register.html', form_data={})


@app.route('/donor/login', methods=['GET', 'POST'])
def donor_login():
    if 'donor_id' in session:
        return redirect(url_for('donor_dashboard'))

    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']

        conn = get_db()
        donor = conn.execute(
            "SELECT * FROM donors WHERE email=?", (email,)
        ).fetchone()
        conn.close()

        if donor and check_password_hash(donor['password_hash'], password):
            session['donor_id'] = donor['id']
            session['donor_name'] = donor['full_name']
            session['donor_email'] = donor['email']
            flash(f'Welcome back, {donor["full_name"]}!', 'success')
            return redirect(url_for('donor_dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('donor_login.html')


@app.route('/donor/logout')
def donor_logout():
    session.pop('donor_id', None)
    session.pop('donor_name', None)
    session.pop('donor_email', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ---------------------------------------------------------------------------
# DONOR DASHBOARD
# ---------------------------------------------------------------------------

@app.route('/donor/dashboard')
@donor_required
def donor_dashboard():
    conn = get_db()
    donor = conn.execute(
        "SELECT * FROM donors WHERE id=?", (session['donor_id'],)
    ).fetchone()
    requests_list = conn.execute("""
        SELECT * FROM donation_requests WHERE donor_id=?
        ORDER BY submitted_at DESC
    """, (session['donor_id'],)).fetchall()
    stock = conn.execute("SELECT * FROM blood_stock ORDER BY blood_group").fetchall()
    notifications = conn.execute("""
        SELECT * FROM notifications WHERE recipient_email=?
        ORDER BY sent_at DESC LIMIT 10
    """, (session['donor_email'],)).fetchall()
    conn.close()
    return render_template('donor_dashboard.html', donor=donor,
                           requests_list=requests_list, stock=stock,
                           notifications=notifications)


@app.route('/donor/update_profile', methods=['GET', 'POST'])
@donor_required
def update_profile():
    conn = get_db()
    donor = conn.execute(
        "SELECT * FROM donors WHERE id=?", (session['donor_id'],)
    ).fetchone()

    if request.method == 'POST':
        mobile = request.form['mobile'].strip()
        age = request.form['age']
        state = request.form['state'].strip()
        district = request.form['district'].strip()
        city = request.form['city'].strip()
        address = request.form['address'].strip()

        conn.execute("""
            UPDATE donors SET mobile=?, age=?, state=?, district=?, city=?, address=?
            WHERE id=?
        """, (mobile, int(age), state, district, city, address,
              session['donor_id']))
        conn.commit()
        conn.close()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('donor_dashboard'))

    conn.close()
    return render_template('update_profile.html', donor=donor)


@app.route('/donor/donation_request', methods=['GET', 'POST'])
@donor_required
def donation_request():
    conn = get_db()
    donor = conn.execute(
        "SELECT * FROM donors WHERE id=?", (session['donor_id'],)
    ).fetchone()

    if request.method == 'POST':
        blood_group = request.form['blood_group']
        donation_date = request.form['donation_date']
        contact_number = request.form['contact_number'].strip()
        location = request.form['location'].strip()
        additional_info = request.form.get('additional_info', '').strip()

        conn.execute("""
            INSERT INTO donation_requests
            (donor_id, donor_name, donor_email, blood_group, donation_date,
             contact_number, location, additional_info)
            VALUES (?,?,?,?,?,?,?,?)
        """, (session['donor_id'], donor['full_name'], donor['email'],
              blood_group, donation_date, contact_number, location, additional_info))
        conn.commit()
        conn.close()
        flash('Your donation request has been submitted successfully. Waiting for admin approval.', 'success')
        return redirect(url_for('donor_dashboard'))

    conn.close()
    return render_template('donation_request.html', donor=donor)


if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
