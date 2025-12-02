from sqlalchemy import Column, Integer, String, Date, ForeignKey, Float, DateTime
from sqlalchemy.orm import relationship
import sys
import os

# Add parent directory to path to import database
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.database import Base

class User(Base):
    __tablename__ = 'users'
    user_id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)  # member, trainer, or admin
    
    # Relationships
    member_details = relationship("Member", back_populates="user", uselist=False, cascade="all, delete-orphan")
    trainer_details = relationship("Trainer", back_populates="user", uselist=False, cascade="all, delete-orphan")
    admin_details = relationship("AdministrativeStaff", back_populates="user", uselist=False, cascade="all, delete-orphan")

class Member(Base):
    __tablename__ = 'members'
    member_id = Column(Integer, ForeignKey('users.user_id'), primary_key=True)
    date_of_birth = Column(Date)
    fitness_goal = Column(String)
    
    user = relationship("User", back_populates="member_details")
    health_metrics = relationship("HealthMetric", back_populates="member", cascade="all, delete-orphan")
    personal_sessions = relationship("PersonalTrainingSession", back_populates="member", cascade="all, delete-orphan")
    class_enrollments = relationship("MemberClassEnrollment", back_populates="member", cascade="all, delete-orphan")
    billings = relationship("Billing", back_populates="member", cascade="all, delete-orphan")

class Trainer(Base):
    __tablename__ = 'trainers'
    trainer_id = Column(Integer, ForeignKey('users.user_id'), primary_key=True)
    specialization = Column(String)
    
    user = relationship("User", back_populates="trainer_details")
    availabilities = relationship("TrainerAvailability", back_populates="trainer", cascade="all, delete-orphan")
    classes = relationship("GroupClass", back_populates="trainer", cascade="all, delete-orphan")
    personal_sessions = relationship("PersonalTrainingSession", back_populates="trainer", cascade="all, delete-orphan")

class AdministrativeStaff(Base):
    __tablename__ = 'administrative_staff'
    admin_id = Column(Integer, ForeignKey('users.user_id'), primary_key=True)
    
    user = relationship("User", back_populates="admin_details")

class Room(Base):
    __tablename__ = 'rooms'
    room_id = Column(Integer, primary_key=True, index=True)
    room_name = Column(String, nullable=False)
    capacity = Column(Integer)
    
    classes = relationship("GroupClass", back_populates="room")
    personal_sessions = relationship("PersonalTrainingSession", back_populates="room")

class GroupClass(Base):
    __tablename__ = 'group_classes'
    class_id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    trainer_id = Column(Integer, ForeignKey('trainers.trainer_id'))
    room_id = Column(Integer, ForeignKey('rooms.room_id'))
    schedule = Column(DateTime, nullable=False)
    capacity = Column(Integer)
    
    trainer = relationship("Trainer", back_populates="classes")
    room = relationship("Room", back_populates="classes")
    enrollments = relationship("MemberClassEnrollment", back_populates="group_class", cascade="all, delete-orphan")

class MemberClassEnrollment(Base):
    __tablename__ = 'member_class_enrollments'
    enrollment_id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey('members.member_id'))
    class_id = Column(Integer, ForeignKey('group_classes.class_id'))
    
    member = relationship("Member", back_populates="class_enrollments")
    group_class = relationship("GroupClass", back_populates="enrollments")

class PersonalTrainingSession(Base):
    __tablename__ = 'personal_training_sessions'
    session_id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey('members.member_id'))
    trainer_id = Column(Integer, ForeignKey('trainers.trainer_id'))
    room_id = Column(Integer, ForeignKey('rooms.room_id'), nullable=True)
    session_time = Column(DateTime, nullable=False)
    status = Column(String, default='scheduled')
    
    member = relationship("Member", back_populates="personal_sessions")
    trainer = relationship("Trainer", back_populates="personal_sessions")
    room = relationship("Room", back_populates="personal_sessions")

class TrainerAvailability(Base):
    __tablename__ = 'trainer_availability'
    availability_id = Column(Integer, primary_key=True, index=True)
    trainer_id = Column(Integer, ForeignKey('trainers.trainer_id'))
    day_of_week = Column(String, nullable=False)
    start_time = Column(String, nullable=False)
    end_time = Column(String, nullable=False)
    
    trainer = relationship("Trainer", back_populates="availabilities")

class Billing(Base):
    __tablename__ = 'billings'
    billing_id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey('members.member_id'))
    amount = Column(Float, nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(String, default='unpaid')
    payment_date = Column(Date, nullable=True)
    
    member = relationship("Member", back_populates="billings")

class HealthMetric(Base):
    __tablename__ = 'health_metrics'
    metric_id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey('members.member_id'))
    metric_type = Column(String, nullable=False)  # Weight, Heart Rate, etc
    value = Column(Float, nullable=False)
    date_recorded = Column(Date, nullable=False)
    
    member = relationship("Member", back_populates="health_metrics")
