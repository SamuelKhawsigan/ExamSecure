"""
ExamSecure Phase 4 Migration Script
Creates the feedback table for the feedback module.
"""
from db import execute_query

def migrate():
    print("Starting Phase 4 Migration...")
    
    create_feedback_sql = """
    CREATE TABLE IF NOT EXISTS feedback (
        feedback_id INT AUTO_INCREMENT PRIMARY KEY,
        student_id INT,
        message TEXT NOT NULL,
        rating INT NOT NULL CHECK (rating >= 1 AND rating <= 5),
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
        INDEX idx_student_feedback (student_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """
    
    try:
        print("Creating feedback table...")
        execute_query(create_feedback_sql, fetch=False)
        print("✅ feedback table created successfully.")
        print("\nPhase 4 Migration Complete!")
        return True
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False

if __name__ == "__main__":
    migrate()
