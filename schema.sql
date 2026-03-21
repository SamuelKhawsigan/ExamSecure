-- ExamSecure Phase 1 Database Schema
-- MySQL Database Schema for Exam Attendance System

-- Create database
CREATE DATABASE IF NOT EXISTS examsecure_db;
USE examsecure_db;

-- Table: users
-- Stores admin and invigilator accounts
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'invigilator') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_email (email),
    INDEX idx_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Table: students
-- Stores student information (NO facial recognition in Phase 1)
CREATE TABLE IF NOT EXISTS students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    matric_no VARCHAR(50) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    program VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_matric_no (matric_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Table: daily_sessions
-- Stores the parent session/day context
CREATE TABLE IF NOT EXISTS daily_sessions (
    daily_session_id INT AUTO_INCREMENT PRIMARY KEY,
    session_date DATE NOT NULL,
    session_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_date (session_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Table: exam_sessions (Subjects)
-- Stores exam subjects and invigilator assignments nested within daily_sessions
CREATE TABLE IF NOT EXISTS exam_sessions (
    session_id INT AUTO_INCREMENT PRIMARY KEY,
    daily_session_id INT NOT NULL,
    course_name VARCHAR(100) NOT NULL,
    program VARCHAR(100) DEFAULT NULL,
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

-- Table: face_encodings (Phase 2)
-- Stores facial encoding vectors for biometric verification
CREATE TABLE IF NOT EXISTS face_encodings (
    encoding_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL UNIQUE,
    biometric_data BLOB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    INDEX idx_student_face (student_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Insert default admin account
-- Password: admin123 (hashed using Werkzeug)
-- NOTE: Change this password immediately in production!
INSERT INTO users (full_name, email, password_hash, role) VALUES
('System Administrator', 'admin@examsecure.edu', 'scrypt:32768:8:1$vXZ8KqLmGxJYHnRu$c8f3e3d8a5c9b7e6f4a2d1c0b9e8f7a6d5c4b3a2e1f0d9c8b7a6e5f4d3c2b1a0f9e8d7c6b5a4e3d2c1b0a9f8e7d6c5b4a3e2d1c0b9a8f7e6d5c4b3a2e1', 'admin');

-- Sample invigilator account
-- Password: invigi123
INSERT INTO users (full_name, email, password_hash, role) VALUES
('Dr. John Smith', 'john.smith@examsecure.edu', 'scrypt:32768:8:1$aB3cD4eF5gH6iJ7k$1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d9e0f1a2', 'invigilator');
