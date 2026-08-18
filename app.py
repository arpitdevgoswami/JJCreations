# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

"""
JJ Creation - Wedding & Event Photography
Flask Backend
  - POST /api/enquiry   → submit contact form
  - GET  /admin          → admin dashboard (all enquiries)
  - GET  /admin/export   → download enquiries as CSV
  - PATCH/DELETE /admin/enquiry/<id>  → update status / delete
"""

import os
import csv
import io
import smtplib
import sqlite3
import secrets
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from functools import wraps

from flask import (
    Flask, request, jsonify, render_template_string,
    redirect, url_for, session, send_file, flash, g
)
from flask_cors import CORS
from dotenv import load_dotenv
from werkzeug.security import check_password_hash

# ── App Config ────────────────────────────────────────────────────────────────
# Load environment variables from .env (if present)
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))
CORS(app, resources={r"/api/*": {"origins": "*"}})

DB_PATH       = os.path.join(os.path.dirname(__file__), "jjcreation.db")
ADMIN_USER    = os.environ.get("ADMIN_USER", "jjadmin")
# Support a hashed admin password via ADMIN_PASS_HASH. If not set, fall back to
# legacy ADMIN_PASS for backward compatibility (but set a hash in production).
ADMIN_PASS    = os.environ.get("ADMIN_PASS", "jjcreation2026")
ADMIN_PASS_HASH = os.environ.get("ADMIN_PASS_HASH")

# Email settings (fill in or set via env)
SMTP_HOST     = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT     = int(os.environ.get("SMTP_PORT", 587))
SMTP_USER     = os.environ.get("SMTP_USER", "workforjjcreations@gmail.com")
SMTP_PASS     = os.environ.get("SMTP_PASS", "")          # App password (do not hardcode)
NOTIFY_EMAIL  = os.environ.get("NOTIFY_EMAIL", "workforjjcreations@gmail.com")


# ── Database ──────────────────────────────────────────────────────────────────
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create tables on first run."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS enquiries (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                phone       TEXT    NOT NULL,
                email       TEXT    NOT NULL,
                event_type  TEXT    NOT NULL,
                event_date  TEXT,
                message     TEXT,
                status      TEXT    DEFAULT 'New',
                created_at  TEXT    DEFAULT (datetime('now','localtime'))
            )
        """)
        conn.commit()


# ── Email Helper ──────────────────────────────────────────────────────────────
def send_notification(data: dict):
    """Send an email notification to the studio when a new enquiry arrives."""
    if not SMTP_PASS:
        app.logger.warning("SMTP_PASS not set — skipping email notification.")
        return

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"✦ New Enquiry — {data['name']} ({data['event_type']})"
        msg["From"]    = SMTP_USER
        msg["To"]      = NOTIFY_EMAIL

        html = f"""
        <body style="font-family:Arial,sans-serif;background:#0d0b09;color:#e8e0d5;padding:32px;">
          <h2 style="color:#c4a96a;border-bottom:1px solid #7a6440;padding-bottom:12px;">
            New Booking Enquiry — JJ Creation
          </h2>
          <table style="width:100%;border-collapse:collapse;margin-top:20px;">
            <tr><td style="padding:10px 0;color:#8a7e72;width:140px;">Name</td>
                <td style="padding:10px 0;font-weight:bold;">{data['name']}</td></tr>
            <tr><td style="padding:10px 0;color:#8a7e72;">Phone</td>
                <td style="padding:10px 0;">{data['phone']}</td></tr>
            <tr><td style="padding:10px 0;color:#8a7e72;">Email</td>
                <td style="padding:10px 0;">{data['email']}</td></tr>
            <tr><td style="padding:10px 0;color:#8a7e72;">Event Type</td>
                <td style="padding:10px 0;">{data['event_type']}</td></tr>
            <tr><td style="padding:10px 0;color:#8a7e72;">Event Date</td>
                <td style="padding:10px 0;">{data.get('event_date') or 'Not specified'}</td></tr>
            <tr><td style="padding:10px 0;color:#8a7e72;vertical-align:top;">Message</td>
                <td style="padding:10px 0;line-height:1.6;">{data.get('message') or '—'}</td></tr>
          </table>
          <p style="margin-top:28px;color:#5a5248;font-size:0.82rem;">
            Received: {datetime.now().strftime('%d %b %Y, %I:%M %p')} —
            <a href="http://localhost:5000/admin" style="color:#c4a96a;">View in Admin →</a>
          </p>
        </body>"""

        msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, NOTIFY_EMAIL, msg.as_string())

        app.logger.info("Notification email sent.")
    except Exception as exc:
        app.logger.error(f"Email failed: {exc}")


def send_confirmation(data: dict):
    """Send an auto-reply confirmation to the client."""
    if not SMTP_PASS or not data.get("email"):
        return
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "✦ We've Received Your Enquiry — JJ Creation"
        msg["From"]    = SMTP_USER
        msg["To"]      = data["email"]

        html = f"""
        <body style="font-family:Arial,sans-serif;background:#0d0b09;color:#e8e0d5;padding:32px;">
          <h2 style="color:#c4a96a;">Thank you, {data['name'].split()[0]}!</h2>
          <p style="line-height:1.7;color:#8a7e72;">
            We've received your enquiry for <strong style="color:#e8d5a3;">{data['event_type']}</strong>
            and will get back to you within 24 hours.
          </p>
          <p style="line-height:1.7;color:#8a7e72;">
            In the meantime, feel free to explore our work on
            <a href="https://www.instagram.com/j.jcreations._" style="color:#c4a96a;">Instagram</a> or
            <a href="https://youtube.com/@j.jcreations-2005" style="color:#c4a96a;">YouTube</a>.
          </p>
          <p style="margin-top:28px;font-style:italic;color:#c4a96a;">— The JJ Creation Team</p>
          <p style="color:#3a3530;font-size:0.75rem;margin-top:32px;">
            +91 8249439576 &nbsp;|&nbsp; workforjjcreation@gmail.com
          </p>
        </body>"""

        msg.attach(MIMEText(html, "html"))
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, data["email"], msg.as_string())
    except Exception as exc:
        app.logger.error(f"Confirmation email failed: {exc}")


# ── API Routes ────────────────────────────────────────────────────────────────
@app.route("/api/enquiry", methods=["POST"])
def submit_enquiry():
    """Accepts JSON or form-data. Returns JSON."""
    if request.is_json:
        d = request.get_json(force=True) or {}
    else:
        d = request.form.to_dict()

    # Validation
    errors = {}
    name  = (d.get("name") or "").strip()
    phone = (d.get("phone") or "").strip()
    email = (d.get("email") or "").strip()
    etype = (d.get("event_type") or "").strip()
    edate = (d.get("event_date") or "").strip()
    msg   = (d.get("message") or "").strip()

    if not name:  errors["name"]  = "Name is required."
    if not phone: errors["phone"] = "Phone is required."
    if not email: errors["email"] = "Email is required."
    if not etype: errors["event_type"] = "Event type is required."

    if errors:
        return jsonify({"success": False, "errors": errors}), 422

    # Save to DB
    db = get_db()
    cur = db.execute(
        """INSERT INTO enquiries (name, phone, email, event_type, event_date, message)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (name, phone, email, etype, edate or None, msg or None)
    )
    db.commit()
    enquiry_id = cur.lastrowid

    # Fire-and-forget emails
    data = {"name": name, "phone": phone, "email": email,
            "event_type": etype, "event_date": edate, "message": msg}
    try:
        send_notification(data)
        send_confirmation(data)
    except Exception:
        pass

    return jsonify({
        "success": True,
        "message": "Enquiry received. We'll be in touch within 24 hours!",
        "id": enquiry_id
    }), 201


@app.route("/api/enquiry", methods=["GET"])
def list_enquiries_api():
    """JSON list — protected by simple token in header."""
    token = request.headers.get("X-Admin-Token", "")
    if token != ADMIN_PASS:
        return jsonify({"error": "Unauthorized"}), 401
    rows = get_db().execute(
        "SELECT * FROM enquiries ORDER BY id DESC"
    ).fetchall()
    return jsonify([dict(r) for r in rows])


# ── Admin Auth ────────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
    username = request.form.get("username")
    password = request.form.get("password")
    if username == ADMIN_USER:
      # Prefer hashed password if provided
      if ADMIN_PASS_HASH:
        if check_password_hash(ADMIN_PASS_HASH, password):
          session["admin_logged_in"] = True
          return redirect(url_for("admin_dashboard"))
      else:
        # Fallback to legacy plaintext comparison (not recommended)
        if password == ADMIN_PASS:
          session["admin_logged_in"] = True
          return redirect(url_for("admin_dashboard"))
        error = "Invalid credentials."
    return render_template_string(LOGIN_HTML, error=error)


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


# ── Admin Dashboard ───────────────────────────────────────────────────────────
@app.route("/admin")
@login_required
def admin_dashboard():
    db = get_db()
    status_filter = request.args.get("status", "")
    search        = request.args.get("q", "").strip()

    query  = "SELECT * FROM enquiries WHERE 1=1"
    params = []
    if status_filter:
        query += " AND status = ?"; params.append(status_filter)
    if search:
        query += " AND (name LIKE ? OR email LIKE ? OR phone LIKE ?)"
        params += [f"%{search}%", f"%{search}%", f"%{search}%"]
    query += " ORDER BY id DESC"

    rows   = db.execute(query, params).fetchall()
    counts = {r["status"]: r["cnt"] for r in db.execute(
        "SELECT status, COUNT(*) cnt FROM enquiries GROUP BY status"
    ).fetchall()}
    total  = db.execute("SELECT COUNT(*) FROM enquiries").fetchone()[0]

    return render_template_string(
        ADMIN_HTML,
        rows=rows, counts=counts, total=total,
        status_filter=status_filter, search=search
    )


@app.route("/admin/enquiry/<int:eid>/status", methods=["POST"])
@login_required
def update_status(eid):
    new_status = request.form.get("status", "New")
    get_db().execute("UPDATE enquiries SET status=? WHERE id=?", (new_status, eid))
    get_db().commit()
    flash(f"Status updated to '{new_status}'.", "success")
    return redirect(request.referrer or url_for("admin_dashboard"))


@app.route("/admin/enquiry/<int:eid>/delete", methods=["POST"])
@login_required
def delete_enquiry(eid):
    get_db().execute("DELETE FROM enquiries WHERE id=?", (eid,))
    get_db().commit()
    flash("Enquiry deleted.", "info")
    return redirect(request.referrer or url_for("admin_dashboard"))


@app.route("/admin/export")
@login_required
def export_csv():
    rows = get_db().execute(
        "SELECT id,name,phone,email,event_type,event_date,message,status,created_at "
        "FROM enquiries ORDER BY id DESC"
    ).fetchall()
    buf = io.StringIO()
    w   = csv.writer(buf)
    w.writerow(["ID", "Name", "Phone", "Email", "Event Type",
                "Event Date", "Message", "Status", "Received At"])
    for r in rows:
        w.writerow(list(r))
    buf.seek(0)
    return send_file(
        io.BytesIO(buf.getvalue().encode()),
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"jjcreation_enquiries_{datetime.now().strftime('%Y%m%d')}.csv"
    )


# ── Serve the frontend ────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_file(os.path.join(os.path.dirname(__file__), "index.html"))

@app.route("/<path:filename>")
def static_files(filename):
    return send_file(os.path.join(os.path.dirname(__file__), filename))


# ── HTML Templates (inline) ───────────────────────────────────────────────────
LOGIN_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>Admin Login — JJ Creation</title>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@300;400&family=Jost:wght@300;400;500&display=swap" rel="stylesheet"/>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{min-height:100vh;background:#0d0b09;display:flex;align-items:center;justify-content:center;font-family:'Jost',sans-serif;}
.card{background:#1a1612;border:1px solid rgba(196,169,106,0.15);padding:52px 48px;width:100%;max-width:400px;}
.logo{font-family:'Cormorant Garamond',serif;font-size:1.8rem;font-weight:300;color:#e8d5a3;letter-spacing:0.12em;text-align:center;margin-bottom:8px;}
.sub{text-align:center;font-size:0.7rem;letter-spacing:0.22em;text-transform:uppercase;color:#7a6440;margin-bottom:40px;}
label{display:block;font-size:0.68rem;letter-spacing:0.2em;text-transform:uppercase;color:#5a5248;margin-bottom:6px;}
input{width:100%;background:#221c16;border:1px solid rgba(196,169,106,0.12);padding:13px 16px;font-family:'Jost',sans-serif;font-size:0.88rem;color:#e8e0d5;outline:none;margin-bottom:16px;transition:border-color .3s;}
input:focus{border-color:#c4a96a;}
.btn{width:100%;padding:14px;background:#c4a96a;color:#0d0b09;font-family:'Jost',sans-serif;font-size:0.72rem;letter-spacing:0.2em;text-transform:uppercase;font-weight:500;border:none;cursor:pointer;margin-top:8px;transition:background .3s;}
.btn:hover{background:#e8d5a3;}
.error{background:rgba(196,90,90,0.12);border:1px solid rgba(196,90,90,0.3);color:#e8a0a0;padding:12px 16px;font-size:0.82rem;margin-bottom:20px;text-align:center;}
</style>
</head>
<body>
<div class="card">
  <div class="logo">JJ Creation</div>
  <div class="sub">Admin Portal</div>
  {% if error %}<div class="error">{{ error }}</div>{% endif %}
  <form method="post">
    <label>Username</label>
    <input type="text" name="username" required autofocus/>
    <label>Password</label>
    <input type="password" name="password" required/>
    <button class="btn" type="submit">Sign In</button>
  </form>
</div>
</body>
</html>"""

ADMIN_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1.0"/>
<title>Admin — JJ Creation</title>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@300;400&family=Jost:wght@300;400;500&display=swap" rel="stylesheet"/>
<style>
*{box-sizing:border-box;margin:0;padding:0}
:root{--bg:#0d0b09;--card:#1a1612;--warn:#221c16;--gold:#c4a96a;--gold-l:#e8d5a3;--muted:#8a7e72;--dim:#5a5248;--text:#e8e0d5;--sage:#6a8a6c;}
body{background:var(--bg);color:var(--text);font-family:'Jost',sans-serif;font-weight:300;min-height:100vh;}
/* Sidebar */
.sidebar{position:fixed;top:0;left:0;bottom:0;width:220px;background:var(--card);border-right:1px solid rgba(196,169,106,0.1);padding:32px 24px;display:flex;flex-direction:column;gap:0;}
.s-logo{font-family:'Cormorant Garamond',serif;font-size:1.4rem;font-weight:300;color:var(--gold-l);letter-spacing:0.1em;padding-bottom:28px;border-bottom:1px solid rgba(196,169,106,0.12);margin-bottom:28px;}
.s-link{display:block;padding:10px 14px;font-size:0.76rem;letter-spacing:0.14em;text-transform:uppercase;color:var(--muted);text-decoration:none;border-radius:2px;transition:all .25s;margin-bottom:4px;}
.s-link:hover,.s-link.active{color:var(--gold);background:rgba(196,169,106,0.06);}
.s-logout{margin-top:auto;padding-top:24px;border-top:1px solid rgba(196,169,106,0.1);}
/* Main */
.main{margin-left:220px;padding:40px 44px;}
h1{font-family:'Cormorant Garamond',serif;font-size:2.4rem;font-weight:300;color:var(--gold-l);margin-bottom:6px;}
.subtitle{font-size:0.78rem;color:var(--dim);letter-spacing:0.1em;margin-bottom:36px;}
/* Stats bar */
.stats{display:flex;gap:16px;margin-bottom:40px;flex-wrap:wrap;}
.stat-box{background:var(--card);border:1px solid rgba(196,169,106,0.1);padding:20px 26px;flex:1;min-width:140px;}
.stat-val{font-family:'Cormorant Garamond',serif;font-size:2.2rem;color:var(--gold);line-height:1;}
.stat-lbl{font-size:0.65rem;letter-spacing:0.18em;text-transform:uppercase;color:var(--dim);margin-top:4px;}
/* Toolbar */
.toolbar{display:flex;gap:12px;margin-bottom:24px;flex-wrap:wrap;align-items:center;}
.toolbar form{display:flex;gap:10px;flex:1;min-width:240px;}
.toolbar input[type=text]{background:var(--warn);border:1px solid rgba(196,169,106,0.12);padding:10px 14px;font-family:'Jost',sans-serif;font-size:0.84rem;color:var(--text);outline:none;flex:1;transition:border-color .3s;}
.toolbar input[type=text]:focus{border-color:var(--gold);}
.toolbar select{background:var(--warn);border:1px solid rgba(196,169,106,0.12);padding:10px 14px;font-family:'Jost',sans-serif;font-size:0.84rem;color:var(--text);outline:none;}
.btn-sm{padding:10px 20px;font-size:0.68rem;letter-spacing:0.16em;text-transform:uppercase;border:none;cursor:pointer;font-family:'Jost',sans-serif;transition:all .25s;}
.btn-gold{background:var(--gold);color:#0d0b09;}
.btn-gold:hover{background:var(--gold-l);}
.btn-outline{background:transparent;border:1px solid rgba(196,169,106,0.3);color:var(--gold);}
.btn-outline:hover{background:rgba(196,169,106,0.08);}
.btn-danger{background:rgba(200,60,60,0.15);border:1px solid rgba(200,60,60,0.25);color:#e88080;}
.btn-danger:hover{background:rgba(200,60,60,0.28);}
/* Table */
.table-wrap{overflow-x:auto;}
table{width:100%;border-collapse:collapse;}
thead tr{border-bottom:1px solid rgba(196,169,106,0.2);}
th{padding:12px 16px;font-size:0.66rem;letter-spacing:0.18em;text-transform:uppercase;color:var(--dim);text-align:left;white-space:nowrap;}
tbody tr{border-bottom:1px solid rgba(255,255,255,0.04);transition:background .2s;}
tbody tr:hover{background:rgba(196,169,106,0.04);}
td{padding:14px 16px;font-size:0.84rem;color:var(--muted);vertical-align:middle;}
td.name{color:var(--text);font-weight:400;}
td.msg{max-width:220px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
/* Badge */
.badge{display:inline-block;padding:3px 10px;font-size:0.62rem;letter-spacing:0.12em;text-transform:uppercase;border-radius:2px;}
.badge-new{background:rgba(196,169,106,0.15);color:var(--gold);}
.badge-contacted{background:rgba(106,138,108,0.15);color:var(--sage);}
.badge-booked{background:rgba(100,160,220,0.15);color:#80b8e8;}
.badge-closed{background:rgba(100,100,100,0.15);color:#888;}
/* Flash */
.flash{padding:12px 20px;margin-bottom:24px;font-size:0.82rem;}
.flash-success{background:rgba(106,138,108,0.15);border:1px solid rgba(106,138,108,0.3);color:#a0d0a2;}
.flash-info{background:rgba(100,100,100,0.15);border:1px solid rgba(100,100,100,0.3);color:#aaa;}
/* Actions inline form */
.row-actions{display:flex;gap:8px;align-items:center;}
.status-select{background:var(--card);border:1px solid rgba(196,169,106,0.15);padding:5px 10px;font-family:'Jost',sans-serif;font-size:0.76rem;color:var(--text);outline:none;cursor:pointer;}
/* Responsive */
@media(max-width:860px){.sidebar{display:none}.main{margin-left:0;padding:24px 16px;}}
</style>
</head>
<body>
<div class="sidebar">
  <div class="s-logo">JJ Creation</div>
  <a class="s-link active" href="/admin">Enquiries</a>
  <a class="s-link" href="/admin/export">Export CSV</a>
  <div class="s-logout">
    <a class="s-link" href="/admin/logout">Sign Out</a>
  </div>
</div>

<div class="main">
  <h1>Enquiries</h1>
  <p class="subtitle">All booking requests — JJ Creation Studio</p>

  {% with messages = get_flashed_messages(with_categories=true) %}
    {% for cat, msg in messages %}
      <div class="flash flash-{{ cat }}">{{ msg }}</div>
    {% endfor %}
  {% endwith %}

  <!-- Stats -->
  <div class="stats">
    <div class="stat-box">
      <div class="stat-val">{{ total }}</div>
      <div class="stat-lbl">Total</div>
    </div>
    <div class="stat-box">
      <div class="stat-val">{{ counts.get('New', 0) }}</div>
      <div class="stat-lbl">New</div>
    </div>
    <div class="stat-box">
      <div class="stat-val">{{ counts.get('Contacted', 0) }}</div>
      <div class="stat-lbl">Contacted</div>
    </div>
    <div class="stat-box">
      <div class="stat-val">{{ counts.get('Booked', 0) }}</div>
      <div class="stat-lbl">Booked</div>
    </div>
    <div class="stat-box">
      <div class="stat-val">{{ counts.get('Closed', 0) }}</div>
      <div class="stat-lbl">Closed</div>
    </div>
  </div>

  <!-- Toolbar -->
  <div class="toolbar">
    <form method="get" action="/admin">
      <input type="text" name="q" placeholder="Search name, email, phone…" value="{{ search }}"/>
      <select name="status">
        <option value="">All Statuses</option>
        {% for s in ['New','Contacted','Booked','Closed'] %}
        <option value="{{ s }}" {% if status_filter==s %}selected{% endif %}>{{ s }}</option>
        {% endfor %}
      </select>
      <button type="submit" class="btn-sm btn-gold">Filter</button>
      {% if search or status_filter %}
      <a href="/admin" class="btn-sm btn-outline" style="line-height:2.2;">Clear</a>
      {% endif %}
    </form>
    <a href="/admin/export" class="btn-sm btn-outline">⬇ Export CSV</a>
  </div>

  <!-- Table -->
  <div class="table-wrap">
    <table>
      <thead>
        <tr>
          <th>#</th>
          <th>Name</th>
          <th>Phone</th>
          <th>Email</th>
          <th>Event</th>
          <th>Date</th>
          <th>Message</th>
          <th>Status</th>
          <th>Received</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
      {% if not rows %}
        <tr><td colspan="10" style="text-align:center;padding:48px;color:var(--dim);">No enquiries found.</td></tr>
      {% endif %}
      {% for r in rows %}
        <tr>
          <td style="color:var(--dim);">{{ r['id'] }}</td>
          <td class="name">{{ r['name'] }}</td>
          <td>{{ r['phone'] }}</td>
          <td>{{ r['email'] }}</td>
          <td>{{ r['event_type'] }}</td>
          <td>{{ r['event_date'] or '—' }}</td>
          <td class="msg" title="{{ r['message'] }}">{{ r['message'] or '—' }}</td>
          <td>
            <span class="badge badge-{{ r['status']|lower }}">{{ r['status'] }}</span>
          </td>
          <td style="white-space:nowrap;font-size:0.76rem;">{{ r['created_at'] }}</td>
          <td>
            <div class="row-actions">
              <form method="post" action="/admin/enquiry/{{ r['id'] }}/status">
                <select class="status-select" name="status" onchange="this.form.submit()">
                  {% for s in ['New','Contacted','Booked','Closed'] %}
                  <option value="{{ s }}" {% if r['status']==s %}selected{% endif %}>{{ s }}</option>
                  {% endfor %}
                </select>
              </form>
              <form method="post" action="/admin/enquiry/{{ r['id'] }}/delete"
                    onsubmit="return confirm('Delete this enquiry?')">
                <button class="btn-sm btn-danger" type="submit">Del</button>
              </form>
            </div>
          </td>
        </tr>
      {% endfor %}
      </tbody>
    </table>
  </div>
</div>
</body>
</html>"""


# ── Entry Point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
  init_db()
  # Environment-controlled host/port/debug for safer production defaults
  host = os.environ.get("HOST", "127.0.0.1")
  port = int(os.environ.get("PORT", 5000))
  debug = os.environ.get("DEBUG", "0").lower() in ("1", "true", "yes")

  print(f"[*] JJ Creation backend running at http://{host}:{port}")
  print(f"[*] Admin dashboard  -> http://{host}:{port}/admin")
  # Do not print passwords or secrets to console in production
  print(f"    user: {ADMIN_USER}")
  app.run(debug=debug, host=host, port=port)
