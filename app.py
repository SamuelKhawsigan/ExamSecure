"""
ExamSecure - Phase 1 Main Application
Flask application for exam attendance system
"""
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
from config import Config
from db import execute_query
import datetime

app = Flask(__name__)
app.config.from_object(Config)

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
    
    # Get recent exam sessions
    recent_sessions = execute_query(
        """SELECT es.*, u.full_name as invigilator_name 
           FROM exam_sessions es 
           LEFT JOIN users u ON es.invigilator_id = u.user_id 
           ORDER BY es.exam_date DESC LIMIT 5""", 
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
    
    # Get assigned exam sessions
    assigned_sessions = execute_query(
        """SELECT * FROM exam_sessions 
           WHERE invigilator_id = %s 
           ORDER BY exam_date ASC""",
        (user_id,),
        fetch=True
    )
    
    return render_template('invigilator_dashboard.html', 
                         assigned_sessions=assigned_sessions,
                         now=datetime.datetime.now())

# ============================================
# STUDENT MANAGEMENT ROUTES (ADMIN ONLY)
# ============================================

@app.route('/admin/students')
@admin_required
def manage_students():
    """List all students"""
    students = execute_query("SELECT * FROM students ORDER BY full_name ASC", fetch=True)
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
    
    return render_template('add_student.html')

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
    
    return render_template('edit_student.html', student=student[0])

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
    """List all exam sessions"""
    sessions = execute_query(
        """SELECT es.*, u.full_name as invigilator_name 
           FROM exam_sessions es 
           LEFT JOIN users u ON es.invigilator_id = u.user_id 
           ORDER BY es.exam_date DESC""",
        fetch=True
    )
    return render_template('manage_sessions.html', sessions=sessions)

@app.route('/admin/sessions/add', methods=['GET', 'POST'])
@admin_required
def add_session():
    """Add new exam session"""
    if request.method == 'POST':
        course_name = request.form.get('course_name')
        exam_date = request.form.get('exam_date')
        venue = request.form.get('venue')
        invigilator_id = request.form.get('invigilator_id')
        
        # Convert empty string to None for optional invigilator
        if invigilator_id == '':
            invigilator_id = None
        
        query = """INSERT INTO exam_sessions (course_name, exam_date, venue, invigilator_id) 
                   VALUES (%s, %s, %s, %s)"""
        result = execute_query(query, (course_name, exam_date, venue, invigilator_id))
        
        if result:
            flash(f'Exam session for {course_name} added successfully!', 'success')
            return redirect(url_for('manage_sessions'))
        else:
            flash('Error adding exam session.', 'danger')
    
    # Get list of invigilators for dropdown
    invigilators = execute_query("SELECT user_id, full_name FROM users WHERE role = 'invigilator'", fetch=True)
    return render_template('add_session.html', invigilators=invigilators)

@app.route('/admin/sessions/edit/<int:session_id>', methods=['GET', 'POST'])
@admin_required
def edit_session(session_id):
    """Edit existing exam session"""
    if request.method == 'POST':
        course_name = request.form.get('course_name')
        exam_date = request.form.get('exam_date')
        venue = request.form.get('venue')
        invigilator_id = request.form.get('invigilator_id')
        
        # Convert empty string to None
        if invigilator_id == '':
            invigilator_id = None
        
        query = """UPDATE exam_sessions 
                   SET course_name = %s, exam_date = %s, venue = %s, invigilator_id = %s 
                   WHERE session_id = %s"""
        execute_query(query, (course_name, exam_date, venue, invigilator_id, session_id))
        
        flash('Exam session updated successfully!', 'success')
        return redirect(url_for('manage_sessions'))
    
    # Get session data
    exam_session = execute_query("SELECT * FROM exam_sessions WHERE session_id = %s", (session_id,), fetch=True)
    if not exam_session:
        flash('Exam session not found.', 'danger')
        return redirect(url_for('manage_sessions'))
    
    # Get list of invigilators
    invigilators = execute_query("SELECT user_id, full_name FROM users WHERE role = 'invigilator'", fetch=True)
    return render_template('edit_session.html', session=exam_session[0], invigilators=invigilators)

@app.route('/admin/sessions/delete/<int:session_id>', methods=['POST'])
@admin_required
def delete_session(session_id):
    """Delete exam session"""
    execute_query("DELETE FROM exam_sessions WHERE session_id = %s", (session_id,))
    flash('Exam session deleted successfully!', 'success')
    return redirect(url_for('manage_sessions'))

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
