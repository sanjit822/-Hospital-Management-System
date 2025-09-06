# 🏥 Hospital Management System

A demo **Hospital Management System** built with **Flask** and **MongoDB**.  
This project allows managing hospital operations such as **contacts, complaints, bookings, scheduling, checking appointments, and uploading images**.  
It also provides an **admin dashboard** to view and manage all records.

---

## 🚀 Features
- Contact form 📩
- Complaint submission 📝
- Appointment booking 🗓️
- Doctor scheduling 👨‍⚕️
- Booking check by email 📧
- Image uploads 📷
- Secure admin login with dashboard 🔐

---

## 📂 Project Structure

hospital_app/
│-- app.py # Main Flask app (backend + MongoDB logic)
│-- templates/ # HTML templates (Jinja2)
│-- static/ # Static assets (CSS, JS, images)
│ └── images/ # Uploaded images
│-- .env # Environment variables (admin credentials, MongoDB URI)
│-- requirements.txt # Python dependencies
│-- README.md # Project documentation


---

## ⚙️ Installation & Setup

1. **Clone the repo**
   ```bash
   git clone https://github.com/YOUR_USERNAME/hospital-management-system.git
   cd hospital-management-system

Create a virtual environment

python -m venv venv
source venv/bin/activate   # On Linux/Mac
venv\Scripts\activate      # On Windows

Configure environment variables
Create a .env file in the project root:
MONGO_URI=mongodb://localhost:27017/hospital_db
ADMIN_USER=admin
ADMIN_PASS=password

Run the app
python app.py
The app will run on:
👉 http://127.0.0.1:5000


👨‍💻 Admin Dashboard

Login URL: http://127.0.0.1:5000/admin/login

Default credentials:

Username: admin

Password: password

📜 License

This project is open-source and free to use under the MIT License.






