# ExamSecure - AI Exam Attendance System (Phase 1)

## 📋 Project Overview
ExamSecure is an academic IT Diploma project for an AI-powered exam attendance system. **This is Phase 1** - focusing on system foundation, authentication, and basic management features.

## 🎯 Phase 1 Features
- ✅ User Authentication (Admin & Invigilator)
- ✅ Role-based Access Control
- ✅ Student Management (CRUD)
- ✅ Exam Session Management (CRUD)
- ✅ Invigilator Assignment
- ✅ Clean Academic UI

**NOT Included in Phase 1:**
- ❌ Facial Recognition
- ❌ Camera Access
- ❌ AI Matching
- ❌ Attendance Logging
- ❌ Reports & Dashboards

## 🛠️ Tech Stack
- **Backend:** Python, Flask
- **Database:** MySQL
- **Frontend:** HTML5, CSS3, Vanilla JavaScript

## 📦 Installation

### Prerequisites
- Python 3.8+
- MySQL Server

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
- Update MySQL credentials in `.env`

5. **Initialize database**
```bash
python db.py
```

6. **Run the application**
```bash
python app.py
```

7. **Access the application**
- Open browser: `http://localhost:5000`

## 🔐 Default Accounts

**Admin:**
- Email: `admin@examsecure.edu`
- Password: `admin123`

**Invigilator:**
- Email: `john.smith@examsecure.edu`
- Password: `invigi123`

⚠️ **Change these passwords in production!**

## 📁 Project Structure
```
ExamSecure/
├── app.py                 # Main Flask application
├── config.py              # Configuration settings
├── db.py                  # Database connection & initialization
├── schema.sql             # MySQL database schema
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── static/
│   ├── css/
│   │   └── style.css     # Main stylesheet
│   └── js/
│       └── script.js     # JavaScript utilities
└── templates/
    ├── base.html         # Base template
    ├── login.html        # Login page
    ├── admin_dashboard.html
    ├── invigilator_dashboard.html
    ├── manage_students.html
    ├── add_student.html
    ├── edit_student.html
    ├── manage_sessions.html
    ├── add_session.html
    ├── edit_session.html
    ├── 404.html
    └── 500.html
```

## 🗄️ Database Schema

### users
- `user_id` (PK)
- `full_name`
- `email` (UNIQUE)
- `password_hash`
- `role` (admin/invigilator)

### students
- `student_id` (PK)
- `matric_no` (UNIQUE)
- `full_name`
- `program`
- `phone`

### exam_sessions
- `session_id` (PK)
- `course_name`
- `exam_date`
- `venue`
- `invigilator_id` (FK → users)

## 🚀 Usage Guide

### Admin Features
1. **Student Management**
   - Add new students
   - Edit student details
   - Delete students
   - View all students

2. **Exam Session Management**
   - Create exam sessions
   - Assign invigilators
   - Edit session details
   - Delete sessions

### Invigilator Features
- View assigned exam sessions
- See upcoming exam schedules

## 🔒 Security Features
- Password hashing (Werkzeug)
- Session-based authentication
- Role-based access control
- CSRF protection (Flask built-in)

## 📝 Development Notes
- This is Phase 1 - foundation only
- Future phases will add facial recognition and AI features
- Code is well-commented for learning purposes
- Desktop-first design (exam hall use case)

## 🐛 Troubleshooting

**Database Connection Error:**
- Check MySQL is running
- Verify credentials in `.env`
- Ensure database exists

**Import Errors:**
- Activate virtual environment
- Run `pip install -r requirements.txt`

**Port Already in Use:**
- Change port in `app.py` (default: 5000)

## 📄 License
Academic Project - IT Diploma

## 👨‍💻 Author
Developed as Phase 1 of ExamSecure academic project

---
**Phase 1 Complete** ✅ | **Next Phase:** Facial Recognition Integration
