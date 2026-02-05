"""
Quick Setup Script for ExamSecure
Helps with initial setup and password generation
"""
from werkzeug.security import generate_password_hash
import secrets

def generate_secret_key():
    """Generate a secure secret key for Flask"""
    return secrets.token_hex(32)

def hash_password(password):
    """Generate password hash for a given password"""
    return generate_password_hash(password)

def main():
    print("=" * 60)
    print("ExamSecure Phase 1 - Setup Helper")
    print("=" * 60)
    print()
    
    # Generate secret key
    print("1. Flask Secret Key (add to .env):")
    print(f"   SECRET_KEY={generate_secret_key()}")
    print()
    
    # Show default credentials
    print("2. Default Accounts:")
    print("   Admin:")
    print("   - Email: admin@examsecure.edu")
    print("   - Password: admin123")
    print()
    print("   Invigilator:")
    print("   - Email: john.smith@examsecure.edu")
    print("   - Password: invigi123")
    print()
    
    # Offer to generate new password hashes
    print("3. Generate Custom Password Hash:")
    choice = input("   Would you like to generate a new password hash? (y/n): ")
    if choice.lower() == 'y':
        password = input("   Enter password: ")
        hashed = hash_password(password)
        print(f"   Hash: {hashed}")
        print()
    
    print("=" * 60)
    print("Next Steps:")
    print("1. Copy .env.example to .env")
    print("2. Update .env with your MySQL credentials")
    print("3. Run: python db.py (to initialize database)")
    print("4. Run: python app.py (to start the application)")
    print("=" * 60)

if __name__ == "__main__":
    main()
