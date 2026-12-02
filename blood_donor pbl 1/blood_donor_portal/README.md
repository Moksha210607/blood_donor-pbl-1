# Blood Donor and Emergency Availability Portal

> **Engineering PBL Project** | Flask + SQLite + Gmail SMTP

A complete, full-stack web application for managing blood donors, donation requests, emergency blood requests, and blood stock — with automated Gmail email notifications.

---

## 🚀 Quick Start

### 1. Install Python Dependencies

```bash
cd "blood_donor_portal"
pip install -r requirements.txt
```

### 2. Configure Gmail SMTP (for email notifications)

Edit the `.env` file:

```env
SECRET_KEY=your_random_secret_key_here
GMAIL_USER=your_gmail@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
ADMIN_EMAIL=admin@bloodportal.com
```

**How to get Gmail App Password:**
1. Go to [myaccount.google.com](https://myaccount.google.com)
2. Enable **2-Step Verification** (Security tab)
3. Search for **"App Passwords"** in Google Account settings
4. Select App: **Mail**, Device: **Windows Computer**
5. Click **Generate** → Copy the 16-character password
6. Paste it in `.env` as `GMAIL_APP_PASSWORD`

> ⚠️ Never use your regular Gmail password. Always use an App Password.

### 3. Initialize the Database & Run

```bash
cd "blood_donor_portal"
python app.py
```

The app will:
- Create `database.db` automatically
- Seed the default admin account
- Seed all 8 blood groups with 0 stock
- Start on http://127.0.0.1:5000

---

## 🔐 Default Admin Credentials

| Field    | Value                     |
|----------|---------------------------|
| Email    | admin@bloodportal.com     |
| Password | Admin@123                 |

> Change these after first login by editing the database.

---

## 📁 Project Structure

```
blood_donor_portal/
├── app.py                  ← Main Flask application
├── database.db             ← SQLite database (auto-created)
├── requirements.txt        ← Python dependencies
├── .env                    ← Environment variables (DO NOT COMMIT)
├── templates/
│   ├── base.html           ← Base layout with navbar & footer
│   ├── index.html          ← Homepage with 3 main options
│   ├── admin_login.html    ← Admin login page
│   ├── admin_dashboard.html← Admin dashboard overview
│   ├── admin_requests.html ← All donation requests (approve/reject)
│   ├── admin_donors.html   ← Manage & search donors
│   ├── admin_blood_stock.html ← Blood stock management
│   ├── admin_emergency.html← Emergency requests management
│   ├── admin_notifications.html ← Email notification history
│   ├── donor_login.html    ← Donor login page
│   ├── donor_register.html ← New donor registration
│   ├── donor_dashboard.html← Donor dashboard (tabbed)
│   ├── donation_request.html← Submit donation request
│   ├── update_profile.html ← Update donor profile
│   ├── blood_availability.html ← Public blood stock view
│   ├── find_donors.html    ← Search donors by blood group/city
│   └── emergency_request.html ← Public emergency blood request
└── static/
    ├── css/style.css       ← Full healthcare theme CSS
    ├── js/script.js        ← Interactive JavaScript
    └── images/             ← Image assets directory
```

---

## 🌐 Application Pages & Routes

| Route | Description | Access |
|-------|-------------|--------|
| `/` | Homepage with 3 login options | Public |
| `/blood_availability` | Live blood stock display | Public |
| `/find_donors` | Search donors by group/city | Public |
| `/emergency_request` | Submit emergency blood request | Public |
| `/donor/register` | New donor registration | Public |
| `/donor/login` | Donor login | Public |
| `/donor/dashboard` | Donor dashboard | Donor only |
| `/donor/donation_request` | Submit donation request | Donor only |
| `/donor/update_profile` | Edit profile | Donor only |
| `/admin/login` | Admin login | Public |
| `/admin/dashboard` | Admin overview + pending requests | Admin only |
| `/admin/donors` | Manage & search donors | Admin only |
| `/admin/requests` | All requests with filter tabs | Admin only |
| `/admin/approve/<id>` | Approve + send approval email | Admin only |
| `/admin/reject/<id>` | Reject + send rejection email | Admin only |
| `/admin/blood_stock` | Update blood inventory | Admin only |
| `/admin/emergency_requests` | View & manage emergency requests | Admin only |
| `/admin/notifications` | Email notification history | Admin only |

---

## 🗄️ Database Schema

### Tables

| Table | Purpose |
|-------|---------|
| `admin` | Admin accounts |
| `donors` | Registered blood donors |
| `donation_requests` | Donor blood donation requests |
| `emergency_requests` | Emergency blood requests |
| `blood_stock` | Blood inventory (8 groups) |
| `notifications` | Email notification history |

### Key Fields
- Passwords: hashed with **Werkzeug PBKDF2** (never stored plain)
- All timestamps: stored as SQLite `TIMESTAMP`
- Foreign keys enforced with `PRAGMA foreign_keys = ON`

---

## ✉️ Email Notification System

### When emails are sent:
- ✅ **On Admin APPROVE**: Approval email → donor's registered email
- ❌ **On Admin REJECT**: Rejection email → donor's registered email
- ⚠️ **Low Stock Alert**: Alert email → admin email (when stock < 10 units)

### Email is NOT sent:
- When donor submits a request (only after admin decision)
- Duplicate notifications are prevented (status check before sending)

### If email delivery fails:
- Database status is still correctly updated
- Admin sees a warning message: `"Request APPROVED but email delivery failed: [error]"`
- Failure is logged in the `notifications` table with `status='FAILED'`

---

## 🔒 Security Features

| Feature | Implementation |
|---------|----------------|
| Password hashing | Werkzeug `generate_password_hash` / `check_password_hash` |
| Session management | Flask `session` with secret key |
| Route protection | `@admin_required` / `@donor_required` decorators |
| SQL injection prevention | Parameterized queries throughout |
| Credential security | `.env` file with `python-dotenv` |
| Approval authorization | Only admin can approve/reject (donor routes blocked) |
| Duplicate prevention | Status check before processing |

---

## ⚙️ Configuration Options

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | (required) | Flask session secret |
| `GMAIL_USER` | (required for email) | Gmail address |
| `GMAIL_APP_PASSWORD` | (required for email) | 16-char App Password |
| `ADMIN_EMAIL` | admin@bloodportal.com | For low-stock alerts |
| `LOW_STOCK_THRESHOLD` | 10 (in app.py) | Units below which alert fires |

---

## 🛠️ Troubleshooting

**App won't start:**
```bash
pip install flask werkzeug python-dotenv
```

**Email not sending:**
- Check `.env` has correct `GMAIL_USER` and `GMAIL_APP_PASSWORD`
- Ensure 2FA is enabled on Gmail
- Try generating a new App Password
- Check Gmail's "Less secure app access" is not blocking it

**Database errors:**
```bash
# Delete and recreate
del database.db
python app.py
```

**Port already in use:**
```bash
python app.py --port 5001
# or edit app.run(port=5001) in app.py
```

---

## 🎓 Project Information

- **Project Title**: Blood Donor and Emergency Availability Portal
- **Technology Stack**: Python Flask, SQLite, HTML/CSS/JavaScript, Gmail SMTP
- **Design Theme**: Healthcare Red (#c0392b), White, Light Grey
- **Type**: Engineering PBL (Project-Based Learning)

---

*Built with ❤️ to save lives through technology.*
