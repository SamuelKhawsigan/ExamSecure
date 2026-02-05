"""
Fix password hashes in database
Run this script to update the default account passwords
"""
from werkzeug.security import generate_password_hash
from db import execute_query

def fix_passwords():
    """Update password hashes for default accounts"""
    
    # Generate correct password hashes
    admin_hash = generate_password_hash('admin123')
    invigilator_hash = generate_password_hash('invigi123')
    
    print("Updating password hashes...")
    
    # Update admin password
    execute_query(
        "UPDATE users SET password_hash = %s WHERE email = %s",
        (admin_hash, 'admin@examsecure.edu')
    )
    print("✓ Admin password updated")
    
    # Update invigilator password
    execute_query(
        "UPDATE users SET password_hash = %s WHERE email = %s",
        (invigilator_hash, 'john.smith@examsecure.edu')
    )
    print("✓ Invigilator password updated")
    
    # Verify
    users = execute_query("SELECT user_id, full_name, email, role FROM users", fetch=True)
    print("\nCurrent users in database:")
    for user in users:
        print(f"  - {user['full_name']} ({user['email']}) - Role: {user['role']}")
    
    print("\n✅ Password fix complete!")
    print("\nYou can now login with:")
    print("  Admin: admin@examsecure.edu / admin123")
    print("  Invigilator: john.smith@examsecure.edu / invigi123")

if __name__ == "__main__":
    fix_passwords()
