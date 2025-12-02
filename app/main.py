import sys
import os
import datetime
import re
from sqlalchemy import func

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, engine
from models.models import User, Member, Trainer, PersonalTrainingSession, TrainerAvailability, Billing, Room, GroupClass, MemberClassEnrollment, HealthMetric

def clear_screen():
    #Clear screen
    print('\n' * 50)

def print_header(title):
    #Prints a fancy header
    print("\n" + "=" * 60)
    print(f"||{title:^56}||")
    print("=" * 60)

def get_valid_date(prompt):
    #Gets a valid date from the user
    while True:
        date_str = input(prompt)
        try:
            return datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M")
        except ValueError:
            print(">>> Wrong format. Please use YYYY-MM-DD HH:MM")

def login_user(db, role):
    #Logs in a user
    print_header(f"{role.capitalize()} Login")
    email = input(">> Email: ")
    password = input(">> Password: ")

    user = db.query(User).filter(User.email == email, User.role == role).first()

    if user and user.password_hash == password:
        print(f"\n>>> SUCCESS: Logged in! Hi, {user.name}.")
        input("Press Enter to continue...")
        return user
    else:
        print("\n>>> ERROR: Wrong email or password.")
        input("Press Enter to try again...")
        return None

def register_member(db):
    #Registers a new member
    print_header("Register New Member")
    name = input(">> Name: ")
    while True:
        email = input(">> Email: ")
        if re.match(r"[^@]+@[^@]+\.[^@]+", email):
            break
        print(">>> Bad email format. Try again.")
    
    password = input(">> Password: ")
    if not password:
        print(">>> Password can't be empty.")
        return

    # Check if email exists
    if db.query(User).filter(User.email == email).first():
        print("\n>>> ERROR: Email already used.")
        input("Press Enter to continue...")
        return

    new_user = User(name=name, email=email, password_hash=password, role='member')
    db.add(new_user)
    db.commit()

    new_member = Member(member_id=new_user.user_id)
    db.add(new_member)
    db.commit()
    print(f"\n>>> SUCCESS: Registered! Welcome, {name}. Please log in.")
    input("Press Enter to continue...")

def view_member_dashboard(db, user):
    #Shows the member dashboard
    clear_screen()
    print_header(f"Dashboard: {user.name}")
    member = user.member_details
    print(f"Goal: {member.fitness_goal or 'None'}")
    
    # Latest Metric
    latest_metric = db.query(HealthMetric).filter(HealthMetric.member_id == member.member_id).order_by(HealthMetric.date_recorded.desc()).first()
    if latest_metric:
        print(f"Latest Stat: {latest_metric.metric_type} = {latest_metric.value} ({latest_metric.date_recorded})")
    
    # Past Class Count
    past_class_count = db.query(func.count(MemberClassEnrollment.enrollment_id)).join(GroupClass).filter(
        MemberClassEnrollment.member_id == member.member_id,
        GroupClass.schedule < datetime.datetime.now()
    ).scalar()
    print(f"Classes Attended: {past_class_count}")

    print("-" * 60)
    
    # Next session
    next_session = db.query(PersonalTrainingSession).filter(
        PersonalTrainingSession.member_id == member.member_id,
        PersonalTrainingSession.session_time > datetime.datetime.now()
    ).order_by(PersonalTrainingSession.session_time).first()

    if next_session:
        trainer = db.query(User).filter(User.user_id == next_session.trainer_id).first()
        trainer_name = trainer.name if trainer else "Unknown"
        print(f"Next Session: {next_session.session_time.strftime('%Y-%m-%d %H:%M')} with {trainer_name}")
    else:
        print("Next Session: None.")
    
    # Next class
    next_enrollment = db.query(MemberClassEnrollment).join(GroupClass).filter(
        MemberClassEnrollment.member_id == member.member_id,
        GroupClass.schedule > datetime.datetime.now()
    ).order_by(GroupClass.schedule).first()

    if next_enrollment:
        group_class = db.query(GroupClass).filter(GroupClass.class_id == next_enrollment.class_id).first()
        print(f"Next Class:   {group_class.name} at {group_class.schedule.strftime('%Y-%m-%d %H:%M')}")
    else:
        print("Next Class:   None.")

    input("\nPress Enter to return...")

def view_member_schedule(db, user):
    #Shows all upcoming sessions and classes
    clear_screen()
    print_header(f"My Schedule: {user.name}")
    
    print("--- Upcoming Personal Sessions ---")
    sessions = db.query(PersonalTrainingSession).filter(
        PersonalTrainingSession.member_id == user.user_id,
        PersonalTrainingSession.session_time > datetime.datetime.now()
    ).order_by(PersonalTrainingSession.session_time).all()

    if not sessions:
        print("No upcoming personal sessions.")
    else:
        for s in sessions:
            trainer = db.query(User).filter(User.user_id == s.trainer_id).first()
            t_name = trainer.name if trainer else "Unknown"
            print(f"- {s.session_time.strftime('%Y-%m-%d %H:%M')} with {t_name} ({s.status})")

    print("\n--- Upcoming Group Classes ---")
    enrollments = db.query(MemberClassEnrollment).join(GroupClass).filter(
        MemberClassEnrollment.member_id == user.user_id,
        GroupClass.schedule > datetime.datetime.now()
    ).order_by(GroupClass.schedule).all()

    if not enrollments:
        print("No upcoming group classes.")
    else:
        for e in enrollments:
            c = db.query(GroupClass).filter(GroupClass.class_id == e.class_id).first()
            trainer = db.query(User).filter(User.user_id == c.trainer_id).first()
            t_name = trainer.name if trainer else "Unknown"
            print(f"- {c.name} at {c.schedule.strftime('%Y-%m-%d %H:%M')} with {t_name}")

    input("\nPress Enter to return...")

def update_member_profile(db, user):
    #Updates fitness goal and health metrics
    print_header("Update Profile")
    member = user.member_details
    print(f"Current Goal: {member.fitness_goal or 'None'}")
    new_goal = input(">> New goal (or enter to keep): ")
    
    if new_goal:
        member.fitness_goal = new_goal
        db.commit()
        print(">>> Goal updated!")
    
    print("\n--- Add Health Metric ---")
    print("1. Weight (kg)")
    print("2. Heart Rate (bpm)")
    print("3. Body Fat %")
    print("4. Skip")
    
    choice = input(">> Choice: ")
    metric_type = None
    if choice == '1': metric_type = 'Weight'
    elif choice == '2': metric_type = 'Heart Rate'
    elif choice == '3': metric_type = 'Body Fat %'
    
    if metric_type:
        try:
            value = float(input(f">> Enter {metric_type}: "))
            new_metric = HealthMetric(
                member_id=member.member_id,
                metric_type=metric_type,
                value=value,
                date_recorded=datetime.date.today()
            )
            db.add(new_metric)
            db.commit()
            print(f">>> {metric_type} recorded!")
        except ValueError:
            print(">>> Invalid number.")
            
    input("Press Enter to continue...")

def view_health_history(db, user):
    #Views past health metrics
    print_header("Health History")
    metrics = db.query(HealthMetric).filter(HealthMetric.member_id == user.user_id).order_by(HealthMetric.date_recorded.desc()).all()
    
    if not metrics:
        print("No metrics recorded.")
    else:
        print(f"{'Date':<15} {'Type':<15} {'Value':<10}")
        print("-" * 40)
        for m in metrics:
            print(f"{str(m.date_recorded):<15} {m.metric_type:<15} {m.value:<10}")
            
    input("\nPress Enter to return...")

def book_personal_session(db, user):
    #Books a session
    print_header("Book Session")
    
    print("Trainers:")
    trainers = db.query(Trainer).join(User).all()
    if not trainers:
        print(">>> No trainers.")
        input("Press Enter to return...")
        return

    for t in trainers:
        print(f"- ID: {t.trainer_id}, Name: {t.user.name}, Spec: {t.specialization}")
    
    try:
        trainer_id = int(input("\n>> Trainer ID: "))
    except ValueError:
        print(">>> Bad ID.")
        return

    trainer = db.query(Trainer).filter(Trainer.trainer_id == trainer_id).first()
    if not trainer:
        print(">>> Trainer not found.")
        return

    # Show availability
    print(f"\nAvailability for {trainer.user.name}:")
    avails = db.query(TrainerAvailability).filter(TrainerAvailability.trainer_id == trainer_id).all()
    if avails:
        for a in avails:
            print(f"  - {a.day_of_week}: {a.start_time} - {a.end_time}")
    else:
        print("  - No specific hours set.")

    session_time = get_valid_date("\n>> Time (YYYY-MM-DD HH:MM): ")

    if session_time < datetime.datetime.now():
        print(">>> Can't book in the past.")
        input("Press Enter to continue...")
        return

    # Check availability
    existing_session = db.query(PersonalTrainingSession).filter(
        PersonalTrainingSession.trainer_id == trainer_id,
        PersonalTrainingSession.session_time == session_time
    ).first()

    if existing_session:
        print(">>> Trainer busy then.")
        input("Press Enter to continue...")
        return

    # Check day
    day_name = session_time.strftime('%A')
    availability = db.query(TrainerAvailability).filter(
        TrainerAvailability.trainer_id == trainer_id,
        TrainerAvailability.day_of_week == day_name
    ).first()
    
    if not availability:
        print(f">>> Warning: Trainer might not work {day_name}s. Booking anyway...")
    
    try:
        new_session = PersonalTrainingSession(
            member_id=user.user_id,
            trainer_id=trainer_id,
            session_time=session_time,
            status='scheduled'
        )
        db.add(new_session)
        db.commit()
        print("\n>>> SUCCESS: Booked!")
    except Exception as e:
        print(f">>> Error: {e}")
        db.rollback()
    input("Press Enter to continue...")

def cancel_booking(db, user):
    #Cancels a personal session
    print_header("Cancel Session")
    
    sessions = db.query(PersonalTrainingSession).filter(
        PersonalTrainingSession.member_id == user.user_id,
        PersonalTrainingSession.session_time > datetime.datetime.now()
    ).all()

    if not sessions:
        print(">>> No upcoming sessions.")
        input("Press Enter to return...")
        return

    for s in sessions:
        trainer = db.query(User).filter(User.user_id == s.trainer_id).first()
        t_name = trainer.name if trainer else "Unknown"
        print(f"- ID: {s.session_id}, Time: {s.session_time}, Trainer: {t_name}")

    try:
        sid = int(input("\n>> Session ID to cancel: "))
        session = db.query(PersonalTrainingSession).filter(
            PersonalTrainingSession.session_id == sid,
            PersonalTrainingSession.member_id == user.user_id
        ).first()

        if session:
            db.delete(session)
            db.commit()
            print("\n>>> SUCCESS: Session cancelled.")
        else:
            print(">>> Session not found.")
    except ValueError:
        print(">>> Bad input.")
    input("Press Enter to continue...")

def register_for_group_class(db, user):
    #Registers for a class
    print_header("Join Class")
    
    classes = db.query(GroupClass).filter(GroupClass.schedule > datetime.datetime.now()).all()
    
    if not classes:
        print(">>> No upcoming classes found.")
        input("Press Enter to return...")
        return

    print("Classes:")
    for c in classes:
        trainer = db.query(User).filter(User.user_id == c.trainer_id).first()
        trainer_name = trainer.name if trainer else "Unknown"
        
        enrolled_count = db.query(func.count(MemberClassEnrollment.enrollment_id)).filter(MemberClassEnrollment.class_id == c.class_id).scalar()
        
        print(f"- ID: {c.class_id}, Name: {c.name}, Trainer: {trainer_name}, Time: {c.schedule.strftime('%Y-%m-%d %H:%M')}, Spots: {enrolled_count}/{c.capacity}")

    try:
        class_id = int(input("\n>> Class ID: "))
    except ValueError:
        print(">>> Bad ID.")
        return

    group_class = db.query(GroupClass).filter(GroupClass.class_id == class_id).first()
    if not group_class:
        print(">>> Class not found.")
        return

    # Check if enrolled
    existing_enrollment = db.query(MemberClassEnrollment).filter(
        MemberClassEnrollment.member_id == user.user_id,
        MemberClassEnrollment.class_id == class_id
    ).first()

    if existing_enrollment:
        print(">>> Already joined.")
        input("Press Enter to continue...")
        return

    # Check capacity
    enrolled_count = db.query(func.count(MemberClassEnrollment.enrollment_id)).filter(MemberClassEnrollment.class_id == class_id).scalar()
    if enrolled_count >= group_class.capacity:
        print(">>> Class full.")
        input("Press Enter to continue...")
        return

    new_enrollment = MemberClassEnrollment(
        member_id=user.user_id,
        class_id=class_id
    )
    db.add(new_enrollment)
    db.commit()
    print(f"\n>>> SUCCESS: Joined {group_class.name}!")
    input("Press Enter to continue...")

def drop_group_class(db, user):
    #Drops a group class
    print_header("Drop Class")
    
    enrollments = db.query(MemberClassEnrollment).join(GroupClass).filter(
        MemberClassEnrollment.member_id == user.user_id,
        GroupClass.schedule > datetime.datetime.now()
    ).all()

    if not enrollments:
        print(">>> No upcoming classes.")
        input("Press Enter to return...")
        return

    for e in enrollments:
        c = db.query(GroupClass).filter(GroupClass.class_id == e.class_id).first()
        print(f"- ID: {c.class_id}, Name: {c.name}, Time: {c.schedule}")

    try:
        cid = int(input("\n>> Class ID to drop: "))
        enrollment = db.query(MemberClassEnrollment).filter(
            MemberClassEnrollment.member_id == user.user_id,
            MemberClassEnrollment.class_id == cid
        ).first()

        if enrollment:
            db.delete(enrollment)
            db.commit()
            print("\n>>> SUCCESS: Class dropped.")
        else:
            print(">>> Not enrolled in that class.")
    except ValueError:
        print(">>> Bad input.")
    input("Press Enter to continue...")

def view_trainer_schedule(db, user):
    #Shows trainer schedule
    clear_screen()
    print_header(f"Schedule: {user.name}")
    
    print("--- Personal Sessions ---")
    sessions = db.query(PersonalTrainingSession).filter(PersonalTrainingSession.trainer_id == user.user_id).all()
    if not sessions:
        print("No personal sessions.")
    else:
        for s in sessions:
            member = db.query(User).filter(User.user_id == s.member_id).first()
            member_name = member.name if member else "Unknown"
            print(f"- With {member_name} at {s.session_time.strftime('%Y-%m-%d %H:%M')} ({s.status})")
            
    print("\n--- Group Classes ---")
    classes = db.query(GroupClass).filter(GroupClass.trainer_id == user.user_id).all()
    if not classes:
        print("No classes scheduled.")
    else:
        for c in classes:
            count = db.query(func.count(MemberClassEnrollment.enrollment_id)).filter(MemberClassEnrollment.class_id == c.class_id).scalar()
            print(f"- {c.name} at {c.schedule.strftime('%Y-%m-%d %H:%M')} ({count}/{c.capacity} students)")

    input("\nPress Enter to return...")

def view_trainer_availability(db, user):
    #Shows trainer availability with merged overlapping intervals
    clear_screen()
    print_header(f"Availability: {user.name}")
    availabilities = db.query(TrainerAvailability).filter(TrainerAvailability.trainer_id == user.user_id).all()
    
    if not availabilities:
        print("No availability set.")
    else:
        # 1. Collect intervals per day
        day_intervals = {}
        for a in availabilities:
            if a.day_of_week not in day_intervals:
                day_intervals[a.day_of_week] = []
            day_intervals[a.day_of_week].append((a.start_time, a.end_time))
            
        # 2. Merge intervals for each day
        merged_day_intervals = {}
        for day, intervals in day_intervals.items():
            # Convert to minutes
            ints_mins = []
            for s, e in intervals:
                try:
                    s_dt = datetime.datetime.strptime(s.strip(), "%H:%M")
                    e_dt = datetime.datetime.strptime(e.strip(), "%H:%M")
                    s_min = s_dt.hour * 60 + s_dt.minute
                    e_min = e_dt.hour * 60 + e_dt.minute
                    ints_mins.append((s_min, e_min))
                except ValueError:
                    continue 
            
            ints_mins.sort()
            
            merged = []
            if ints_mins:
                curr_start, curr_end = ints_mins[0]
                for i in range(1, len(ints_mins)):
                    next_start, next_end = ints_mins[i]
                    if next_start <= curr_end:
                        curr_end = max(curr_end, next_end)
                    else:
                        merged.append((curr_start, curr_end))
                        curr_start, curr_end = next_start, next_end
                merged.append((curr_start, curr_end))
            
            # Convert back to string format "HH:MM - HH:MM"
            merged_strs = []
            for s, e in merged:
                s_h, s_m = divmod(s, 60)
                e_h, e_m = divmod(e, 60)
                merged_strs.append(f"{s_h:02d}:{s_m:02d} - {e_h:02d}:{e_m:02d}")
            
            merged_day_intervals[day] = merged_strs

        # 3. Group days by interval
        interval_map = {}
        for day, intervals in merged_day_intervals.items():
            for inv in intervals:
                if inv not in interval_map:
                    interval_map[inv] = []
                interval_map[inv].append(day)
        
        # 4. Sort and Print
        day_order = {
            "Monday": 1, "Tuesday": 2, "Wednesday": 3, "Thursday": 4, 
            "Friday": 5, "Saturday": 6, "Sunday": 7
        }
        
        sorted_intervals = sorted(interval_map.keys())
        
        for inv in sorted_intervals:
            days = interval_map[inv]
            sorted_days = sorted(days, key=lambda d: day_order.get(d, 8))
            days_str = ", ".join(sorted_days)
            print(f"- {days_str}: {inv}")
            
    input("\nPress Enter to return...")

def set_trainer_availability(db, user):
    #Sets trainer availability
    print_header("Set Availability")
    print("Enter days separated by commas (e.g., Mon, Wed, Friday)")
    days_input = input(">> Days: ")
    start = input(">> Start (HH:MM): ")
    end = input(">> End (HH:MM): ")

    try:
        start_dt = datetime.datetime.strptime(start, "%H:%M")
        end_dt = datetime.datetime.strptime(end, "%H:%M")
        if start_dt >= end_dt:
            print(">>> Start time must be before end time.")
            input("Press Enter to continue...")
            return
    except ValueError:
        print(">>> Bad time format. Use HH:MM")
        input("Press Enter to continue...")
        return

    # Normalize days
    raw_days = [d.strip() for d in days_input.split(',')]
    valid_days = {
        "mon": "Monday", "monday": "Monday",
        "tue": "Tuesday", "tues": "Tuesday", "tuesday": "Tuesday",
        "wed": "Wednesday", "wednesday": "Wednesday",
        "thu": "Thursday", "thurs": "Thursday", "thursday": "Thursday",
        "fri": "Friday", "friday": "Friday",
        "sat": "Saturday", "saturday": "Saturday",
        "sun": "Sunday", "sunday": "Sunday"
    }
    
    days_to_add = []
    for d in raw_days:
        d_lower = d.lower()
        if d_lower in valid_days:
            days_to_add.append(valid_days[d_lower])
        else:
            print(f">>> Warning: '{d}' is not a valid day.")

    if not days_to_add:
        print(">>> No valid days provided.")
        input("Press Enter to continue...")
        return

    # Check overlaps and add
    added_count = 0
    for day in days_to_add:
        # Check overlap
        existing = db.query(TrainerAvailability).filter(
            TrainerAvailability.trainer_id == user.user_id,
            TrainerAvailability.day_of_week == day
        ).all()
        
        overlap = False
        for av in existing:
             if start < av.end_time and end > av.start_time:
                 overlap = True
                 print(f">>> Overlap on {day} with {av.start_time}-{av.end_time}. Skipping.")
                 break
        
        if not overlap:
            new_av = TrainerAvailability(
                trainer_id=user.user_id,
                day_of_week=day,
                start_time=start,
                end_time=end
            )
            db.add(new_av)
            added_count += 1
    
    if added_count > 0:
        db.commit()
        print(f"\n>>> SUCCESS: Added availability for {added_count} days.")
    else:
        print("\n>>> No availability added.")
        
    input("Press Enter to continue...")

def trainer_member_lookup(db, user):
    #Trainer looks up member
    print_header("Member Lookup")
    name_query = input(">> Enter member name: ")
    
    members = db.query(User).join(Member).filter(
        User.role == 'member',
        User.name.ilike(f"%{name_query}%")
    ).all()
    
    if not members:
        print(">>> No members found.")
    else:
        for m in members:
            print(f"\n--- {m.name} ---")
            print(f"Goal: {m.member_details.fitness_goal or 'None'}")
            
            latest_metric = db.query(HealthMetric).filter(HealthMetric.member_id == m.user_id).order_by(HealthMetric.date_recorded.desc()).first()
            if latest_metric:
                print(f"Latest Stat: {latest_metric.metric_type} = {latest_metric.value} ({latest_metric.date_recorded})")
            else:
                print("No stats recorded.")
                
    input("\nPress Enter to return...")

def manage_room_booking(db):
    #Admin room management
    print_header("Room Management")
    print("1. View Rooms")
    print("2. Assign Room")
    choice = input("\n>> Choice: ")

    if choice == '1':
        rooms = db.query(Room).all()
        for r in rooms:
            print(f"ID: {r.room_id}, Name: {r.room_name}, Cap: {r.capacity}")
        input("\nPress Enter to return...")
    elif choice == '2':
        sessions = db.query(PersonalTrainingSession).filter(PersonalTrainingSession.room_id == None).all()
        if not sessions:
            print(">>> No sessions need rooms.")
            input("Press Enter to return...")
            return
        
        print("Sessions needing rooms:")
        for s in sessions:
            trainer = db.query(User).filter(User.user_id == s.trainer_id).first()
            trainer_name = trainer.name if trainer else "Unknown"
            print(f"- ID: {s.session_id}, Time: {s.session_time}, Trainer: {trainer_name}")
        
        try:
            session_id = int(input("\n>> Session ID: "))
            session = db.query(PersonalTrainingSession).filter(PersonalTrainingSession.session_id == session_id).first()
            if not session:
                print(">>> Session not found.")
                return
            
            print("\nRooms:")
            rooms = db.query(Room).all()
            for r in rooms:
                print(f"- ID: {r.room_id}, Name: {r.room_name}")
            
            room_id = int(input("\n>> Room ID: "))
            room = db.query(Room).filter(Room.room_id == room_id).first()
            if not room:
                print(">>> Room not found.")
                return
            
            # Check conflicts (Assuming 1 hour duration)
            one_hour = datetime.timedelta(hours=1)
            start_window = session.session_time - one_hour
            end_window = session.session_time + one_hour
            
            conflict = db.query(PersonalTrainingSession).filter(
                PersonalTrainingSession.room_id == room_id,
                PersonalTrainingSession.session_time > start_window,
                PersonalTrainingSession.session_time < end_window,
                PersonalTrainingSession.session_id != session.session_id
            ).first()
            
            if conflict:
                print(">>> Room busy then (Session Conflict).")
                input("Press Enter to continue...")
                return

            class_conflict = db.query(GroupClass).filter(
                GroupClass.room_id == room_id,
                GroupClass.schedule > start_window,
                GroupClass.schedule < end_window
            ).first()
            
            if class_conflict:
                print(">>> Room busy with class.")
                input("Press Enter to continue...")
                return

            session.room_id = room_id
            db.commit()
            print("\n>>> SUCCESS: Room assigned!")
            input("Press Enter to continue...")

        except ValueError:
            print(">>> Bad input.")
    else:
        print(">>> Bad choice.")

def manage_classes(db):
    #Admin class management
    print_header("Class Management")
    print("1. Create Class")
    print("2. Cancel Class")
    choice = input("\n>> Choice: ")
    
    if choice == '1':
        name = input(">> Class Name: ")
        
        print("\nTrainers:")
        trainers = db.query(Trainer).join(User).all()
        for t in trainers:
            print(f"- ID: {t.trainer_id}, Name: {t.user.name}")
        try:
            tid = int(input(">> Trainer ID: "))
        except ValueError:
            print(">>> Bad ID.")
            return

        # Validate Trainer
        trainer = db.query(Trainer).filter(Trainer.trainer_id == tid).first()
        if not trainer:
            print(">>> Trainer not found.")
            return

        print("\nRooms:")
        rooms = db.query(Room).all()
        for r in rooms:
            print(f"- ID: {r.room_id}, Name: {r.room_name}")
        try:
            rid = int(input(">> Room ID: "))
        except ValueError:
            print(">>> Bad ID.")
            return
        
        # Validate Room
        room = db.query(Room).filter(Room.room_id == rid).first()
        if not room:
            print(">>> Room not found.")
            return
            
        schedule = get_valid_date(">> Time (YYYY-MM-DD HH:MM): ")
        
        try:
            cap = int(input(">> Capacity: "))
        except ValueError:
            print(">>> Bad number.")
            return
            
        new_class = GroupClass(
            name=name,
            trainer_id=tid,
            room_id=rid,
            schedule=schedule,
            capacity=cap
        )
        db.add(new_class)
        db.commit()
        print("\n>>> SUCCESS: Class created!")
        input("Press Enter to continue...")
        
    elif choice == '2':
        classes = db.query(GroupClass).filter(GroupClass.schedule > datetime.datetime.now()).all()
        if not classes:
            print(">>> No upcoming classes.")
            input("Press Enter to return...")
            return
            
        for c in classes:
            print(f"- ID: {c.class_id}, Name: {c.name}, Time: {c.schedule}")
            
        try:
            cid = int(input("\n>> Class ID to cancel: "))
            group_class = db.query(GroupClass).filter(GroupClass.class_id == cid).first()
            if group_class:
                db.delete(group_class)
                db.commit()
                print("\n>>> SUCCESS: Class cancelled.")
            else:
                print(">>> Class not found.")
        except ValueError:
            print(">>> Bad input.")
        input("Press Enter to continue...")

def process_payment(db):
    #Admin payment processing
    print_header("Payments")
    
    unpaid_bills = db.query(Billing).filter(Billing.status == 'unpaid').all()
    if not unpaid_bills:
        print(">>> No unpaid bills.")
        input("Press Enter to return...")
        return

    print("Unpaid:")
    for bill in unpaid_bills:
        member = db.query(User).filter(User.user_id == bill.member_id).first()
        member_name = member.name if member else "Unknown"
        print(f"- ID: {bill.billing_id}, Member: {member_name}, $: {bill.amount}, Due: {bill.due_date}")

    try:
        bill_id = int(input("\n>> Bill ID to pay: "))
    except ValueError:
        print(">>> Bad input.")
        return
    
    bill = db.query(Billing).filter(Billing.billing_id == bill_id).first()
    if not bill:
        print(">>> Bill not found.")
        return
    
    if bill.status == 'paid':
        print(">>> Already paid.")
    else:
        bill.status = 'paid'
        bill.payment_date = datetime.date.today()
        db.commit()
        print(f"\n>>> SUCCESS: Bill {bill_id} paid.")
    input("Press Enter to continue...")

def member_menu(db, user):
    while True:
        clear_screen()
        print_header(f"Member Menu: {user.name}")
        print("1. Dashboard")
        print("2. My Schedule")
        print("3. Profile & Stats")
        print("4. Health History")
        print("5. Book Session")
        print("6. Join Class")
        print("7. Cancel Booking")
        print("8. Drop Class")
        print("9. Logout")
        print("=" * 60)
        choice = input(">> Choice: ")
        if choice == '1':
            view_member_dashboard(db, user)
        elif choice == '2':
            view_member_schedule(db, user)
        elif choice == '3':
            update_member_profile(db, user)
        elif choice == '4':
            view_health_history(db, user)
        elif choice == '5':
            book_personal_session(db, user)
        elif choice == '6':
            register_for_group_class(db, user)
        elif choice == '7':
            cancel_booking(db, user)
        elif choice == '8':
            drop_group_class(db, user)
        elif choice == '9':
            break
        else:
            print(">>> Bad choice.")
            input("Press Enter to continue...")

def trainer_menu(db, user):
    while True:
        clear_screen()
        print_header(f"Trainer Menu: {user.name}")
        print("1. Schedule")
        print("2. Member Lookup")
        print("3. View Availability")
        print("4. Set Availability")
        print("5. Logout")
        print("=" * 60)
        choice = input(">> Choice: ")
        if choice == '1':
            view_trainer_schedule(db, user)
        elif choice == '2':
            trainer_member_lookup(db, user)
        elif choice == '3':
            view_trainer_availability(db, user)
        elif choice == '4':
            set_trainer_availability(db, user)
        elif choice == '5':
            break
        else:
            print(">>> Bad choice.")
            input("Press Enter to continue...")

def admin_menu(db, user):
    while True:
        clear_screen()
        print_header(f"Admin Menu: {user.name}")
        print("1. Rooms")
        print("2. Classes")
        print("3. Payments")
        print("4. Logout")
        print("=" * 60)
        choice = input(">> Choice: ")
        if choice == '1':
            manage_room_booking(db)
        elif choice == '2':
            manage_classes(db)
        elif choice == '3':
            process_payment(db)
        elif choice == '4':
            break
        else:
            print(">>> Bad choice.")
            input("Press Enter to continue...")

def main():
    # Main loop:
    db = SessionLocal()
    while True:
        clear_screen()
        print("=" * 60)
        print("=" * 60)
        print("||                                                        ||")
        print("||        HEALTH AND FITNESS CLUB MANAGEMENT SYSTEM       ||")
        print("||                                                        ||")
        print("=" * 60)
        print("=" * 60)
        print("\n")
        print("    1. >> Register")
        print("    2. >> Member Login")
        print("    3. >> Trainer Login")
        print("    4. >> Admin Login")
        print("    5. >> Exit")
        print("\n" + "-" * 60)
        choice = input(">> Choice: ")
        
        if choice == '1':
            register_member(db)
        elif choice == '2':
            user = login_user(db, 'member')
            if user:
                member_menu(db, user)
        elif choice == '3':
            user = login_user(db, 'trainer')
            if user:
                trainer_menu(db, user)
        elif choice == '4':
            user = login_user(db, 'admin')
            if user:
                admin_menu(db, user)
        elif choice == '5':
            print("\nBye.")
            break
        else:
            print("\n>>> Try again.")
            input("Press Enter to continue...")
    db.close()

if __name__ == "__main__":
    main()
