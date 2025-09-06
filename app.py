#!/usr/bin/env python3
"""
Hospital Management System - single-file Flask app with MongoDB
- Backend + DB code are both in this single file (app.py)
- On first run this script will create a `templates/` and `static/images/` folder
  and drop in simple HTML templates so you can start quickly.

Features included:
- contact, complaint, booking, scheduling, checking, about pages (forms)
- image upload (saved to static/images)
- admin login + admin dashboard that shows aggregated results from all collections
- simple delete from admin dashboard

Notes:
- Configure MongoDB via MONGODB_URI environment variable (defaults to local mongodb)
- Configure admin credentials via ADMIN_USER and ADMIN_PASS env vars
"""

import os
from datetime import datetime
from bson.objectid import ObjectId
from werkzeug.utils import secure_filename
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
)
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "super-secret-key")

# Upload / static
UPLOAD_FOLDER = os.path.join("static", "images")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# MongoDB connection
MONGODB_URI = os.environ.get("MONGODB_URI", "mongodb://localhost:27017")
client = MongoClient(MONGODB_URI)
db = client[os.environ.get("DB_NAME", "hospital_db")]

# Admin credentials (use env vars in production)
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "password")

# Helper utils
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def ensure_templates():
    """Create simple templates on first run so you can get started quickly."""
    import pathlib

    templates = {
        "layout.html": """<!doctype html>
<html lang=\"en\"> 
  <head>
    <meta charset=\"utf-8\"> 
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"> 
    <title>{% block title %}Hospital System{% endblock %}</title>
    <link href=\"https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css\" rel=\"stylesheet\"> 
  </head>
  <body>
    <nav class=\"navbar navbar-expand-lg navbar-dark bg-primary\">
      <div class=\"container-fluid\">
        <a class=\"navbar-brand\" href=\"{{ url_for('index') }}\">Hospital</a>
        <div class=\"collapse navbar-collapse\">
          <ul class=\"navbar-nav me-auto\">
            <li class=\"nav-item\"><a class=\"nav-link\" href=\"{{ url_for('contact') }}\">Contact</a></li>
            <li class=\"nav-item\"><a class=\"nav-link\" href=\"{{ url_for('complaint') }}\">Complaint</a></li>
            <li class=\"nav-item\"><a class=\"nav-link\" href=\"{{ url_for('booking') }}\">Booking</a></li>
            <li class=\"nav-item\"><a class=\"nav-link\" href=\"{{ url_for('scheduling') }}\">Scheduling</a></li>
            <li class=\"nav-item\"><a class=\"nav-link\" href=\"{{ url_for('checking') }}\">Check</a></li>
            <li class=\"nav-item\"><a class=\"nav-link\" href=\"{{ url_for('about') }}\">About</a></li>
          </ul>
          <ul class=\"navbar-nav\">
            <li class=\"nav-item\"><a class=\"nav-link\" href=\"{{ url_for('admin_login') }}\">Admin</a></li>
          </ul>
        </div>
      </div>
    </nav>
    <div class=\"container mt-4\">
      {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
          {% for category, msg in messages %}
            <div class=\"alert alert-{{ category }}\">{{ msg }}</div>
          {% endfor %}
        {% endif %}
      {% endwith %}
      {% block content %}{% endblock %}
    </div>
  </body>
</html>
""",

        "index.html": """{% extends 'layout.html' %}
{% block title %}Home - Hospital{% endblock %}
{% block content %}
<div class=\"row\">
  <div class=\"col-md-8\">
    <h1>Welcome to the Hospital Management Demo</h1>
    <p>Use the navigation to try contact, complaint, booking, scheduling, and image upload forms.</p>
    <p><a class=\"btn btn-primary\" href=\"{{ url_for('contact') }}\">Contact us</a></p>
  </div>
  <div class=\"col-md-4\">
    <h5>Quick actions</h5>
    <ul>
      <li><a href=\"{{ url_for('contact') }}\">Contact</a></li>
      <li><a href=\"{{ url_for('complaint') }}\">Complaint</a></li>
      <li><a href=\"{{ url_for('booking') }}\">Booking</a></li>
      <li><a href=\"{{ url_for('scheduling') }}\">Scheduling</a></li>
      <li><a href=\"{{ url_for('upload_image') }}\">Upload Image</a></li>
    </ul>
  </div>
</div>
{% endblock %}
""",

        "contact.html": """{% extends 'layout.html' %}
{% block title %}Contact{% endblock %}
{% block content %}
<h2>Contact</h2>
<form method=\"post\">
  <div class=\"mb-3\">
    <label class=\"form-label\">Name</label>
    <input class=\"form-control\" name=\"name\" required>
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">Email</label>
    <input class=\"form-control\" name=\"email\" type=\"email\" required>
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">Message</label>
    <textarea class=\"form-control\" name=\"message\" rows=\"4\"></textarea>
  </div>
  <button class=\"btn btn-primary\" type=\"submit\">Send</button>
</form>
{% endblock %}
""",

        "complaint.html": """{% extends 'layout.html' %}
{% block title %}Complaint{% endblock %}
{% block content %}
<h2>Complaint</h2>
<form method=\"post\">
  <div class=\"mb-3\">
    <label class=\"form-label\">Patient name</label>
    <input class=\"form-control\" name=\"patient_name\" required>
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">Details</label>
    <textarea class=\"form-control\" name=\"details\" rows=\"4\"></textarea>
  </div>
  <button class=\"btn btn-primary\" type=\"submit\">Submit Complaint</button>
</form>
{% endblock %}
""",

        "booking.html": """{% extends 'layout.html' %}
{% block title %}Booking{% endblock %}
{% block content %}
<h2>Appointment Booking</h2>
<form method=\"post\">
  <div class=\"mb-3\">
    <label class=\"form-label\">Patient name</label>
    <input class=\"form-control\" name=\"patient_name\" required>
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">Email</label>
    <input class=\"form-control\" name=\"email\" type=\"email\">
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">Doctor</label>
    <input class=\"form-control\" name=\"doctor\">
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">Date</label>
    <input class=\"form-control\" type=\"date\" name=\"date\"> 
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">Time</label>
    <input class=\"form-control\" type=\"time\" name=\"time\"> 
  </div>
  <button class=\"btn btn-primary\" type=\"submit\">Book Appointment</button>
</form>
{% endblock %}
""",

        "scheduling.html": """{% extends 'layout.html' %}
{% block title %}Scheduling{% endblock %}
{% block content %}
<h2>Scheduling (Doctor)</h2>
<form method=\"post\">
  <div class=\"mb-3\">
    <label class=\"form-label\">Doctor</label>
    <input class=\"form-control\" name=\"doctor\" required>
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">Date</label>
    <input class=\"form-control\" type=\"date\" name=\"date\"> 
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">Start time</label>
    <input class=\"form-control\" type=\"time\" name=\"start\"> 
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">End time</label>
    <input class=\"form-control\" type=\"time\" name=\"end\"> 
  </div>
  <button class=\"btn btn-primary\" type=\"submit\">Save Schedule</button>
</form>
{% endblock %}
""",

        "checking.html": """{% extends 'layout.html' %}
{% block title %}Check Booking{% endblock %}
{% block content %}
<h2>Check Booking</h2>
<p>Enter email or phone to find existing bookings</p>
<form method=\"post\">
  <div class=\"mb-3\">
    <label class=\"form-label\">Email</label>
    <input class=\"form-control\" name=\"email\"> 
  </div>
  <button class=\"btn btn-primary\" type=\"submit\">Search</button>
</form>
{% if results %}
<h3 class=\"mt-4\">Results</h3>
<ul>
  {% for r in results %}
    <li>{{ r.patient_name }} - {{ r.doctor or 'N/A' }} - {{ r.date or 'N/A' }} {{ r.time or '' }}</li>
  {% endfor %}
</ul>
{% endif %}
{% endblock %}
""",

        "about.html": """{% extends 'layout.html' %}
{% block title %}About{% endblock %}
{% block content %}
<h2>About</h2>
<p>This is a demo hospital management system. The backend and DB code are in one file (app.py).</p>
{% endblock %}
""",

        "upload_image.html": """{% extends 'layout.html' %}
{% block title %}Upload Image{% endblock %}
{% block content %}
<h2>Upload Image</h2>
<form method=\"post\" enctype=\"multipart/form-data\">
  <div class=\"mb-3\">
    <input class=\"form-control\" type=\"file\" name=\"image\"> 
  </div>
  <button class=\"btn btn-primary\" type=\"submit\">Upload</button>
</form>
{% endblock %}
""",

        "admin_login.html": """{% extends 'layout.html' %}
{% block title %}Admin Login{% endblock %}
{% block content %}
<h2>Admin Login</h2>
<form method=\"post\">
  <div class=\"mb-3\">
    <label class=\"form-label\">Username</label>
    <input class=\"form-control\" name=\"username\"> 
  </div>
  <div class=\"mb-3\">
    <label class=\"form-label\">Password</label>
    <input class=\"form-control\" name=\"password\" type=\"password\"> 
  </div>
  <button class=\"btn btn-primary\" type=\"submit\">Login</button>
</form>
{% endblock %}
""",

        "admin.html": """{% extends 'layout.html' %}
{% block title %}Admin Dashboard{% endblock %}
{% block content %}
<h2>Admin Dashboard</h2>
<p>Stats: contacts: {{ stats.contacts }}, complaints: {{ stats.complaints }}, bookings: {{ stats.bookings }}, schedules: {{ stats.schedules }}, checks: {{ stats.checks }}, images: {{ stats.images }}</p>
<hr>
<h3>Contacts</h3>
<ul>
  {% for c in contacts %}
    <li>{{ c.name }} ({{ c.email }}) - {{ c.created_at }}
      <form style=\"display:inline;\" method=\"post\" action=\"{{ url_for('admin_delete', collection='contacts', id=c._id) }}\">
        <button class=\"btn btn-sm btn-danger\" type=\"submit\">Delete</button>
      </form>
    </li>
  {% endfor %}
</ul>
<hr>
<h3>Bookings</h3>
<ul>
  {% for b in bookings %}
    <li>{{ b.patient_name }} - {{ b.doctor or 'N/A' }} - {{ b.date or '-' }} {{ b.time or '' }} - {{ b.created_at }}
      <form style=\"display:inline;\" method=\"post\" action=\"{{ url_for('admin_delete', collection='bookings', id=b._id) }}\">
        <button class=\"btn btn-sm btn-danger\" type=\"submit\">Delete</button>
      </form>
    </li>
  {% endfor %}
</ul>
<hr>
<h3>Complaints</h3>
<ul>
  {% for cp in complaints %}
    <li>{{ cp.patient_name }} - {{ cp.details }} - {{ cp.created_at }}
      <form style=\"display:inline;\" method=\"post\" action=\"{{ url_for('admin_delete', collection='complaints', id=cp._id) }}\">
        <button class=\"btn btn-sm btn-danger\" type=\"submit\">Delete</button>
      </form>
    </li>
  {% endfor %}
</ul>
<hr>
<h3>Schedules</h3>
<ul>
  {% for s in schedules %}
    <li>{{ s.doctor }} - {{ s.date }} ({{ s.start }} - {{ s.end }})
      <form style=\"display:inline;\" method=\"post\" action=\"{{ url_for('admin_delete', collection='schedules', id=s._id) }}\">
        <button class=\"btn btn-sm btn-danger\" type=\"submit\">Delete</button>
      </form>
    </li>
  {% endfor %}
</ul>
<hr>
<h3>Uploaded Images</h3>
<div class=\"row\">
  {% for im in images %}
    <div class=\"col-md-3\">
      <div class=\"card mb-3\">
        <img src=\"/static/images/{{ im.filename }}\" class=\"card-img-top\"> 
        <div class=\"card-body\">
          <p class=\"card-text\">Uploaded: {{ im.uploaded_at }}</p>
          <form style=\"display:inline;\" method=\"post\" action=\"{{ url_for('admin_delete', collection='images', id=im._id) }}\">
            <button class=\"btn btn-sm btn-danger\" type=\"submit\">Delete</button>
          </form>
        </div>
      </div>
    </div>
  {% endfor %}
</div>
<hr>
<p><a class=\"btn btn-secondary\" href=\"{{ url_for('admin_logout') }}\">Logout</a></p>
{% endblock %}
""",
    }

    tfolder = pathlib.Path("templates")
    tfolder.mkdir(exist_ok=True)
    for name, html in templates.items():
        p = tfolder / name
        if not p.exists():
            p.write_text(html, encoding="utf-8")


# create templates if missing
ensure_templates()

# Routes
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        message = request.form.get("message")
        db.contacts.insert_one({
            "name": name,
            "email": email,
            "message": message,
            "created_at": datetime.utcnow(),
        })
        flash("Contact message sent. Admin will review.", "success")
        return redirect(url_for("index"))
    return render_template("contact.html")


@app.route("/complaint", methods=["GET", "POST"])
def complaint():
    if request.method == "POST":
        patient_name = request.form.get("patient_name")
        details = request.form.get("details")
        db.complaints.insert_one({
            "patient_name": patient_name,
            "details": details,
            "created_at": datetime.utcnow(),
        })
        flash("Complaint submitted.", "success")
        return redirect(url_for("index"))
    return render_template("complaint.html")


@app.route("/booking", methods=["GET", "POST"])
def booking():
    if request.method == "POST":
        patient_name = request.form.get("patient_name")
        email = request.form.get("email")
        doctor = request.form.get("doctor")
        date = request.form.get("date")
        time = request.form.get("time")
        db.bookings.insert_one({
            "patient_name": patient_name,
            "email": email,
            "doctor": doctor,
            "date": date,
            "time": time,
            "created_at": datetime.utcnow(),
        })
        flash("Appointment booked.", "success")
        return redirect(url_for("index"))
    return render_template("booking.html")


@app.route("/scheduling", methods=["GET", "POST"])
def scheduling():
    if request.method == "POST":
        doctor = request.form.get("doctor")
        date = request.form.get("date")
        start = request.form.get("start")
        end = request.form.get("end")
        db.schedules.insert_one({
            "doctor": doctor,
            "date": date,
            "start": start,
            "end": end,
            "created_at": datetime.utcnow(),
        })
        flash("Schedule saved.", "success")
        return redirect(url_for("index"))
    return render_template("scheduling.html")


@app.route("/checking", methods=["GET", "POST"])
def checking():
    results = None
    if request.method == "POST":
        email = request.form.get("email")
        if email:
            results = list(db.bookings.find({"email": email}))
    return render_template("checking.html", results=results)


@app.route("/upload_image", methods=["GET", "POST"])
def upload_image():
    if request.method == "POST":
        if "image" not in request.files:
            flash("No file part", "danger")
            return redirect(request.url)
        file = request.files["image"]
        if file.filename == "":
            flash("No selected file", "danger")
            return redirect(request.url)
        if file and allowed_file(file.filename):
            filename = secure_filename(f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{file.filename}")
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(filepath)
            db.images.insert_one({"filename": filename, "uploaded_at": datetime.utcnow()})
            flash("Image uploaded", "success")
            return redirect(url_for("index"))
        else:
            flash("Invalid file type", "danger")
    return render_template("upload_image.html")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        user = request.form.get("username")
        password = request.form.get("password")
        if user == ADMIN_USER and password == ADMIN_PASS:
            session["admin_logged_in"] = True
            flash("Logged in.", "success")
            return redirect(url_for("admin"))
        flash("Invalid credentials.", "danger")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    flash("Logged out.", "info")
    return redirect(url_for("index"))


@app.route("/admin")
def admin():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))
    # load documents from each collection to display
    contacts = list(db.contacts.find().sort("created_at", -1))
    complaints = list(db.complaints.find().sort("created_at", -1))
    bookings = list(db.bookings.find().sort("created_at", -1))
    schedules = list(db.schedules.find().sort("created_at", -1))
    checks = list(db.checks.find().sort("created_at", -1))
    images = list(db.images.find().sort("uploaded_at", -1))

    def fix_docs(docs):
        for d in docs:
            d["_id"] = str(d.get("_id"))
            if d.get("created_at") and isinstance(d.get("created_at"), datetime):
                d["created_at"] = d["created_at"].strftime("%Y-%m-%d %H:%M:%S")
            if d.get("uploaded_at") and isinstance(d.get("uploaded_at"), datetime):
                d["uploaded_at"] = d["uploaded_at"].strftime("%Y-%m-%d %H:%M:%S")
        return docs

    contacts = fix_docs(contacts)
    complaints = fix_docs(complaints)
    bookings = fix_docs(bookings)
    schedules = fix_docs(schedules)
    checks = fix_docs(checks)
    images = fix_docs(images)

    stats = {
        "contacts": len(contacts),
        "complaints": len(complaints),
        "bookings": len(bookings),
        "schedules": len(schedules),
        "checks": len(checks),
        "images": len(images),
    }

    return render_template(
        "admin.html",
        contacts=contacts,
        complaints=complaints,
        bookings=bookings,
        schedules=schedules,
        checks=checks,
        images=images,
        stats=stats,
    )


@app.route("/admin/delete/<collection>/<id>", methods=["POST"])
def admin_delete(collection, id):
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))
    try:
        col = getattr(db, collection)
        col.delete_one({"_id": ObjectId(id)})
        flash(f"Deleted {id} from {collection}", "success")
    except Exception as e:
        flash(str(e), "danger")
    return redirect(url_for("admin"))


@app.route("/about")
def about():
    return render_template("about.html")

if __name__ == "__main__":
    # Helpful startup info
    print("Starting app with MongoDB at:", MONGODB_URI)
    app.run(debug=True, host="127.0.0.1", port=5000)
