"""
Phase 2 Database Migration Script
Adds face_encodings table to existing database
Run this script to update an existing database with Phase 2 schema
"""
from db import get_db_connection
from mysql.connector import Error

def migrate_phase2():
    """Add face_encodings table for Phase 2 facial registration"""
    connection = get_db_connection()
    if not connection:
        print("Failed to connect to database")
        return False
    
    try:
        cursor = connection.cursor()
        
        # Create face_encodings table
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS face_encodings (
            encoding_id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL UNIQUE,
            biometric_data BLOB NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            INDEX idx_student_face (student_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
        
        cursor.execute(create_table_sql)
        connection.commit()
        
        print("✓ Phase 2 migration completed successfully!")
        print("  - face_encodings table created")
        
        cursor.close()
        connection.close()
        return True
        
    except Error as e:
        print(f"Migration error: {e}")
        return False

if __name__ == "__main__":
    migrate_phase2()
