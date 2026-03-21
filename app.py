"""
ExamSecure - Phase 1 Main Application
Flask application for exam attendance system
"""
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
from core.config import Config
from core.db import execute_query
import datetime

app = Flask(__name__)
app.config.from_object(Config)

# ============================================
# SHARED CONSTANTS
# ============================================
PROGRAMS = [
    'Diploma in Accounting',
    'Diploma in Information Technology',
    'Diploma in Business Administration',
    'Diploma in New Media',
]

# ============================================
# DB MIGRATION: ensure `program` column exists
# ============================================
def _ensure_program_column():
    """Add program column to exam_sessions if it doesn't exist."""
    try:
        cols = execute_query(
            "SHOW COLUMNS FROM exam_sessions LIKE 'program'", fetch=True
        )
        if not cols:
            execute_query(
                "ALTER TABLE exam_sessions ADD COLUMN program VARCHAR(100) DEFAULT NULL AFTER course_name"
            )
            print('Migration: added program column to exam_sessions')
    except Exception as e:
        print(f'Migration check skipped: {e}')

_ensure_program_column()

# ============================================
# AUTHENTICATION DECORATORS
# ============================================

def login_required(f):
    """Decorator to require login for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def invigilator_required(f):
    """Decorator to require invigilator role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'invigilator':
            flash('Access denied. Invigilator privileges required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def _get_session_status(session_date, start_time, end_time):
    """Calculate status tag and flags based on current time."""
    now = datetime.datetime.now()
    if not (session_date and start_time and end_time):
        return 'Unknown', False, False
        
    try:
        # Handle start_time/end_time as timedelta (MySQL TIME)
        if isinstance(start_time, datetime.timedelta):
            start_dt = datetime.datetime.combine(session_date, (datetime.datetime.min + start_time).time())
            end_dt = datetime.datetime.combine(session_date, (datetime.datetime.min + end_time).time())
        else:
            # Assume they are time objects
            start_dt = datetime.datetime.combine(session_date, start_time)
            end_dt = datetime.datetime.combine(session_date, end_time)
            
        if now < start_dt:
            return 'Upcoming', False, False
        elif now > end_dt:
            return 'Expired', False, False
        else:
            return 'Live', True, True
    except Exception as e:
        print(f"Status calc error: {e}")
        return 'Error', False, False

# ============================================
# AUTHENTICATION ROUTES
# ============================================

@app.route('/')
def index():
    """Redirect to dashboard if logged in, otherwise to login"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login"""
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Query user from database
        query = "SELECT * FROM users WHERE email = %s"
        users = execute_query(query, (email,), fetch=True)
        
        if users and len(users) > 0:
            user = users[0]
            # Check password hash
            if check_password_hash(user['password_hash'], password):
                # Set session variables
                session['user_id'] = user['user_id']
                session['full_name'] = user['full_name']
                session['email'] = user['email']
                session['role'] = user['role']
                
                flash(f'Welcome back, {user["full_name"]}!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid email or password.', 'danger')
        else:
            flash('Invalid email or password.', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    """Handle user logout"""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

@app.route('/profile')
@login_required
def profile():
    """User profile page"""
    user_id = session.get('user_id')
            
    user = execute_query("SELECT * FROM users WHERE user_id = %s", (user_id,), fetch=True)
    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('login'))
        
    return render_template('profile.html', user=user[0])

@app.route('/admin/create-user', methods=['POST'])
@admin_required
def create_user():
    """Create a new admin or invigilator account (admin only, requires special password)"""
    full_name = request.form.get('full_name', '').strip()
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '')
    role = request.form.get('role', '')
    special_password = request.form.get('special_password', '')
    
    # Validate special password
    if special_password != app.config['ADMIN_CREATION_PASSWORD']:
        flash('Invalid special password. User creation denied.', 'danger')
        return redirect(url_for('profile'))
    
    # Validate role
    if role not in ['admin', 'invigilator']:
        flash('Invalid role specified.', 'danger')
        return redirect(url_for('profile'))
    
    # Validate required fields
    if not all([full_name, email, password]):
        flash('All fields are required.', 'warning')
        return redirect(url_for('profile'))
    
    # Check if email already exists
    existing = execute_query("SELECT user_id FROM users WHERE email = %s", (email,), fetch=True)
    if existing:
        flash('A user with this email already exists.', 'danger')
        return redirect(url_for('profile'))
    
    # Create the user
    hashed_password = generate_password_hash(password)
    result = execute_query(
        "INSERT INTO users (full_name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
        (full_name, email, hashed_password, role)
    )
    
    if result:
        flash(f'{role.capitalize()} account "{full_name}" created successfully!', 'success')
    else:
        flash('Error creating user account.', 'danger')
    
    return redirect(url_for('profile'))

# ============================================
# DASHBOARD ROUTES
# ============================================

@app.route('/dashboard')
@login_required
def dashboard():
    """Route to appropriate dashboard based on role"""
    if session.get('role') == 'admin':
        return redirect(url_for('admin_dashboard'))
    elif session.get('role') == 'invigilator':
        return redirect(url_for('invigilator_dashboard'))
    else:
        flash('Invalid user role.', 'danger')
        return redirect(url_for('logout'))

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    """Admin dashboard - overview of system"""
    # Get counts
    student_count = execute_query("SELECT COUNT(*) as count FROM students", fetch=True)[0]['count']
    session_count = execute_query("SELECT COUNT(*) as count FROM exam_sessions", fetch=True)[0]['count']
    invigilator_count = execute_query("SELECT COUNT(*) as count FROM users WHERE role = 'invigilator'", fetch=True)[0]['count']
    
    # Get recent exam sessions (now exam subjects joined with daily sessions)
    recent_sessions = execute_query(
        """SELECT es.*, ds.session_date, ds.session_name, 
                  u1.full_name as invigilator1_name,
                  u2.full_name as invigilator2_name,
                  u3.full_name as invigilator3_name
           FROM exam_sessions es 
           JOIN daily_sessions ds ON es.daily_session_id = ds.daily_session_id
           LEFT JOIN users u1 ON es.invigilator1_id = u1.user_id 
           LEFT JOIN users u2 ON es.invigilator2_id = u2.user_id 
           LEFT JOIN users u3 ON es.invigilator3_id = u3.user_id 
           ORDER BY ds.session_date DESC, es.start_time ASC LIMIT 5""", 
        fetch=True
    )
    
    return render_template('admin_dashboard.html', 
                         student_count=student_count,
                         session_count=session_count,
                         invigilator_count=invigilator_count,
                         recent_sessions=recent_sessions)

@app.route('/invigilator/dashboard')
@invigilator_required
def invigilator_dashboard():
    """Invigilator dashboard - view assigned exam sessions"""
    user_id = session.get('user_id')
    
    # Get assigned exam subjects with invigilator names
    assigned_sessions = execute_query(
        """SELECT es.*, ds.session_date, ds.session_name,
                  u1.full_name as invigilator1_name,
                  u2.full_name as invigilator2_name,
                  u3.full_name as invigilator3_name
           FROM exam_sessions es 
           JOIN daily_sessions ds ON es.daily_session_id = ds.daily_session_id
           LEFT JOIN users u1 ON es.invigilator1_id = u1.user_id 
           LEFT JOIN users u2 ON es.invigilator2_id = u2.user_id 
           LEFT JOIN users u3 ON es.invigilator3_id = u3.user_id 
           WHERE es.invigilator1_id = %s OR es.invigilator2_id = %s OR es.invigilator3_id = %s
           ORDER BY ds.session_date ASC, es.start_time ASC""",
        (user_id, user_id, user_id),
        fetch=True
    )
    
    # Calculate status tags for each session
    for s in assigned_sessions:
        status, can_start, is_active = _get_session_status(
            s.get('session_date'), s.get('start_time'), s.get('end_time')
        )
        s['status_tag'] = status
        s['can_start'] = can_start
        s['is_active'] = is_active
    
    return render_template('invigilator_dashboard.html', 
                         assigned_sessions=assigned_sessions)

# ============================================
# STUDENT MANAGEMENT ROUTES (ADMIN ONLY)
# ============================================

@app.route('/admin/students')
@admin_required
def manage_students():
    """List all students"""
    query = """
        SELECT s.*, 
               CASE WHEN f.encoding_id IS NOT NULL THEN 1 ELSE 0 END as has_facial_data
        FROM students s
        LEFT JOIN face_encodings f ON s.student_id = f.student_id
        ORDER BY s.full_name ASC
    """
    students = execute_query(query, fetch=True)
    return render_template('manage_students.html', students=students)

@app.route('/admin/students/add', methods=['GET', 'POST'])
@admin_required
def add_student():
    """Add new student"""
    if request.method == 'POST':
        matric_no = request.form.get('matric_no')
        full_name = request.form.get('full_name')
        program = request.form.get('program')
        phone = request.form.get('phone')
        
        query = """INSERT INTO students (matric_no, full_name, program, phone) 
                   VALUES (%s, %s, %s, %s)"""
        result = execute_query(query, (matric_no, full_name, program, phone))
        
        if result:
            flash(f'Student {full_name} added successfully!', 'success')
            return redirect(url_for('manage_students'))
        else:
            flash('Error adding student. Matric number may already exist.', 'danger')
    
    return render_template('add_student.html', programs=PROGRAMS)

@app.route('/admin/students/edit/<int:student_id>', methods=['GET', 'POST'])
@admin_required
def edit_student(student_id):
    """Edit existing student"""
    if request.method == 'POST':
        matric_no = request.form.get('matric_no')
        full_name = request.form.get('full_name')
        program = request.form.get('program')
        phone = request.form.get('phone')
        
        query = """UPDATE students 
                   SET matric_no = %s, full_name = %s, program = %s, phone = %s 
                   WHERE student_id = %s"""
        execute_query(query, (matric_no, full_name, program, phone, student_id))
        
        flash('Student updated successfully!', 'success')
        return redirect(url_for('manage_students'))
    
    # Get student data
    student = execute_query("SELECT * FROM students WHERE student_id = %s", (student_id,), fetch=True)
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('manage_students'))
    
    return render_template('edit_student.html', student=student[0], programs=PROGRAMS)

@app.route('/admin/students/delete/<int:student_id>', methods=['POST'])
@admin_required
def delete_student(student_id):
    """Delete student"""
    execute_query("DELETE FROM students WHERE student_id = %s", (student_id,))
    flash('Student deleted successfully!', 'success')
    return redirect(url_for('manage_students'))

# ============================================
# EXAM SESSION MANAGEMENT ROUTES (ADMIN ONLY)
# ============================================

@app.route('/admin/sessions')
@admin_required
def manage_sessions():
    """List all daily sessions"""
    daily_sessions = execute_query(
        """SELECT ds.*, COUNT(es.session_id) as subject_count 
           FROM daily_sessions ds 
           LEFT JOIN exam_sessions es ON ds.daily_session_id = es.daily_session_id 
           GROUP BY ds.daily_session_id 
           ORDER BY ds.session_date DESC""",
        fetch=True
    )
    return render_template('manage_sessions.html', sessions=daily_sessions)

@app.route('/admin/sessions/add', methods=['GET', 'POST'])
@admin_required
def add_session():
    """Add new daily session"""
    if request.method == 'POST':
        session_date = request.form.get('session_date')
        
        if not session_date:
            flash('Session date is required.', 'danger')
            return render_template('add_session.html')
        
        # Auto-generate session_name from the date for a cleaner UI
        try:
            date_obj = datetime.datetime.strptime(session_date, '%Y-%m-%d')
            session_name = date_obj.strftime('%d %B %Y')
        except (ValueError, TypeError):
            session_name = session_date
            
        query = """INSERT INTO daily_sessions (session_date, session_name) 
                   VALUES (%s, %s)"""
        result = execute_query(query, (session_date, session_name))
        
        if result:
            flash(f'Daily Session "{session_name}" added successfully!', 'success')
            return redirect(url_for('manage_sessions'))
        else:
            flash('Error adding daily session. This date might already be scheduled.', 'danger')
            return render_template('add_session.html')
            
    return render_template('add_session.html')

@app.route('/admin/sessions/<int:daily_session_id>')
@admin_required
def view_session(daily_session_id):
    """View subjects belonging to a daily session"""
    ds = execute_query("SELECT * FROM daily_sessions WHERE daily_session_id = %s", (daily_session_id,), fetch=True)
    if not ds:
        flash('Daily session not found.', 'danger')
        return redirect(url_for('manage_sessions'))
        
    subjects = execute_query(
        """SELECT es.*, 
                  u1.full_name as invigilator1_name,
                  u2.full_name as invigilator2_name,
                  u3.full_name as invigilator3_name
           FROM exam_sessions es 
           LEFT JOIN users u1 ON es.invigilator1_id = u1.user_id 
           LEFT JOIN users u2 ON es.invigilator2_id = u2.user_id 
           LEFT JOIN users u3 ON es.invigilator3_id = u3.user_id 
           WHERE es.daily_session_id = %s
           ORDER BY es.start_time ASC""",
        (daily_session_id,), fetch=True)
        
    return render_template('view_session.html', daily_session=ds[0], subjects=subjects)

@app.route('/admin/sessions/<int:daily_session_id>/subjects/add', methods=['GET', 'POST'])
@admin_required
def add_subject(daily_session_id):
    """Add new exam subject to a daily session"""
    ds = execute_query("SELECT * FROM daily_sessions WHERE daily_session_id = %s", (daily_session_id,), fetch=True)
    if not ds:
        flash('Daily session not found.', 'danger')
        return redirect(url_for('manage_sessions'))
        
    if request.method == 'POST':
        course_name = request.form.get('course_name')
        program = request.form.get('program') or None
        start_time = request.form.get('start_time')
        end_time = request.form.get('end_time')
        venue = request.form.get('venue')
        invigilator1_id = request.form.get('invigilator1_id')
        invigilator2_id = request.form.get('invigilator2_id')
        invigilator3_id = request.form.get('invigilator3_id')
        
        if invigilator1_id == '': invigilator1_id = None
        if invigilator2_id == '': invigilator2_id = None
        if invigilator3_id == '': invigilator3_id = None
        
        query = """INSERT INTO exam_sessions (daily_session_id, course_name, program, start_time, end_time, venue, invigilator1_id, invigilator2_id, invigilator3_id) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        execute_query(query, (daily_session_id, course_name, program, start_time, end_time, venue, invigilator1_id, invigilator2_id, invigilator3_id))
        
        flash(f'Exam subject {course_name} added successfully!', 'success')
        return redirect(url_for('view_session', daily_session_id=daily_session_id))
    
    invigilators = execute_query("SELECT user_id, full_name FROM users WHERE role = 'invigilator'", fetch=True)
    return render_template('add_subject.html', daily_session=ds[0], invigilators=invigilators, programs=PROGRAMS)

@app.route('/admin/subjects/edit/<int:session_id>', methods=['GET', 'POST'])
@admin_required
def edit_subject(session_id):
    """Edit existing exam subject"""
    subject = execute_query("SELECT * FROM exam_sessions WHERE session_id = %s", (session_id,), fetch=True)
    if not subject:
        flash('Exam subject not found.', 'danger')
        return redirect(url_for('manage_sessions'))
        
    subject = subject[0]
    daily_session_id = subject['daily_session_id']
    
    if request.method == 'POST':
        course_name = request.form.get('course_name')
        program = request.form.get('program') or None
        start_time = request.form.get('start_time')
        end_time = request.form.get('end_time')
        venue = request.form.get('venue')
        invigilator1_id = request.form.get('invigilator1_id')
        invigilator2_id = request.form.get('invigilator2_id')
        invigilator3_id = request.form.get('invigilator3_id')
        
        if invigilator1_id == '': invigilator1_id = None
        if invigilator2_id == '': invigilator2_id = None
        if invigilator3_id == '': invigilator3_id = None
        
        query = """UPDATE exam_sessions 
                   SET course_name = %s, program = %s, start_time = %s, end_time = %s, venue = %s, 
                       invigilator1_id = %s, invigilator2_id = %s, invigilator3_id = %s 
                   WHERE session_id = %s"""
        execute_query(query, (course_name, program, start_time, end_time, venue, invigilator1_id, invigilator2_id, invigilator3_id, session_id))
        
        flash('Exam subject updated successfully!', 'success')
        return redirect(url_for('view_session', daily_session_id=daily_session_id))
    
    invigilators = execute_query("SELECT user_id, full_name FROM users WHERE role = 'invigilator'", fetch=True)
    return render_template('edit_subject.html', subject=subject, invigilators=invigilators, programs=PROGRAMS)

@app.route('/admin/subjects/delete/<int:session_id>', methods=['POST'])
@admin_required
def delete_subject(session_id):
    """Delete exam subject"""
    subject = execute_query("SELECT daily_session_id FROM exam_sessions WHERE session_id = %s", (session_id,), fetch=True)
    if subject:
        execute_query("DELETE FROM exam_sessions WHERE session_id = %s", (session_id,))
        flash('Exam subject deleted successfully!', 'success')
        return redirect(url_for('view_session', daily_session_id=subject[0]['daily_session_id']))
    return redirect(url_for('manage_sessions'))

@app.route('/admin/sessions/delete/<int:daily_session_id>', methods=['POST'])
@admin_required
def delete_session(daily_session_id):
    """Delete daily session"""
    execute_query("DELETE FROM daily_sessions WHERE daily_session_id = %s", (daily_session_id,))
    flash('Daily session deleted successfully!', 'success')
    return redirect(url_for('manage_sessions'))

# ============================================
# PHASE 2: FACIAL RECOGNITION MODULE
# ============================================

@app.route('/module/login', methods=['GET', 'POST'])
def module_login():
    """
    Module login with two options:
    - 'registration': Admin only → Facial Registration
    - 'attendance': Admin + Invigilator → Live Attendance
    """
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        module_type = request.form.get('module_type', 'attendance')
        
        user = execute_query(
            "SELECT * FROM users WHERE email = %s",
            (email,), fetch=True
        )
        
        if user and check_password_hash(user[0]['password_hash'], password):
            role = user[0]['role']
            
            # Facial Registration: admin only
            if module_type == 'registration':
                if role != 'admin':
                    flash('Access denied. Only Admin can access Facial Registration.', 'danger')
                    return redirect(url_for('module_login'))
                
                session['user_id'] = user[0]['user_id']
                session['role'] = role
                session['full_name'] = user[0]['full_name']
                session['module_auth'] = True
                session['module_type'] = 'registration'
                return redirect(url_for('facial_registration'))
            
            # Live Attendance: admin + invigilator
            else:
                if role not in ['admin', 'invigilator']:
                    flash('Access denied. Only Admin and Invigilator can access Live Attendance.', 'danger')
                    return redirect(url_for('module_login'))
                
                session['user_id'] = user[0]['user_id']
                session['role'] = role
                session['full_name'] = user[0]['full_name']
                session['module_auth'] = True
                session['module_type'] = 'attendance'
                return redirect(url_for('module_sessions'))
        else:
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('module_login'))
    
    return render_template('module_login.html')


@app.route('/admin/facial-registration')
def facial_registration():
    """
    Facial registration page — Admin only.
    Accessible via module login (registration) or from admin panel.
    """
    # Admin from panel (no module_auth but logged into admin panel)
    if session.get('role') == 'admin' and session.get('user_id') and not session.get('module_auth'):
        pass  # Allow admin panel access
    # Module login with registration type
    elif session.get('module_auth') and session.get('module_type') == 'registration' and session.get('role') == 'admin':
        pass  # Allow module access
    else:
        flash('Access denied. Admin login required for Facial Registration.', 'warning')
        return redirect(url_for('module_login'))
    # Import face_utils here to avoid circular imports and allow graceful degradation
    try:
        from core.face_utils import has_face_encoding, get_face_encoding_info
        face_module_available = True
    except ImportError:
        face_module_available = False
    
    # Get all students for selection dropdown
    students = execute_query(
        """SELECT s.student_id, s.matric_no, s.full_name, s.program
           FROM students s
           ORDER BY s.full_name ASC""",
        fetch=True
    )
    
    # Add face registration status to each student
    if face_module_available:
        for student in students:
            student['has_face'] = has_face_encoding(student['student_id'])
            encoding_info = get_face_encoding_info(student['student_id'])
            student['face_registered_at'] = encoding_info['created_at'] if encoding_info else None
    else:
        for student in students:
            student['has_face'] = False
            student['face_registered_at'] = None
    
    return render_template('facial_registration.html', 
                         students=students,
                         face_module_available=face_module_available)


@app.route('/admin/facial-registration/process', methods=['POST'])
def process_facial_registration():
    """
    Process uploaded or captured facial image
    Requires module authentication.
    Validates, detects face, encodes, and stores in database
    """
    if not session.get('role') == 'admin':
        flash('Access denied. Admin only.', 'warning')
        return redirect(url_for('module_login'))
    try:
        from core.face_utils import process_face_image, has_face_encoding
    except ImportError as e:
        flash(f'Face recognition module not available: {str(e)}', 'danger')
        return redirect(url_for('facial_registration'))
    
    student_id = request.form.get('student_id')
    confirm_overwrite = request.form.get('confirm_overwrite') == 'true'
    capture_mode = request.form.get('capture_mode')  # 'upload' or 'webcam'
    
    if not student_id:
        flash('Please select a student.', 'warning')
        return redirect(url_for('facial_registration'))
    
    try:
        student_id = int(student_id)
    except ValueError:
        flash('Invalid student ID.', 'danger')
        return redirect(url_for('facial_registration'))
    
    # Check if student already has face encoding
    if has_face_encoding(student_id) and not confirm_overwrite:
        flash('This student already has a registered face. Please confirm overwrite.', 'warning')
        return redirect(url_for('facial_registration'))
    
    # Get student info for messages
    student = execute_query(
        "SELECT full_name, matric_no FROM students WHERE student_id = %s",
        (student_id,),
        fetch=True
    )
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('facial_registration'))
    
    student_name = student[0]['full_name']
    
    # Process based on capture mode
    if capture_mode == 'webcam':
        # Webcam capture - base64 encoded image
        image_data = request.form.get('webcam_image')
        if not image_data:
            flash('No webcam image received.', 'warning')
            return redirect(url_for('facial_registration'))
        
        success, message = process_face_image(image_data, student_id, is_base64=True)
        
    else:
        # File upload
        if 'face_image' not in request.files:
            flash('No image file uploaded.', 'warning')
            return redirect(url_for('facial_registration'))
        
        file = request.files['face_image']
        if file.filename == '':
            flash('No file selected.', 'warning')
            return redirect(url_for('facial_registration'))
        
        # Read file data
        file_data = file.read()
        success, message = process_face_image(file_data, student_id, is_base64=False, filename=file.filename)
    
    # Flash result message
    if success:
        flash(f'✓ Face registered successfully for {student_name}! {message}', 'success')
    else:
        flash(f'✗ Registration failed for {student_name}: {message}', 'danger')
    
    return redirect(url_for('facial_registration'))


@app.route('/api/students/<int:student_id>/face-status')
def get_student_face_status(student_id):
    """
    API endpoint to check if a student has registered facial data
    Requires module authentication.
    Returns JSON with face registration status
    """
    if not session.get('role') == 'admin':
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    from flask import jsonify
    
    try:
        from core.face_utils import has_face_encoding, get_face_encoding_info
        
        has_face = has_face_encoding(student_id)
        encoding_info = get_face_encoding_info(student_id)
        
        return jsonify({
            'success': True,
            'student_id': student_id,
            'has_face': has_face,
            'registered_at': encoding_info['created_at'].isoformat() if encoding_info else None,
            'updated_at': encoding_info['updated_at'].isoformat() if encoding_info else None
        })
        
    except ImportError:
        return jsonify({
            'success': False,
            'error': 'Face recognition module not available'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ============================================
# PHASE 3: LIVE ATTENDANCE ROUTES
# ============================================

@app.route('/module/sessions')
def module_sessions():
    """
    Session picker page for the facial recognition module.
    Lists all exam sessions so user can pick one for live attendance.
    """
    if not session.get('module_auth') or session.get('module_type') != 'attendance' or session.get('role') not in ['admin', 'invigilator']:
        flash('Please login to the Live Attendance module.', 'warning')
        return redirect(url_for('module_login'))
    
    user_id = session.get('user_id')
    role = session.get('role')
    
    # Filter sessions based on role
    # Admin sees all, invigilator only sees assigned sessions
    query = """
        SELECT es.session_id, es.course_name, es.start_time, es.end_time, es.venue,
               ds.session_date as exam_date, ds.session_name,
               u.full_name as invigilator_name,
               (SELECT COUNT(*) FROM attendance_logs al WHERE al.session_id = es.session_id) as total_present
        FROM exam_sessions es
        JOIN daily_sessions ds ON es.daily_session_id = ds.daily_session_id
        LEFT JOIN users u ON es.invigilator1_id = u.user_id
    """
    params = []
    if role == 'invigilator':
        query += " WHERE (es.invigilator1_id = %s OR es.invigilator2_id = %s OR es.invigilator3_id = %s)"
        params = [user_id, user_id, user_id]
        
    query += " ORDER BY ds.session_date DESC, es.start_time DESC"
    sessions_list = execute_query(query, tuple(params) if params else None, fetch=True) or []
    
    # Calculate status tags and startability
    for s in sessions_list:
        status, can_start, is_active = _get_session_status(
            s.get('exam_date'), s.get('start_time'), s.get('end_time')
        )
        s['status_tag'] = status
        s['can_start'] = can_start
        s['is_active'] = is_active
    
    return render_template('module_sessions.html', sessions=sessions_list)

@app.route('/invigilator/session/<int:session_id>/live')
def live_attendance(session_id):
    """
    Live attendance monitoring page — requires module login.
    """
    if not session.get('module_auth') or session.get('module_type') != 'attendance' or session.get('role') not in ['admin', 'invigilator']:
        flash('Please login to the Live Attendance module.', 'warning')
        return redirect(url_for('module_login'))
        
    # Get session details with daily session info
    try:
        s_id = int(session_id)
    except ValueError:
        flash('Invalid Session ID.', 'danger')
        return redirect(url_for('module_sessions'))
        
    query = """SELECT es.*, ds.session_date, ds.session_name
               FROM exam_sessions es
               JOIN daily_sessions ds ON es.daily_session_id = ds.daily_session_id
               WHERE es.session_id = %s"""
    session_info = execute_query(query, (s_id,), fetch=True)
    
    if not session_info:
        flash(f'Session {s_id} not found.', 'danger')
        return redirect(url_for('module_sessions'))
        
    # Get attendance count separately
    count_result = execute_query(
        "SELECT COUNT(*) as total FROM attendance_logs WHERE session_id = %s",
        (s_id,),
        fetch=True
    )
    
    session_data = session_info[0]
    session_data['total_present'] = count_result[0]['total'] if count_result else 0
    
    # Ensure start_time/end_time are usable datetime objects for the template
    if session_data.get('session_date'):
        st = session_data.get('start_time')
        et = session_data.get('end_time')
        
        if isinstance(st, datetime.timedelta):
            session_data['start_time'] = (datetime.datetime.min + st).time()
        
        if isinstance(et, datetime.timedelta):
            session_data['end_time'] = (datetime.datetime.min + et).time()
        elif et is None:
            # Handle None end_time if it's allowed in DB
            session_data['end_time'] = None
    
    # Add course_code alias (template uses it)
    session_data['course_code'] = session_data.get('course_name', '')
    
    # Load existing attendance records so they persist across page navigations
    from core.attendance_utils import get_session_attendance
    existing_logs = get_session_attendance(s_id)
        
    return render_template('live_attendance.html', exam_session=session_data, attendance_logs=existing_logs)


@app.route('/api/verify-face', methods=['POST'])
def verify_face():
    """
    API endpoint to verify face from video frame
    """
    if 'user_id' not in session or session.get('role') not in ['admin', 'invigilator']:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
        
    try:
        from core.face_utils import detect_faces, generate_face_encoding, get_all_face_encodings, find_best_match, decode_base64_image
        from core.attendance_utils import mark_attendance
        
        data = request.json
        image_data = data.get('image')
        session_id = data.get('session_id')
        
        if not image_data or not session_id:
            return jsonify({'success': False, 'error': 'Missing data'}), 400
            
        # 1. Decode image
        success, msg, image = decode_base64_image(image_data)
        if not success:
            return jsonify({'success': False, 'error': 'Invalid image'}), 400
            
        # 2. Detect face
        success, msg, faces = detect_faces(image)
        
        # DEBUG LOG
        import sys
        print(f"DEBUG: Detect faces: {success}, Count: {len(faces) if faces else 0}", file=sys.stderr)
        
        if not success or not faces:
            if "Multiple faces" in msg:
                return jsonify({'success': True, 'status': 'multiple_faces', 'message': 'Multiple faces in frame'}), 200
            else:
                return jsonify({'success': True, 'status': 'no_face', 'message': 'No face detected'}), 200
            
        # 3. Generate encoding for first face
        success, msg, unknown_encoding = generate_face_encoding(image, faces[0])
        if not success:
            return jsonify({'success': False, 'status': 'error', 'message': 'Encoding failed'}), 200
            
        # 4. Load known encodings (In prod, minimize this call or cache it)
        known_encodings = get_all_face_encodings()
        
        # 5. Find match
        student_id, confidence = find_best_match(unknown_encoding, known_encodings)
        
        if student_id:
            # Get student details
            student = execute_query(
                "SELECT full_name, matric_no, program FROM students WHERE student_id = %s",
                (student_id,),
                fetch=True
            )[0]
            
            # 6. Mark attendance
            success, msg, status = mark_attendance(student_id, session_id, confidence)
            
            return jsonify({
                'success': True,
                'status': 'match',
                'match_status': status, # Verified / Duplicate
                'student': student,
                'confidence': f"{confidence:.2f}"
            })
        else:
            return jsonify({
                'success': True,
                'status': 'unknown',
                'message': 'Unknown Face'
            })
            
    except Exception as e:
        print(f"Verification error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================
# PHASE 4: ATTENDANCE DASHBOARD & ANALYTICS
# ============================================

@app.route('/attendance/dashboard')
@login_required
def attendance_dashboard():
    """
    Attendance Dashboard — shows key stats and quick links.
    Accessible by admin and invigilator roles.
    """
    if session.get('role') not in ['admin', 'invigilator']:
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))

    # ---- Determine if invigilator filtering is needed ----
    user_id = session.get('user_id')
    is_invigilator = session.get('role') == 'invigilator'
    
    # ---- Stat queries ----
    total_students = execute_query(
        "SELECT COUNT(*) as c FROM students", fetch=True
    )[0]['c']

    if is_invigilator:
        total_sessions = execute_query(
            "SELECT COUNT(*) as c FROM exam_sessions WHERE (invigilator1_id = %s OR invigilator2_id = %s OR invigilator3_id = %s)",
            (user_id, user_id, user_id), fetch=True
        )[0]['c']
        total_present = execute_query(
            "SELECT COUNT(*) as c FROM attendance_logs al JOIN exam_sessions es ON al.session_id = es.session_id WHERE al.status='Present' AND (es.invigilator1_id = %s OR es.invigilator2_id = %s OR es.invigilator3_id = %s)",
            (user_id, user_id, user_id), fetch=True
        )[0]['c']
        avg_confidence = execute_query(
            "SELECT ROUND(AVG(al.confidence_level)*100, 1) as avg_conf FROM attendance_logs al JOIN exam_sessions es ON al.session_id = es.session_id WHERE al.confidence_level IS NOT NULL AND (es.invigilator1_id = %s OR es.invigilator2_id = %s OR es.invigilator3_id = %s)",
            (user_id, user_id, user_id), fetch=True
        )[0]['avg_conf'] or 0
        total_logs = execute_query(
            "SELECT COUNT(*) as c FROM attendance_logs al JOIN exam_sessions es ON al.session_id = es.session_id WHERE (es.invigilator1_id = %s OR es.invigilator2_id = %s OR es.invigilator3_id = %s)",
            (user_id, user_id, user_id), fetch=True
        )[0]['c']
        recent_logs = execute_query(
            """SELECT al.*, s.full_name, s.matric_no, es.course_name
               FROM attendance_logs al
               JOIN students s ON al.student_id = s.student_id
               JOIN exam_sessions es ON al.session_id = es.session_id
               WHERE (es.invigilator1_id = %s OR es.invigilator2_id = %s OR es.invigilator3_id = %s)
               ORDER BY al.timestamp DESC LIMIT 10""",
            (user_id, user_id, user_id), fetch=True
        )
    else:
        total_sessions = execute_query(
            "SELECT COUNT(*) as c FROM exam_sessions", fetch=True
        )[0]['c']
        total_present = execute_query(
            "SELECT COUNT(*) as c FROM attendance_logs WHERE status='Present'", fetch=True
        )[0]['c']
        avg_confidence = execute_query(
            "SELECT ROUND(AVG(confidence_level)*100, 1) as avg_conf FROM attendance_logs WHERE confidence_level IS NOT NULL",
            fetch=True
        )[0]['avg_conf'] or 0
        total_logs = execute_query(
            "SELECT COUNT(*) as c FROM attendance_logs", fetch=True
        )[0]['c']
        recent_logs = execute_query(
            """SELECT al.*, s.full_name, s.matric_no, es.course_name
               FROM attendance_logs al
               JOIN students s ON al.student_id = s.student_id
               JOIN exam_sessions es ON al.session_id = es.session_id
               ORDER BY al.timestamp DESC LIMIT 10""",
            fetch=True
        )

    return render_template('attendance_dashboard.html',
        total_students=total_students,
        total_sessions=total_sessions,
        total_present=total_present,
        avg_confidence=avg_confidence,
        total_logs=total_logs,
        recent_logs=recent_logs
    )


@app.route('/attendance/records')
@login_required
def attendance_records():
    """
    Attendance Records — filterable table of all attendance logs.
    Supports filtering by session_id, date, and search query.
    """
    if session.get('role') not in ['admin', 'invigilator']:
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))

    # Get filter params
    selected_session = request.args.get('session_id', '')
    selected_date = request.args.get('date', '')
    search_query = request.args.get('q', '')
    
    user_id = session.get('user_id')
    is_invigilator = session.get('role') == 'invigilator'

    # Build dynamic query
    query = """
        SELECT al.log_id, al.timestamp, al.confidence_level, al.status,
               s.student_id, s.full_name, s.matric_no,
               es.session_id, es.course_name,
               ds.session_date, ds.session_name
        FROM attendance_logs al
        JOIN students s ON al.student_id = s.student_id
        JOIN exam_sessions es ON al.session_id = es.session_id
        JOIN daily_sessions ds ON es.daily_session_id = ds.daily_session_id
        WHERE 1=1
    """
    params = []
    
    # Invigilators only see their assigned sessions
    if is_invigilator:
        query += " AND (es.invigilator1_id = %s OR es.invigilator2_id = %s OR es.invigilator3_id = %s)"
        params.extend([user_id, user_id, user_id])

    if selected_session:
        query += " AND al.session_id = %s"
        params.append(int(selected_session))

    if selected_date:
        query += " AND DATE(ds.session_date) = %s"
        params.append(selected_date)

    if search_query:
        query += " AND (s.full_name LIKE %s OR s.matric_no LIKE %s)"
        like = f"%{search_query}%"
        params.extend([like, like])

    query += " ORDER BY al.timestamp DESC"
    records = execute_query(query, tuple(params), fetch=True)

    # Get session list for dropdown — invigilators only see their assigned sessions
    if is_invigilator:
        sessions_list = execute_query(
            """SELECT es.session_id, es.course_name, ds.session_date, ds.session_name
               FROM exam_sessions es
               JOIN daily_sessions ds ON es.daily_session_id = ds.daily_session_id
               WHERE (es.invigilator1_id = %s OR es.invigilator2_id = %s OR es.invigilator3_id = %s)
               ORDER BY ds.session_date DESC""",
            (user_id, user_id, user_id), fetch=True
        )
    else:
        sessions_list = execute_query(
            """SELECT es.session_id, es.course_name, ds.session_date, ds.session_name
               FROM exam_sessions es
               JOIN daily_sessions ds ON es.daily_session_id = ds.daily_session_id
               ORDER BY ds.session_date DESC""",
            fetch=True
        )

    return render_template('attendance_records.html',
        records=records,
        sessions_list=sessions_list,
        selected_session=selected_session,
        selected_date=selected_date,
        search_query=search_query
    )


@app.route('/attendance/records/export')
@login_required
def export_attendance_csv():
    """
    CSV Export — download attendance records as a CSV file.
    Supports same filters as attendance_records page.
    Admin can export all; invigilator can only export assigned sessions.
    """
    import csv
    import io

    user_id = session.get('user_id')
    role = session.get('role')
    
    if role not in ['admin', 'invigilator']:
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))

    selected_session = request.args.get('session_id', '')
    selected_date = request.args.get('date', '')

    # Build dynamic query
    query = """
        SELECT s.student_id, s.full_name, s.matric_no,
               es.course_name, ds.session_date, ds.session_name,
               al.status, al.timestamp, al.confidence_level
        FROM attendance_logs al
        JOIN students s ON al.student_id = s.student_id
        JOIN exam_sessions es ON al.session_id = es.session_id
        JOIN daily_sessions ds ON es.daily_session_id = ds.daily_session_id
        WHERE 1=1
    """
    params = []

    # Access control: Invigilators only see their assigned sessions
    if role == 'invigilator':
        query += " AND (es.invigilator1_id = %s OR es.invigilator2_id = %s OR es.invigilator3_id = %s)"
        params.extend([user_id, user_id, user_id])

    if selected_session:
        query += " AND al.session_id = %s"
        params.append(int(selected_session))
    if selected_date:
        query += " AND DATE(ds.session_date) = %s"
        params.append(selected_date)

    query += " ORDER BY al.timestamp DESC"
    rows = execute_query(query, tuple(params), fetch=True) or []

    # Generate filename
    filename = "attendance_report.csv"
    if selected_session and rows:
        # Use course name for specific session export
        course = rows[0]['course_name'].replace(' ', '_').lower()
        filename = f"attendance_{course}.csv"

    # Build CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Student ID', 'Student Name', 'Matric No',
        'Exam Session', 'Session Date', 'Session Name',
        'Status', 'Timestamp', 'Confidence Level'
    ])
    for r in rows:
        writer.writerow([
            r['student_id'], r['full_name'], r['matric_no'],
            r['course_name'], r['session_date'], r['session_name'],
            r['status'], r['timestamp'],
            f"{r['confidence_level']:.2f}" if r['confidence_level'] else 'N/A'
        ])

    from flask import Response
    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )


@app.route('/attendance/absent/<int:session_id>')
@login_required
def absent_students(session_id):
    """
    Absent Students — lists students who have no attendance log
    for the given exam session.
    """
    if session.get('role') not in ['admin', 'invigilator']:
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))

    # Get session info
    exam = execute_query(
        """SELECT es.*, ds.session_date, ds.session_name
           FROM exam_sessions es
           JOIN daily_sessions ds ON es.daily_session_id = ds.daily_session_id
           WHERE es.session_id = %s""",
        (session_id,), fetch=True
    )
    if not exam:
        flash('Session not found.', 'danger')
        return redirect(url_for('attendance_records'))
    
    # Invigilators can only view absent students for their assigned sessions
    if session.get('role') == 'invigilator' and session.get('user_id') not in [exam[0].get('invigilator1_id'), exam[0].get('invigilator2_id'), exam[0].get('invigilator3_id')]:
        flash('Access denied. This session is not assigned to you.', 'danger')
        return redirect(url_for('attendance_records'))

    # Filter absent students by the course (program) assigned to this session
    exam_program = exam[0].get('program')
    
    if exam_program:
        # Only show students enrolled in the same program as the exam
        absent = execute_query(
            """SELECT s.student_id, s.matric_no, s.full_name, s.program
               FROM students s
               WHERE s.program = %s
                 AND s.student_id NOT IN (
                     SELECT al.student_id FROM attendance_logs al
                     WHERE al.session_id = %s
                 )
               ORDER BY s.full_name ASC""",
            (exam_program, session_id), fetch=True
        )
        
        present_count = execute_query(
            """SELECT COUNT(*) as c FROM attendance_logs al
               JOIN students s ON al.student_id = s.student_id
               WHERE al.session_id = %s AND s.program = %s""",
            (session_id, exam_program), fetch=True
        )[0]['c']
        
        total_enrolled = execute_query(
            "SELECT COUNT(*) as c FROM students WHERE program = %s",
            (exam_program,), fetch=True
        )[0]['c']
    else:
        # No course assigned — show empty list with a prompt
        absent = []
        present_count = 0
        total_enrolled = 0

    return render_template('absent_students.html',
        exam=exam[0],
        absent_students=absent,
        present_count=present_count,
        total_students=total_enrolled,
        exam_program=exam_program
    )


# ============================================
# ERROR HANDLERS
# ============================================

@app.errorhandler(404)
def page_not_found(e):
    """Handle 404 errors"""
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(e):
    """Handle 500 errors"""
    return render_template('500.html'), 500

# ============================================
# RUN APPLICATION
# ============================================

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
