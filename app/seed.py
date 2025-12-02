import sys
import os
import datetime
from datetime import timedelta
from sqlalchemy import text

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base, engine, SessionLocal
from models.models import User, Member, Trainer, AdministrativeStaff, Room, GroupClass, Billing, TrainerAvailability, HealthMetric, PersonalTrainingSession, MemberClassEnrollment

def seed_data():
    #Add sample data
    db = SessionLocal()

    # Clear old data
    db.query(Billing).delete()
    db.query(MemberClassEnrollment).delete() if 'MemberClassEnrollment' in globals() else None 
    db.query(GroupClass).delete()
    db.query(TrainerAvailability).delete()
    db.query(PersonalTrainingSession).delete() if 'PersonalTrainingSession' in globals() else None
    db.query(HealthMetric).delete()
    db.query(Room).delete()
    db.query(AdministrativeStaff).delete()
    db.query(Trainer).delete()
    db.query(Member).delete()
    db.query(User).delete()
    
    # Sample Data
    
    # Users
    user1 = User(name='John Smith', email='john@email.com', password_hash='pass1', role='member')
    user2 = User(name='Sarah Connor', email='sarah@email.com', password_hash='pass2', role='member')
    user3 = User(name='Mike Ross', email='mike@email.com', password_hash='pass3', role='member')
    user4 = User(name='Coach Carter', email='coach@email.com', password_hash='pass4', role='trainer')
    user5 = User(name='Rocky Balboa', email='rocky@email.com', password_hash='pass5', role='trainer')
    user6 = User(name='Admin Guy', email='admin@email.com', password_hash='pass6', role='admin')
    
    db.add_all([user1, user2, user3, user4, user5, user6])
    db.commit()

    # Details
    member1 = Member(member_id=user1.user_id, date_of_birth=datetime.date(1995, 5, 10), fitness_goal='Lose 10kg.')
    member2 = Member(member_id=user2.user_id, date_of_birth=datetime.date(1988, 11, 22), fitness_goal='Run a marathon.')
    member3 = Member(member_id=user3.user_id)
    trainer1 = Trainer(trainer_id=user4.user_id, specialization='Yoga and Pilates')
    trainer2 = Trainer(trainer_id=user5.user_id, specialization='Weightlifting')
    admin1 = AdministrativeStaff(admin_id=user6.user_id)
    
    db.add_all([member1, member2, member3, trainer1, trainer2, admin1])
    
    # Health Metrics
    metric1 = HealthMetric(member_id=member1.member_id, metric_type='Weight', value=85.5, date_recorded=datetime.date(2025, 1, 15))
    metric2 = HealthMetric(member_id=member1.member_id, metric_type='Weight', value=84.0, date_recorded=datetime.date(2025, 2, 15))
    metric3 = HealthMetric(member_id=member1.member_id, metric_type='Heart Rate', value=72.0, date_recorded=datetime.date(2025, 2, 20))
    
    db.add_all([metric1, metric2, metric3])

    # Rooms
    room1 = Room(room_name='Yoga Studio', capacity=20)
    room2 = Room(room_name='Weight Room', capacity=15)
    
    db.add_all([room1, room2])
    
    # Trainer Availability (so booking works)
    # Coach Carter (Yoga) Mon/Wed/Fri 9-5
    avail1 = TrainerAvailability(trainer_id=trainer1.trainer_id, day_of_week='Monday', start_time='09:00', end_time='17:00')
    avail2 = TrainerAvailability(trainer_id=trainer1.trainer_id, day_of_week='Wednesday', start_time='09:00', end_time='17:00')
    avail3 = TrainerAvailability(trainer_id=trainer1.trainer_id, day_of_week='Friday', start_time='09:00', end_time='17:00')
    
    # Rocky (Weights) Tue/Thu 10-6
    avail4 = TrainerAvailability(trainer_id=trainer2.trainer_id, day_of_week='Tuesday', start_time='10:00', end_time='18:00')
    avail5 = TrainerAvailability(trainer_id=trainer2.trainer_id, day_of_week='Thursday', start_time='10:00', end_time='18:00')

    db.add_all([avail1, avail2, avail3, avail4, avail5])

    # Classes (Scheduled in the future so they show up)
    now = datetime.datetime.now()
    future_date_1 = now + timedelta(days=2) # 2 days from now
    future_date_2 = now + timedelta(days=3)
    
    # Set specific times for the classes
    schedule1 = future_date_1.replace(hour=9, minute=30, second=0, microsecond=0)
    schedule2 = future_date_2.replace(hour=18, minute=0, second=0, microsecond=0)

    class1 = GroupClass(name='Morning Yoga', trainer_id=trainer1.trainer_id, room_id=room1.room_id, schedule=schedule1, capacity=15)
    class2 = GroupClass(name='Advanced Weightlifting', trainer_id=trainer2.trainer_id, room_id=room2.room_id, schedule=schedule2, capacity=10)

    db.add_all([class1, class2])
    
    # Billing
    billing1 = Billing(member_id=member1.member_id, amount=50.00, due_date=(now + timedelta(days=30)).date(), status='unpaid')
    billing2 = Billing(member_id=member2.member_id, amount=50.00, due_date=(now - timedelta(days=5)).date(), status='paid', payment_date=(now - timedelta(days=6)).date())

    db.add_all([billing1, billing2])

    db.commit()
    db.close()
    print(">>> Data seeded.")

def create_advanced_sql_features():
    #Loads SQL views, triggers, and indexes for PostgreSQL
    
    # SQL for the view
    view_sql = """
    CREATE OR REPLACE VIEW PublicClassSchedule AS
    SELECT 
        gc.name as ClassName,
        u.name as TrainerName,
        r.room_name as Room,
        gc.schedule as Schedule
    FROM group_classes gc
    JOIN trainers t ON gc.trainer_id = t.trainer_id
    JOIN users u ON t.trainer_id = u.user_id
    JOIN rooms r ON gc.room_id = r.room_id;
    """
    
    # SQL for the trigger function and the trigger itself
    trigger_function_sql = """
    CREATE OR REPLACE FUNCTION check_room_booking_conflict()
    RETURNS TRIGGER AS $$
    BEGIN
        -- Check for a conflicting session in personal_training_sessions
        IF EXISTS (
            SELECT 1
            FROM personal_training_sessions
            WHERE room_id = NEW.room_id
              AND session_time >= (NEW.session_time - INTERVAL '59 minutes')
              AND session_time <= (NEW.session_time + INTERVAL '59 minutes')
        ) THEN
            RAISE EXCEPTION 'Room is already booked for a personal session at this time';
        END IF;

        -- Check for a conflicting class in group_classes
        IF EXISTS (
            SELECT 1
            FROM group_classes
            WHERE room_id = NEW.room_id
              AND schedule >= (NEW.schedule - INTERVAL '59 minutes')
              AND schedule <= (NEW.schedule + INTERVAL '59 minutes')
        ) THEN
            RAISE EXCEPTION 'Room is already booked for a group class at this time';
        END IF;
        
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """
    
    drop_trigger_sql = "DROP TRIGGER IF EXISTS prevent_double_booking_sessions ON personal_training_sessions;"
    create_trigger_sql = """
    CREATE TRIGGER prevent_double_booking_sessions
    BEFORE INSERT ON personal_training_sessions
    FOR EACH ROW
    EXECUTE FUNCTION check_room_booking_conflict();
    """
    
    # SQL for creating indexes on commonly queried columns
    index_sql = """
    -- Index on user email for faster login queries
    CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
    
    -- Index on user role for filtering by role
    CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
    
    -- Index on session times for scheduling queries
    CREATE INDEX IF NOT EXISTS idx_personal_sessions_time ON personal_training_sessions(session_time);
    CREATE INDEX IF NOT EXISTS idx_group_classes_schedule ON group_classes(schedule);
    
    -- Index on trainer availability for booking queries
    CREATE INDEX IF NOT EXISTS idx_trainer_availability_day ON trainer_availability(day_of_week);
    
    -- Index on foreign keys for faster joins
    CREATE INDEX IF NOT EXISTS idx_members_user_id ON members(member_id);
    CREATE INDEX IF NOT EXISTS idx_trainers_user_id ON trainers(trainer_id);
    CREATE INDEX IF NOT EXISTS idx_sessions_member ON personal_training_sessions(member_id);
    CREATE INDEX IF NOT EXISTS idx_sessions_trainer ON personal_training_sessions(trainer_id);
    CREATE INDEX IF NOT EXISTS idx_enrollments_member ON member_class_enrollments(member_id);
    CREATE INDEX IF NOT EXISTS idx_enrollments_class ON member_class_enrollments(class_id);
    """

    with engine.begin() as connection:
        print(">>> Creating view...")
        connection.execute(text(view_sql))
        
        print(">>> Creating trigger function...")
        connection.execute(text(trigger_function_sql))
        
        print(">>> Dropping old trigger if it exists...")
        connection.execute(text(drop_trigger_sql))
        
        print(">>> Creating new trigger...")
        connection.execute(text(create_trigger_sql))
        
        print(">>> Creating indexes...")
        connection.execute(text(index_sql))
        
        print(">>> SQL features created.")


if __name__ == "__main__":
    print("\n" + "="*60)
    print(f"||{'INITIALIZING DATABASE':^56}||")
    print("="*60)

    # Using raw SQL to drop the schema to handle dependencies like views
    print(">>> Dropping and recreating the public schema...")
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE;"))
        connection.execute(text("CREATE SCHEMA public;"))
        connection.execute(text("GRANT ALL ON SCHEMA public TO postgres;"))
        connection.execute(text("GRANT ALL ON SCHEMA public TO public;"))
    print(">>> Schema reset.")

    # Create all tables
    Base.metadata.create_all(bind=engine)
    print(">>> Tables created.")

    # Create views, triggers, and indexes
    create_advanced_sql_features()

    # Seed the database with sample data
    seed_data()

    print("="*60 + "\n")
    print(">>> DONE.")
