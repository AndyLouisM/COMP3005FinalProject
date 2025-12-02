# Fitness Club Management System

This is a project for my database course. It's a command-line application made with Python to help run a fitness club. It manages members, trainers, classes, and schedules.

## Requirements

- **Operating System**: Ubuntu or any Linux distribution (tested on Ubuntu 22.04)
- **Database**: PostgreSQL 12 or higher
- **Python**: Python 3.8 or higher

## File Structure

```
    README.md
    app/
        add_staff.py
        database.py
        main.py
        seed.py
    docs/
        ER_Model.pdf
        ER_Model_and_Relational_Schema.drawio
        ERD.pdf
    models/
        models.py
```

## Implemented Features

This project successfully implements the 8 required application operations as specified in the project requirements, distributed across all three user roles.

#### Member (4 Operations)
1.  **User Registration:** New members can register for an account.
2.  **Profile Management:** Members can update their fitness goals and log new health metrics (e.g., weight, heart rate).
3.  **Health History:** Members can view a time-stamped log of their past health metrics.
4.  **PT Session Scheduling:** Members can book available personal training sessions with a trainer.

#### Trainer (2 Operations)
5.  **Set Availability:** Trainers can define their work availability by setting time windows for different days of the week.
6.  **Member Lookup:** Trainers can search for members by name to view their profile and health statistics.

#### Admin (2 Operations)
7.  **Room Booking:** Administrators can manage facility rooms and assign them to training sessions, with built-in conflict prevention.
8.  **Billing & Payment:** Administrators can process simulated member payments for services and manage billing records.

## Setup Instructions

### Step 1: Install PostgreSQL

Install PostgreSQL on Ubuntu:
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
```

Start the PostgreSQL service:
```bash
sudo service postgresql start
```

### Step 2: Set Up PostgreSQL User and Password

Switch to the postgres user and open psql:
```bash
sudo -u postgres psql
```

Set a password for the postgres user (use `123456` or change it in `app/database.py`):
```sql
ALTER USER postgres PASSWORD '123456';
```

Exit psql:
```
\q
```

### Step 3: Install Python Dependencies

Install the required Python packages:
```bash
pip install psycopg2-binary
pip install sqlalchemy
```

### Step 4: Create the Database and Tables

First, ensure your PostgreSQL server is running. Then, execute the `database.py` script to create the `fitness_club` database and all its tables:
```bash
python3 app/database.py
```

This script will:
- Create the `fitness_club` database if it doesn't already exist.
- Create all the necessary tables within the `fitness_club` database.

### Step 5: Populate Sample Data

Now, run the `seed.py` script to populate the newly created tables with sample data:
```bash
python3 app/seed.py
```

This script will:
- Populate the database with sample users, trainers, classes, and other data.

### Step 6: Run the Application

Start the main application:
```bash
python3 app/main.py
```

## Login Info

Here are some accounts you can use to test the program.

**Members:**
- `john@email.com` | `pass1`
- `sarah@email.com` | `pass2`
- `mike@email.com` | `pass3`

**Trainers:**
- `coach@email.com` | `pass4`
- `rocky@email.com` | `pass5`

**Admin:**
- `admin@email.com` | `pass6`

## Database Info

The program uses SQLAlchemy to talk to the database.

- **Tables:** `users`, `members`, `trainers`, `administrative_staff`, `health_metrics`, `rooms`, `group_classes`, `member_class_enrollments`, `personal_training_sessions`, `trainer_availability`, `billings`.

- **View:** `PublicClassSchedule` - Shows all group classes with trainer names, room info, and schedules.

- **Trigger:** `prevent_double_booking_sessions` - Prevents a room from being booked twice at the same time by checking for conflicts before inserting new sessions.

- **Indexes:** Multiple indexes are created for performance:
  - `idx_users_email` - Fast login queries by email
  - `idx_users_role` - Filter users by role (member/trainer/admin)
  - `idx_personal_sessions_time` - Query sessions by time
  - `idx_group_classes_schedule` - Query classes by schedule
  - `idx_trainer_availability_day` - Search trainer availability by day
  - Foreign key indexes on `members`, `trainers`, `personal_training_sessions`, and `member_class_enrollments` for faster joins

## Troubleshooting

**"password authentication failed for user postgres"**
- Make sure you set the password correctly in Step 2
- Update the password in `app/database.py` line 8 to match your postgres password

**"database does not exist"**
- Run `python3 app/database.py` to create the database and tables.

**ImportError or ModuleNotFoundError**
- Make sure you're running commands from the project root directory
- Install missing packages with pip

## Video Demo

Youtube Unlisted video: https://youtu.be/BUq3imh7d7E

## Tech Used

- **OS**: Ubuntu Linux
- **Language**: Python
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy
- **Interface**: Command-line

## ER Model, Relationships & Normalization

see docs/ERD.pdf for a model on the mapping to relational schema via SQLAlchemy classes, via models/models.py. Alternatively, see docs/ER_model.pdf for just the ER model.

## ORM Usage (SQLAlchemy)

This project uses SQLAlchemy as the ORM to map Python classes to PostgreSQL tables. All database interactions are handled through the ORM without raw SQL files (except for views, triggers, and indexes).

### Model Definition

Entity classes in `models/models.py` inherit from `Base` and define tables using `Column()` and `relationship()`. For example:

```python
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Member(Base):
    __tablename__ = 'members'
    member_id = Column(Integer, ForeignKey('users.user_id'), primary_key=True)
    date_of_birth = Column(Date)
    fitness_goal = Column(String)
    
    # Relationships
    user = relationship("User", back_populates="member_details")
    health_metrics = relationship("HealthMetric", back_populates="member", cascade="all, delete-orphan")
```

### Key Features

- **Relationships**: One-to-many and many-to-one relationships use `relationship()` with `back_populates` for bidirectional access
- **Constraints**: Unique constraints (e.g., unique emails) are enforced with `unique=True`
- **Indexes**: Performance indexes are defined with `index=True` on frequently queried columns like email and role for faster lookups.
- **Cascades**: Parent-child relationships use `cascade="all, delete-orphan"` for automatic cleanup

### Database Operations

- **Creation**: `Base.metadata.create_all(engine)` in `database.py` creates all tables
- **Sessions**: All operations use SQLAlchemy sessions from `SessionLocal()`
- **Queries**: Use ORM queries like `db.query(User).filter(User.email == email).first()`
- **Inserts**: `db.add(object)` followed by `db.commit()`
- **Updates**: Modify object attributes and call `db.commit()`
- **Deletes**: `db.delete(object)` followed by `db.commit()`

### Mapped Entities

User, Member, Trainer, AdministrativeStaff, HealthMetric, Room, GroupClass, PersonalTrainingSession, TrainerAvailability, Billing, MemberClassEnrollment

## Course Info

Academic project for COMP 3005 - Fall 2025
Name: Andy Louis