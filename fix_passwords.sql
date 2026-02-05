-- Fix password hashes for default accounts
-- Run this in phpMyAdmin SQL tab or via command line

USE examsecure_db;

-- Update Admin password (admin123)
UPDATE users 
SET password_hash = 'scrypt:32768:8:1$sjWdgFtwVRAMSX8Z$c3798565ff890b118d58610f6b673601dce9437a904c25b656459ff83300ee2cf03ee272ac2d8d0fb3d5c6ee26f5cdc67a9e830d2a492e81c6bf8ba034eae1ee'
WHERE email = 'admin@examsecure.edu';

-- Update Invigilator password (invigi123)
UPDATE users 
SET password_hash = 'scrypt:32768:8:1$OdEF20GWjb5q4Kcy$f4a75c4701ae190a42a547c1fd4e68ef5741339528a993632489f7103d86afc14645d1c07c6205c714d2a70deeb9f15f1ab4b90cadd97fb1f6eb60ec'
WHERE email = 'john.smith@examsecure.edu';

-- Verify the update
SELECT user_id, full_name, email, role FROM users;
