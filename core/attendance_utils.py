"""
ExamSecure Phase 3 - Attendance Utilities
Handles attendance logging, duplicate checks, and session statistics.
"""
from .db import execute_query
import datetime

def mark_attendance(student_id, session_id, confidence_level):
    """
    Mark a student as present for a specific exam session.
    
    Args:
        student_id (int): ID of the student
        session_id (int): ID of the exam session
        confidence_level (float): Confidence score of the face match
        
    Returns:
        tuple: (success (bool), message (str), status (str))
    """
    try:
        # Check if already marked
        if is_student_marked_present(student_id, session_id):
            return True, "Student already marked present.", "Duplicate"
            
        # Insert attendance record
        query = """
        INSERT INTO attendance_logs (student_id, session_id, confidence_level, status)
        VALUES (%s, %s, %s, 'Present')
        """
        execute_query(query, (student_id, session_id, confidence_level))
        
        return True, "Attendance marked successfully.", "Verified"
        
    except Exception as e:
        return False, f"Error marking attendance: {str(e)}", "Error"

def is_student_marked_present(student_id, session_id):
    """
    Check if a student is already marked present for a session.
    """
    query = """
    SELECT log_id FROM attendance_logs 
    WHERE student_id = %s AND session_id = %s
    """
    result = execute_query(query, (student_id, session_id), fetch=True)
    return len(result) > 0

def get_session_attendance(session_id):
    """
    Get list of all students marked present for a session.
    Returns list of dicts with student details and timestamp.
    """
    query = """
    SELECT 
        al.timestamp, 
        s.full_name, 
        s.matric_no, 
        s.program
    FROM attendance_logs al
    JOIN students s ON al.student_id = s.student_id
    WHERE al.session_id = %s
    ORDER BY al.timestamp DESC
    """
    return execute_query(query, (session_id,), fetch=True)

def get_attendance_stats(session_id):
    """
    Get summary statistics for a session's attendance.
    """
    query = """
    SELECT COUNT(*) as total_present 
    FROM attendance_logs 
    WHERE session_id = %s AND status = 'Present'
    """
    result = execute_query(query, (session_id,), fetch=True)
    return result[0] if result else {'total_present': 0}
