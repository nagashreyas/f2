import os
from sqlalchemy import create_engine, Column, Integer, Float, String, DateTime, Text, Boolean, Date, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from datetime import datetime
import streamlit as st

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///healthcoach.db")

engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,
    connect_args={"connect_timeout": 10} if "postgresql" in DATABASE_URL else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class UserProfile(Base):
    __tablename__ = "user_profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    password = Column(String, nullable=True)
    age = Column(Integer)
    gender = Column(String)
    height = Column(Float)
    current_weight = Column(Float)
    goal = Column(String)
    activity_level = Column(String)
    diet_preference = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ProgressEntry(Base):
    __tablename__ = "progress_entries"
    
    id = Column(Integer, primary_key=True, index=True)
    user_name = Column(String, index=True)
    date = Column(DateTime, default=datetime.utcnow)
    weight = Column(Float)
    bmi = Column(Float)
    chest = Column(Float, nullable=True)
    waist = Column(Float, nullable=True)
    hips = Column(Float, nullable=True)
    thighs = Column(Float, nullable=True)
    arms = Column(Float, nullable=True)
    body_fat_percentage = Column(Float, nullable=True)
    muscle_mass = Column(Float, nullable=True)
    resting_heart_rate = Column(Integer, nullable=True)
    workout_duration_minutes = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)

class MealPlan(Base):
    __tablename__ = "meal_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    user_name = Column(String, index=True)
    week_start_date = Column(DateTime)
    goal = Column(String)
    daily_calories = Column(Integer)
    meal_data = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class FoodItem(Base):
    __tablename__ = "food_items"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    calories = Column(Integer)
    protein = Column(Float)
    carbs = Column(Float)
    fats = Column(Float)
    serving_size = Column(String)

class DailyStreak(Base):
    __tablename__ = "daily_streaks"
    
    id = Column(Integer, primary_key=True, index=True)
    user_name = Column(String, index=True)
    date = Column(Date, index=True)
    workout_completed = Column(Boolean, default=False)
    progress_logged = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

def init_db():
    """Initialize the database tables"""
    try:
        Base.metadata.create_all(bind=engine)
        migrate_add_email_column()
    except Exception as e:
        print(f"Database initialization error: {e}")
        pass

def migrate_add_email_column():
    """Add email and password columns to user_profiles table if they don't exist"""
    try:
        db = SessionLocal()
        if "sqlite" in DATABASE_URL.lower():
            result = db.execute(text("PRAGMA table_info(user_profiles)"))
            columns = [row[1] for row in result.fetchall()]
            if "email" not in columns:
                db.execute(text("ALTER TABLE user_profiles ADD COLUMN email VARCHAR"))
                db.commit()
                print("Added email column to user_profiles table")
            if "password" not in columns:
                db.execute(text("ALTER TABLE user_profiles ADD COLUMN password VARCHAR"))
                db.commit()
                print("Added password column to user_profiles table")
            if "diet_preference" not in columns:
                db.execute(text("ALTER TABLE user_profiles ADD COLUMN diet_preference VARCHAR"))
                db.commit()
                print("Added diet_preference column to user_profiles table")
        elif "postgresql" in DATABASE_URL.lower():
            result = db.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='user_profiles' AND column_name='email'
            """))
            if not result.fetchone():
                db.execute(text("ALTER TABLE user_profiles ADD COLUMN email VARCHAR UNIQUE"))
                db.commit()
                print("Added email column to user_profiles table")
            
            result = db.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='user_profiles' AND column_name='password'
            """))
            if not result.fetchone():
                db.execute(text("ALTER TABLE user_profiles ADD COLUMN password VARCHAR"))
                db.commit()
                print("Added password column to user_profiles table")
            
            result = db.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name='user_profiles' AND column_name='diet_preference'
            """))
            if not result.fetchone():
                db.execute(text("ALTER TABLE user_profiles ADD COLUMN diet_preference VARCHAR"))
                db.commit()
                print("Added diet_preference column to user_profiles table")
        db.close()
    except Exception as e:
        print(f"Migration error (may be expected if column already exists): {e}")
        pass

def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        return db
    finally:
        pass

@st.cache_resource
def get_cached_engine():
    """Cache database engine for Streamlit"""
    return engine

def seed_food_database():
    """Seed the database with common food items"""
    db = SessionLocal()
    try:
        existing_count = db.query(FoodItem).count()
        if existing_count > 0:
            return
        
        common_foods = [
            {"name": "Chicken Breast (100g)", "calories": 165, "protein": 31, "carbs": 0, "fats": 3.6, "serving_size": "100g"},
            {"name": "Brown Rice (1 cup cooked)", "calories": 216, "protein": 5, "carbs": 45, "fats": 1.8, "serving_size": "1 cup"},
            {"name": "Broccoli (1 cup)", "calories": 55, "protein": 4, "carbs": 11, "fats": 0.6, "serving_size": "1 cup"},
            {"name": "Salmon (100g)", "calories": 208, "protein": 20, "carbs": 0, "fats": 13, "serving_size": "100g"},
            {"name": "Eggs (1 large)", "calories": 72, "protein": 6, "carbs": 0.6, "fats": 5, "serving_size": "1 egg"},
            {"name": "Oatmeal (1 cup cooked)", "calories": 166, "protein": 6, "carbs": 28, "fats": 3.6, "serving_size": "1 cup"},
            {"name": "Banana (1 medium)", "calories": 105, "protein": 1.3, "carbs": 27, "fats": 0.4, "serving_size": "1 medium"},
            {"name": "Greek Yogurt (1 cup)", "calories": 100, "protein": 17, "carbs": 6, "fats": 0.7, "serving_size": "1 cup"},
            {"name": "Almonds (1 oz)", "calories": 164, "protein": 6, "carbs": 6, "fats": 14, "serving_size": "1 oz"},
            {"name": "Sweet Potato (1 medium)", "calories": 103, "protein": 2.3, "carbs": 24, "fats": 0.2, "serving_size": "1 medium"},
            {"name": "Avocado (1/2 fruit)", "calories": 120, "protein": 1.5, "carbs": 6, "fats": 11, "serving_size": "1/2 fruit"},
            {"name": "Quinoa (1 cup cooked)", "calories": 222, "protein": 8, "carbs": 39, "fats": 3.6, "serving_size": "1 cup"},
            {"name": "Spinach (1 cup raw)", "calories": 7, "protein": 0.9, "carbs": 1.1, "fats": 0.1, "serving_size": "1 cup"},
            {"name": "Apple (1 medium)", "calories": 95, "protein": 0.5, "carbs": 25, "fats": 0.3, "serving_size": "1 medium"},
            {"name": "Whole Wheat Bread (1 slice)", "calories": 81, "protein": 4, "carbs": 14, "fats": 1.1, "serving_size": "1 slice"},
            {"name": "Tuna (100g)", "calories": 132, "protein": 28, "carbs": 0, "fats": 1.3, "serving_size": "100g"},
            {"name": "Cottage Cheese (1 cup)", "calories": 163, "protein": 28, "carbs": 6, "fats": 2.3, "serving_size": "1 cup"},
            {"name": "Peanut Butter (2 tbsp)", "calories": 188, "protein": 8, "carbs": 7, "fats": 16, "serving_size": "2 tbsp"},
            {"name": "Milk (1 cup)", "calories": 149, "protein": 8, "carbs": 12, "fats": 8, "serving_size": "1 cup"},
            {"name": "Turkey Breast (100g)", "calories": 135, "protein": 30, "carbs": 0, "fats": 0.7, "serving_size": "100g"},
            {"name": "Blueberries (1 cup)", "calories": 84, "protein": 1.1, "carbs": 21, "fats": 0.5, "serving_size": "1 cup"},
            {"name": "Beef (lean, 100g)", "calories": 250, "protein": 26, "carbs": 0, "fats": 15, "serving_size": "100g"},
            {"name": "Olive Oil (1 tbsp)", "calories": 119, "protein": 0, "carbs": 0, "fats": 13.5, "serving_size": "1 tbsp"},
            {"name": "Pasta (1 cup cooked)", "calories": 220, "protein": 8, "carbs": 43, "fats": 1.3, "serving_size": "1 cup"},
            {"name": "Lentils (1 cup cooked)", "calories": 230, "protein": 18, "carbs": 40, "fats": 0.8, "serving_size": "1 cup"},
        ]
        
        for food in common_foods:
            db.add(FoodItem(**food))
        
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()
