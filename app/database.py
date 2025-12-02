import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

# Database connection string
DATABASE_URL = "postgresql://postgres:123456@127.0.0.1:5432/fitness_club"

# Create engine and session
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

def get_db():
    #Get database session
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_database():
    #Create the fitness_club database if it doesn't exist
    try:
        conn = psycopg2.connect(
            dbname='postgres',
            user='postgres',
            host='127.0.0.1',
            password='123456',
            port='5432'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        
        # Check if database exists
        cur.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = 'fitness_club'")
        exists = cur.fetchone()
        
        if not exists:
            print("Creating database 'fitness_club'...")
            cur.execute('CREATE DATABASE fitness_club')
            print("Database created successfully.")
        else:
            print("Database 'fitness_club' already exists.")
            
        cur.close()
        conn.close()
        return True
    except Exception as e:
        print(f"Error creating database: {e}")
        return False

def create_tables():
    #Create all tables
    print("Creating tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("Tables created successfully.")
    except Exception as e:
        print(f"Error creating tables: {e}")

if __name__ == "__main__":
    if create_database():
        # Import models to register them with Base
        import sys
        import os
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from models import models
        create_tables()
