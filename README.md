# ExamSecure - AI Powered Exam Attendance System

## 📋 Project Overview
ExamSecure is an advanced academic examination attendance system utilizing AI-driven facial recognition for instantaneous and secure student verification. This project replaces traditional manual paper-based attendance with a high-speed, automated digital monitor.

## 🎯 Key Features

### 🔐 Biometric Security (AI Phase)
- ✅ **Facial Recognition**: Instant student identification using OpenCV and AI-based encoding.
- ✅ **Anti-Fraud Detection**: Real-time alerts for "Multiple Faces" in frame or "Unknown / Unrecognised" individuals.
- ✅ **Duplicate Guard**: Prevents students from being scanned twice during the same exam session.
- ✅ **Enhanced Robustness**: Custom AI model optimized for varying lighting, glasses, and headsets.

### 📊 Attendance & Records
- ✅ **Live HUD Monitor**: Tactical, industrial-themed dashboard for real-time scanning.
- ✅ **Color-Coded Feedback**: Instant visual confirmation (Green for Verified, Orange for Duplicate, Red for Warnings).
- ✅ **Role-Based CSV Export**: 
  - Admins can export system-wide attendance reports.
  - Invigilators can export clean, course-specific reports for their assigned sessions.
- ✅ **Recent Activity Feed**: Animated log of successfully verified students.

### 🏛️ Management Suite
- ✅ **Student Database**: Comprehensive management of student profiles and biometric data.
- ✅ **Exam Scheduling**: Dynamic scheduling system with daily session grouping and venue assignment.
- ✅ **Invigilator Control**: Assign multiple invigilators to specific exam subjects.

## 🛠️ Tech Stack
- **Backend:** Python, Flask
- **AI/ML:** OpenCV (Haar Cascades frontalface_alt2), NumPy
- **Database:** MySQL
- **Frontend:** HTML5, CSS3 (Glassmorphism), Vanilla JavaScript, Lucide Icons

## 📦 Installation

### Prerequisites
- Python 3.8+
- MySQL Server (XAMPP / MySQL Workbench)

### Setup Steps

1. **Clone/Download the project**
```bash
cd ExamSecure
```

2. **Create virtual environment**
```bash
python -m venv venv
venv\Scripts\activate  # Windows
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
- Copy `.env.example` to `.env`
- Update MySQL credentials in `.env` (User, Password, Host)

5. **Initialize database**
```bash
python -m core.db
```

6. **Run the application**
```bash
python app.py
```

7. **Access the application**
- Main Dashboard: `http://localhost:5000`
- Facial Module: `http://localhost:5000/module/login`

## 🔐 Default Credentials (for Faculty Review)

**Admin:**
- Email: `admin@examsecure.edu`
- Password: `admin123`

**Module Access:**
- Invigilators use their standard email/password to access the Live Attendance monitor.

## 📁 Final Project Structure
```
ExamSecure/
├── core/                  # Main logic package
│   ├── config.py          # Environment configuration
│   ├── db.py              # Database connection handler
│   ├── face_utils.py      # AI Facial recognition engine
│   └── attendance_utils.py # Attendance logic & logging
├── app.py                 # Main Flask entry point
├── schema.sql             # SQL database structure
├── requirements.txt       # Necessary Python modules
├── .env.example           # Configuration template
├── static/
│   ├── css/
│   │   └── style.css      # Core Design System
│   └── images/            # UI assets & Backgrounds
└── templates/             # UI Components (Jinja2)
    ├── live_attendance.html   # The AI HUD Monitor
    ├── admin_dashboard.html   # System management
    ├── invigilator_dashboard.html # Faculty portal
    └── ...                    # Other management views
```

## 📄 License
Academic Final Project - IT Diploma/Degree Submission

## 👨‍💻 Author
Developed as a comprehensive solution for automated academic integrity and attendance management.

---
**Project Status:** Final Version Complete ✅
