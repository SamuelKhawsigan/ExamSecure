"""
ExamSecure Phase 3 Migration Script
add_attendance_logs_table.py

Adds the `attendance_logs` table to the database for tracking student attendance.
"""
from db import execute_query

def migrate():
    print("Starting Phase 3 Migration...")
    
    # SQL to create attendance_logs table
    # Adding status ENUM, confidence level, and unique constraint to prevent duplicates
    # Also added indexes for faster queries on session+status
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS attendance_logs (
        log_id INT AUTO_INCREMENT PRIMARY KEY,
        student_id INT NOT NULL,
        session_id INT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        confidence_level FLOAT,
        status ENUM('Present', 'Unverified') DEFAULT 'Present',
        UNIQUE KEY unique_attendance (student_id, session_id),
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
        FOREIGN KEY (session_id) REFERENCES exam_sessions(session_id) ON DELETE CASCADE,
        INDEX idx_session_status (session_id, status)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """
    
    try:
        print("Creating attendance_logs table...")
        # We need to execute a raw query here. The db.execute_query wrapper is fine.
        execute_query(create_table_sql, fetch=False)
        print("✅ attendance_logs table created successfully.")
        
        print("\nPhase 3 Migration Complete!")
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False

if __name__ == "__main__":
    migrate()
