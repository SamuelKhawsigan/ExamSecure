"""
Migration script to update the database for the new nested session structure:
Daily Sessions -> Exam Subjects (exam_sessions table)
"""
from db import get_db_connection

def run_migration():
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to DB")
        return
        
    try:
        cursor = conn.cursor()
        
        # Disable foreign key checks temporarily to drop tables
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        
        # Drop dependent tables first
        cursor.execute("DROP TABLE IF EXISTS attendance_logs")
        cursor.execute("DROP TABLE IF EXISTS exam_sessions")
        # Ensure daily_sessions dropped if it exists from older runs
        cursor.execute("DROP TABLE IF EXISTS daily_sessions")
        
        # Re-enable foreign key checks
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
        
        # Create Daily Sessions Table
        cursor.execute("""
        CREATE TABLE daily_sessions (
            daily_session_id INT AUTO_INCREMENT PRIMARY KEY,
            session_date DATE NOT NULL,
            session_name VARCHAR(100) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)
        
        # Create Exam Sessions (Subjects) Table
        cursor.execute("""
        CREATE TABLE exam_sessions (
            session_id INT AUTO_INCREMENT PRIMARY KEY,
            daily_session_id INT NOT NULL,
            course_name VARCHAR(100) NOT NULL,
            start_time TIME NOT NULL,
            end_time TIME NOT NULL,
            venue VARCHAR(100) NOT NULL,
            invigilator_id INT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (daily_session_id) REFERENCES daily_sessions(daily_session_id) ON DELETE CASCADE,
            FOREIGN KEY (invigilator_id) REFERENCES users(user_id) ON DELETE SET NULL,
            INDEX idx_invigilator (invigilator_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)
        
        # Create Attendance Logs (Phase 3 format)
        cursor.execute("""
        CREATE TABLE attendance_logs (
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
        """)
        
        conn.commit()
        print("✅ Database successfully migrated to Daily Sessions -> Exam Subjects structural format.")
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    run_migration()
