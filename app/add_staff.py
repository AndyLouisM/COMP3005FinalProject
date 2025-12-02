import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from models.models import User, Trainer, AdministrativeStaff

def create_staff():
    db = SessionLocal()
    print("\n" + "="*60)
    print(f"||{'ADD STAFF MEMBER':^56}||")
    print("="*60)
    
    print("1. Trainer")
    print("2. Admin")
    choice = input(">> Choice: ")

    if choice not in ['1', '2']:
        print(">>> Bad choice.")
        return

    name = input(">> Name: ")
    email = input(">> Email: ")
    password = input(">> Password: ")

    # Check if email exists
    if db.query(User).filter(User.email == email).first():
        print(">>> Error: Email used.")
        return

    role = 'trainer' if choice == '1' else 'admin'
    
    # Create User
    new_user = User(name=name, email=email, password_hash=password, role=role)
    db.add(new_user)
    db.commit()

    if role == 'trainer':
        spec = input(">> Specification (example, Yoga, Zumba, weight training, etc.): ")
        new_trainer = Trainer(trainer_id=new_user.user_id, specialization=spec)
        db.add(new_trainer)
        print(f"\n>>> SUCCESS: Trainer {name} added.")
    else:
        new_admin = AdministrativeStaff(admin_id=new_user.user_id)
        db.add(new_admin)
        print(f"\n>>> SUCCESS: Admin {name} added.")

    db.commit()
    db.close()
    print("="*60 + "\n")

if __name__ == "__main__":
    create_staff()
