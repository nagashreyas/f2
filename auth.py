import streamlit as st
import bcrypt
from database import get_db, UserProfile
from datetime import datetime

def hash_password(password):
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password, hashed_password):
    """Verify a password against a hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

def register_user(email, password, name, age, gender, height, weight, goal, activity_level, diet_preference):
    """Register a new user"""
    db = get_db()
    try:
        existing_user = db.query(UserProfile).filter(UserProfile.email == email).first()
        if existing_user:
            return False, "Email already registered"
        
        hashed_pw = hash_password(password)
        new_user = UserProfile(
            email=email,
            password=hashed_pw,
            name=name,
            age=age,
            gender=gender,
            height=height,
            current_weight=weight,
            goal=goal,
            activity_level=activity_level,
            diet_preference=diet_preference
        )
        db.add(new_user)
        db.commit()
        return True, "Registration successful"
    except Exception as e:
        db.rollback()
        return False, f"Registration error: {e}"
    finally:
        db.close()

def login_user(email, password):
    """Login a user and return their profile"""
    db = get_db()
    try:
        user = db.query(UserProfile).filter(UserProfile.email == email).first()
        if not user:
            return None, "Invalid email or password"
        
        if not user.password:
            return None, "Invalid email or password"
        
        if verify_password(password, user.password):
            return user, "Login successful"
        else:
            return None, "Invalid email or password"
    except Exception as e:
        return None, "Login error occurred. Please try again."
    finally:
        db.close()

def get_user_profile(email):
    """Get user profile by email"""
    db = get_db()
    try:
        user = db.query(UserProfile).filter(UserProfile.email == email).first()
        return user
    finally:
        db.close()

def update_user_profile(email, **kwargs):
    """Update user profile fields"""
    db = get_db()
    try:
        user = db.query(UserProfile).filter(UserProfile.email == email).first()
        if not user:
            return False, "User not found"
        
        for key, value in kwargs.items():
            if hasattr(user, key) and key != 'password' and key != 'email':
                setattr(user, key, value)
        
        user.updated_at = datetime.utcnow()
        db.commit()
        return True, "Profile updated successfully"
    except Exception as e:
        db.rollback()
        return False, f"Update error: {e}"
    finally:
        db.close()

def initialize_session_state():
    """Initialize session state variables"""
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'user_email' not in st.session_state:
        st.session_state.user_email = None
    if 'user_profile' not in st.session_state:
        st.session_state.user_profile = None

def logout():
    """Logout the current user"""
    st.session_state.authenticated = False
    st.session_state.user_email = None
    st.session_state.user_profile = None
    st.rerun()

def load_user_profile():
    """Load user profile into session state"""
    if st.session_state.authenticated and st.session_state.user_email:
        user = get_user_profile(st.session_state.user_email)
        if user:
            st.session_state.user_profile = {
                'name': user.name,
                'email': user.email,
                'age': user.age,
                'gender': user.gender,
                'height': user.height,
                'weight': user.current_weight,
                'goal': user.goal,
                'activity_level': user.activity_level,
                'diet_preference': user.diet_preference or 'Non-Vegetarian'
            }
