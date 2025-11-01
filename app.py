import streamlit as st
import math
from datetime import datetime, timedelta, date
from database import init_db, get_db, UserProfile, ProgressEntry, MealPlan, FoodItem, DailyStreak, seed_food_database
import json
from auth import initialize_session_state, login_user, register_user, logout, load_user_profile

if 'db_initialized' not in st.session_state:
    init_db()
    seed_food_database()
    st.session_state.db_initialized = True

initialize_session_state()

def show_login_page():
    """Display login and registration page"""
    st.markdown("<h1 style='text-align: center; color: #004d54;'>🏋️ Fitness Planner</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; font-size: 20px;'>Welcome! Please log in or create an account to continue.</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["🔐 Login", "📝 Create Account"])
    
    with tab1:
        st.markdown("### Login to Your Account")
        with st.form("login_form"):
            login_email = st.text_input("Email Address", key="login_email")
            login_password = st.text_input("Password", type="password", key="login_password")
            login_submit = st.form_submit_button("Login", use_container_width=True)
            
            if login_submit:
                if not login_email or not login_password:
                    st.error("Please enter both email and password")
                else:
                    user, message = login_user(login_email, login_password)
                    if user:
                        st.session_state.authenticated = True
                        st.session_state.user_email = login_email
                        load_user_profile()
                        st.success("Login successful! Redirecting...")
                        st.rerun()
                    else:
                        st.error(message)
    
    with tab2:
        st.markdown("### Create Your Account")
        st.info("Fill in your details to get started with personalized fitness tracking!")
        
        with st.form("registration_form"):
            st.markdown("#### 👤 Account Information")
            reg_email = st.text_input("Email Address", key="reg_email", help="Your email for login")
            reg_password = st.text_input("Password", type="password", key="reg_password", help="Choose a secure password")
            reg_password_confirm = st.text_input("Confirm Password", type="password", key="reg_password_confirm")
            
            st.markdown("---")
            st.markdown("#### 📋 Personal Information")
            col1, col2 = st.columns(2)
            
            with col1:
                reg_name = st.text_input("Your Name", help="Your full name")
                reg_age = st.number_input("Age (years)", min_value=15, max_value=100, value=25, step=1)
                reg_height = st.number_input("Height (cm)", min_value=100, max_value=250, value=170, step=1)
            
            with col2:
                reg_gender = st.selectbox("Gender", ["Male", "Female"])
                reg_weight = st.number_input("Weight (kg)", min_value=30, max_value=300, value=70, step=1)
                reg_goal = st.selectbox("Fitness Goal", ["Weight Loss", "Muscle Gain", "Maintenance"])
            
            st.markdown("---")
            st.markdown("#### 🎯 Lifestyle")
            col3, col4 = st.columns(2)
            
            with col3:
                reg_activity = st.selectbox(
                    "Activity Level",
                    [
                        "Sedentary (little or no exercise)",
                        "Lightly active (exercise 1-3 days/week)",
                        "Moderately active (exercise 3-5 days/week)",
                        "Very active (exercise 6-7 days/week)",
                        "Extremely active (physical job or training twice per day)"
                    ]
                )
            
            with col4:
                reg_diet = st.selectbox("Diet Preference", ["Vegetarian", "Non-Vegetarian"])
            
            st.markdown("---")
            reg_submit = st.form_submit_button("Create Account", use_container_width=True)
            
            if reg_submit:
                if not reg_email or not reg_password or not reg_name:
                    st.error("Please fill in all required fields")
                elif reg_password != reg_password_confirm:
                    st.error("Passwords do not match")
                elif len(reg_password) < 6:
                    st.error("Password must be at least 6 characters long")
                else:
                    success, message = register_user(
                        reg_email, reg_password, reg_name, reg_age, reg_gender,
                        reg_height, reg_weight, reg_goal, reg_activity, reg_diet
                    )
                    if success:
                        st.success("Account created successfully! Please log in.")
                        st.balloons()
                    else:
                        st.error(message)

if not st.session_state.authenticated:
    show_login_page()
    st.stop()

def calculate_bmi(weight, height):
    """Calculate BMI given weight in kg and height in cm"""
    height_m = height / 100
    bmi = weight / (height_m ** 2)
    return round(bmi, 1)

def get_bmi_category(bmi):
    """Categorize BMI"""
    if bmi < 18.5:
        return "Underweight", "🔵"
    elif 18.5 <= bmi < 25:
        return "Normal Weight", "🟢"
    elif 25 <= bmi < 30:
        return "Overweight", "🟡"
    else:
        return "Obese", "🔴"

def calculate_bmr(weight, height, age, gender):
    """Calculate Basal Metabolic Rate using Mifflin-St Jeor Equation"""
    if gender == "Male":
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    return bmr

def calculate_tdee(bmr, activity_level):
    """Calculate Total Daily Energy Expenditure"""
    activity_multipliers = {
        "Sedentary (little or no exercise)": 1.2,
        "Lightly active (exercise 1-3 days/week)": 1.375,
        "Moderately active (exercise 3-5 days/week)": 1.55,
        "Very active (exercise 6-7 days/week)": 1.725,
        "Extremely active (physical job or training twice per day)": 1.9
    }
    return bmr * activity_multipliers[activity_level]

def get_calorie_target(tdee, goal):
    """Calculate calorie target based on goal"""
    if goal == "Weight Loss":
        return int(tdee - 500), "500 calorie deficit for safe weight loss (0.5 kg/week)"
    elif goal == "Muscle Gain":
        return int(tdee + 300), "300 calorie surplus for muscle building"
    else:
        return int(tdee), "Maintenance calories"

def get_macros(calories, goal):
    """Calculate macronutrient breakdown"""
    if goal == "Weight Loss":
        protein_ratio = 0.35
        carb_ratio = 0.35
        fat_ratio = 0.30
    elif goal == "Muscle Gain":
        protein_ratio = 0.30
        carb_ratio = 0.45
        fat_ratio = 0.25
    else:
        protein_ratio = 0.30
        carb_ratio = 0.40
        fat_ratio = 0.30
    
    protein_g = int((calories * protein_ratio) / 4)
    carbs_g = int((calories * carb_ratio) / 4)
    fat_g = int((calories * fat_ratio) / 9)
    
    return protein_g, carbs_g, fat_g

def calculate_water_intake(weight, activity_level, goal):
    """Calculate daily water intake in liters"""
    base_water = weight * 0.033
    
    activity_bonus = {
        "Sedentary (little or no exercise)": 0,
        "Lightly active (exercise 1-3 days/week)": 0.5,
        "Moderately active (exercise 3-5 days/week)": 1.0,
        "Very active (exercise 6-7 days/week)": 1.5,
        "Extremely active (physical job or training twice per day)": 2.0
    }
    
    total_water = base_water + activity_bonus.get(activity_level, 0)
    
    if goal == "Weight Loss":
        total_water += 0.5
    elif goal == "Muscle Gain":
        total_water += 0.75
    
    return round(total_water, 1)

def update_daily_streak(user_name, streak_date, workout_completed=False, progress_logged=False):
    """Update or create a daily streak record"""
    db = get_db()
    try:
        existing_streak = db.query(DailyStreak).filter_by(
            user_name=user_name,
            date=streak_date
        ).first()
        
        if existing_streak:
            if workout_completed:
                existing_streak.workout_completed = True
            if progress_logged:
                existing_streak.progress_logged = True
            db.commit()
        else:
            new_streak = DailyStreak(
                user_name=user_name,
                date=streak_date,
                workout_completed=workout_completed,
                progress_logged=progress_logged
            )
            db.add(new_streak)
            db.commit()
    except Exception as e:
        db.rollback()
        print(f"Error updating streak: {e}")
    finally:
        db.close()

def calculate_streak(user_name, streak_type="progress"):
    """Calculate current and longest streak for a user"""
    db = get_db()
    try:
        all_streaks = db.query(DailyStreak).filter_by(user_name=user_name).order_by(DailyStreak.date.desc()).all()
        
        if not all_streaks:
            return 0, 0
        
        current_streak = 0
        longest_streak = 0
        temp_streak = 0
        
        today = date.today()
        expected_date = today
        
        for streak_record in all_streaks:
            is_completed = False
            if streak_type == "progress":
                is_completed = streak_record.progress_logged
            elif streak_type == "workout":
                is_completed = streak_record.workout_completed
            
            if streak_record.date == expected_date and is_completed:
                temp_streak += 1
                expected_date = expected_date - timedelta(days=1)
                
                if temp_streak > longest_streak:
                    longest_streak = temp_streak
                
                if streak_record.date >= today - timedelta(days=temp_streak):
                    current_streak = temp_streak
            elif streak_record.date < expected_date:
                if is_completed:
                    temp_streak = 1
                    expected_date = streak_record.date - timedelta(days=1)
                    if temp_streak > longest_streak:
                        longest_streak = temp_streak
                else:
                    temp_streak = 0
                    expected_date = streak_record.date - timedelta(days=1)
        
        if current_streak == 0 and temp_streak > 0:
            today_record = db.query(DailyStreak).filter_by(user_name=user_name, date=today).first()
            if today_record:
                if (streak_type == "progress" and today_record.progress_logged) or \
                   (streak_type == "workout" and today_record.workout_completed):
                    current_streak = 1
        
        return current_streak, longest_streak
    except Exception as e:
        print(f"Error calculating streak: {e}")
        return 0, 0
    finally:
        db.close()

def get_streak_message(streak_count):
    """Get celebration message for streak milestones"""
    if streak_count >= 100:
        return "🏆 LEGENDARY! 100+ day streak!", "#FFD700"
    elif streak_count >= 60:
        return "💎 DIAMOND streak! Keep going!", "#00CED1"
    elif streak_count >= 30:
        return "🔥 One month strong! Amazing!", "#FF6347"
    elif streak_count >= 7:
        return "⭐ One week streak! Great job!", "#FFA500"
    elif streak_count >= 3:
        return "💪 Building momentum!", "#90EE90"
    elif streak_count >= 1:
        return "🎯 Started your streak!", "#87CEEB"
    else:
        return "Start your streak today!", "#CCCCCC"

def generate_weekly_meal_plan(calories, goal, diet_type="vegetarian"):
    """Generate a detailed 7-day Indian meal plan"""
    protein_g, carbs_g, fat_g = get_macros(calories, goal)
    
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    meal_plan = {}
    
    if diet_type == "vegetarian":
        if goal == "Weight Loss":
            breakfast_options = [
                "Poha (flattened rice) with vegetables and peanuts",
                "Moong dal chilla (2) with mint chutney",
                "Oats upma with vegetables",
                "Besan chilla (2) with curd and green chutney",
                "Idli (3) with sambar and coconut chutney",
                "Vegetable daliya (broken wheat) with curd",
                "Ragi dosa (2) with vegetable sambar"
            ]
            lunch_options = [
                "Brown rice (1 cup) with dal, mixed vegetable curry, and salad",
                "Roti (2) with rajma curry and cucumber raita",
                "Quinoa khichdi with curd and papad",
                "Multigrain roti (2) with palak paneer and salad",
                "Brown rice pulao with chana dal and raita",
                "Roti (2) with mixed dal and bhindi sabzi",
                "Millet roti (2) with moong dal and lauki sabzi"
            ]
            dinner_options = [
                "Vegetable soup with grilled paneer salad",
                "Moong dal khichdi with curd and roasted papad",
                "Roti (1) with palak dal and cucumber salad",
                "Vegetable clear soup with roasted chana",
                "Roti (1) with mixed vegetable curry and salad",
                "Quinoa upma with vegetables",
                "Roti (1) with dal tadka and steamed vegetables"
            ]
            snacks = "Roasted makhana, sprouted moong, buttermilk, or handful of almonds"
            
        elif goal == "Muscle Gain":
            breakfast_options = [
                "Paratha (2) with paneer bhurji and banana shake",
                "Oats with banana, peanut butter, and protein powder",
                "Poha with peanuts, curd, and boiled eggs (3)",
                "Besan chilla (3) with paneer stuffing and lassi",
                "Dosa (3) with sambar, chutney, and milk",
                "Upma with nuts, paneer, and fruit smoothie",
                "Aloo paratha (2) with curd and protein shake"
            ]
            lunch_options = [
                "Brown rice (2 cups) with rajma curry, paneer, and curd",
                "Roti (3) with chana masala, vegetables, and lassi",
                "Rice (2 cups) with dal makhani and paneer bhurji",
                "Roti (3) with soyabean curry and mixed vegetables",
                "Chole rice (2 cups) with paneer tikka and raita",
                "Roti (3) with black chana curry and vegetable salad",
                "Brown rice (2 cups) with kidney beans and tofu curry"
            ]
            dinner_options = [
                "Roti (2) with paneer curry, dal, and mixed vegetables",
                "Brown rice (1.5 cups) with dal and soya chunks curry",
                "Roti (2) with rajma, vegetables, and curd",
                "Rice (1.5 cups) with paneer makhani and salad",
                "Roti (2) with chana dal and mixed vegetable curry",
                "Brown rice (1.5 cups) with tofu masala and dal",
                "Roti (2) with paneer bhurji and moong dal"
            ]
            snacks = "Protein shake, paneer cubes, roasted chana, nuts, or banana with peanut butter"
            
        else:
            breakfast_options = [
                "Idli (3) with sambar and coconut chutney",
                "Poha with peanuts and a glass of milk",
                "Ragi porridge with nuts and banana",
                "Upma with vegetables and coconut chutney",
                "Paratha (2) with curd and pickle",
                "Dosa (2) with sambar and chutney",
                "Oats with milk, almonds, and honey"
            ]
            lunch_options = [
                "Roti (2) with dal, vegetable sabzi, and curd",
                "Rice (1 cup) with sambar, rasam, and vegetables",
                "Roti (2) with chana curry and mixed salad",
                "Brown rice with dal tadka and bhindi sabzi",
                "Roti (2) with paneer curry and cucumber raita",
                "Rice pulao with dal and vegetable raita",
                "Roti (2) with rajma and mixed vegetables"
            ]
            dinner_options = [
                "Roti (2) with dal and seasonal vegetables",
                "Khichdi with curd and papad",
                "Roti (2) with mixed vegetables and raita",
                "Rice (1 cup) with sambar and stir-fried vegetables",
                "Roti (2) with palak dal and salad",
                "Vegetable pulao with raita and papad",
                "Roti (2) with moong dal and aloo sabzi"
            ]
            snacks = "Fresh fruit, roasted makhana, buttermilk, or handful of nuts"
    
    else:
        if goal == "Weight Loss":
            breakfast_options = [
                "Poha with vegetables and peanuts",
                "Moong dal chilla (2) with mint chutney",
                "Egg omelette (2 eggs) with roti (1) and tomato",
                "Oats upma with vegetables",
                "Idli (3) with sambar and coconut chutney",
                "Besan chilla (2) with curd and green chutney",
                "Ragi dosa (2) with vegetable sambar"
            ]
            lunch_options = [
                "Grilled chicken (150g) with brown rice and salad",
                "Roti (2) with rajma curry and cucumber raita",
                "Chicken tikka (150g) with quinoa and raita",
                "Brown rice with dal and mixed vegetable curry",
                "Roti (2) with fish curry and cucumber salad",
                "Quinoa khichdi with curd and papad",
                "Grilled fish (150g) with vegetables and brown rice"
            ]
            dinner_options = [
                "Vegetable soup with paneer salad",
                "Moong dal khichdi with curd and roasted papad",
                "Roti (1) with palak dal and cucumber salad",
                "Vegetable clear soup with steamed vegetables",
                "Roti (1) with mixed vegetable curry and salad",
                "Quinoa upma with vegetables",
                "Roti (1) with dal tadka and steamed vegetables"
            ]
            snacks = "Boiled eggs (on some days), roasted makhana, buttermilk, or almonds"
            
        elif goal == "Muscle Gain":
            breakfast_options = [
                "Paratha (2) with paneer bhurji and banana shake",
                "Oats with banana, peanut butter, and protein powder",
                "Egg omelette (3 eggs) with roti (2) and milk",
                "Besan chilla (3) with paneer stuffing and lassi",
                "Dosa (3) with sambar, chutney, and milk",
                "Upma with nuts, paneer, and fruit smoothie",
                "Aloo paratha (2) with curd and protein shake"
            ]
            lunch_options = [
                "Brown rice (2 cups) with chicken curry, dal, and curd",
                "Roti (3) with chana masala, paneer, and raita",
                "Rice (2 cups) with fish curry and mixed vegetables",
                "Roti (3) with soyabean curry and mixed vegetables",
                "Brown rice (2 cups) with chicken tikka and raita",
                "Roti (3) with rajma curry and vegetable salad",
                "Brown rice (2 cups) with grilled fish and dal"
            ]
            dinner_options = [
                "Roti (2) with paneer curry, dal, and mixed vegetables",
                "Brown rice (1.5 cups) with dal and mixed vegetables",
                "Roti (2) with chana dal and mixed vegetable curry",
                "Rice (1.5 cups) with paneer makhani and salad",
                "Roti (2) with dal and soya chunks curry",
                "Brown rice (1.5 cups) with tofu masala and dal",
                "Roti (2) with rajma and moong dal"
            ]
            snacks = "Protein shake, boiled eggs (on some days), paneer cubes, or roasted chana"
            
        else:
            breakfast_options = [
                "Idli (3) with sambar and coconut chutney",
                "Poha with peanuts and a glass of milk",
                "Egg omelette (2 eggs) with roti (2) and chutney",
                "Ragi porridge with nuts and banana",
                "Upma with vegetables and coconut chutney",
                "Paratha (2) with curd and pickle",
                "Dosa (2) with sambar and chutney"
            ]
            lunch_options = [
                "Roti (2) with chicken curry, dal, and salad",
                "Rice (1 cup) with sambar, rasam, and vegetables",
                "Roti (2) with fish curry and mixed vegetables",
                "Brown rice with dal and mixed vegetable curry",
                "Roti (2) with paneer curry and cucumber raita",
                "Rice pulao with dal and vegetable raita",
                "Roti (2) with grilled chicken (100g) and dal"
            ]
            dinner_options = [
                "Roti (2) with dal and seasonal vegetables",
                "Khichdi with curd and papad",
                "Roti (2) with mixed vegetables and raita",
                "Rice (1 cup) with sambar and stir-fried vegetables",
                "Roti (2) with palak dal and salad",
                "Vegetable pulao with raita and papad",
                "Roti (2) with moong dal and mixed vegetables"
            ]
            snacks = "Boiled eggs (on some days), fresh fruit, roasted chana, or buttermilk"
    
    for i, day in enumerate(days):
        meal_plan[day] = {
            "breakfast": breakfast_options[i],
            "lunch": lunch_options[i],
            "dinner": dinner_options[i],
            "snacks": snacks
        }
    
    return meal_plan

def generate_detailed_workout_routine(goal, bmi_category, age):
    """Generate detailed workout routines with exercises, sets, reps"""
    fitness_level = "beginner" if bmi_category in ["Obese", "Underweight"] or age > 50 else "intermediate"
    
    routines = {}
    
    if goal == "Weight Loss":
        if fitness_level == "beginner":
            routines = {
                "Monday - Cardio & Core": [
                    {"exercise": "Warm-up: 5 min walking", "sets": "1", "reps": "5 min", "rest": "-"},
                    {"exercise": "Brisk Walking", "sets": "1", "reps": "30 min", "rest": "-"},
                    {"exercise": "Bodyweight Squats", "sets": "2", "reps": "10-12", "rest": "60s"},
                    {"exercise": "Modified Push-ups", "sets": "2", "reps": "8-10", "rest": "60s"},
                    {"exercise": "Plank", "sets": "2", "reps": "20-30s", "rest": "60s"},
                    {"exercise": "Cooldown: Stretching", "sets": "1", "reps": "10 min", "rest": "-"}
                ],
                "Tuesday - Rest or Light Activity": [
                    {"exercise": "Gentle yoga or stretching", "sets": "1", "reps": "20-30 min", "rest": "-"}
                ],
                "Wednesday - Full Body": [
                    {"exercise": "Warm-up: Light cardio", "sets": "1", "reps": "5 min", "rest": "-"},
                    {"exercise": "Lunges", "sets": "2", "reps": "10 each leg", "rest": "60s"},
                    {"exercise": "Wall Push-ups", "sets": "2", "reps": "10-12", "rest": "60s"},
                    {"exercise": "Seated Rows (resistance band)", "sets": "2", "reps": "12", "rest": "60s"},
                    {"exercise": "Bicycle Crunches", "sets": "2", "reps": "15", "rest": "60s"},
                    {"exercise": "Cooldown: Stretching", "sets": "1", "reps": "10 min", "rest": "-"}
                ],
                "Thursday - Cardio": [
                    {"exercise": "Swimming or Cycling", "sets": "1", "reps": "25-30 min", "rest": "-"}
                ],
                "Friday - Lower Body": [
                    {"exercise": "Warm-up", "sets": "1", "reps": "5 min", "rest": "-"},
                    {"exercise": "Squats", "sets": "3", "reps": "12", "rest": "60s"},
                    {"exercise": "Step-ups", "sets": "2", "reps": "10 each leg", "rest": "60s"},
                    {"exercise": "Glute Bridges", "sets": "2", "reps": "15", "rest": "60s"},
                    {"exercise": "Calf Raises", "sets": "2", "reps": "15", "rest": "45s"},
                    {"exercise": "Cooldown", "sets": "1", "reps": "10 min", "rest": "-"}
                ],
                "Saturday - Active Recovery": [
                    {"exercise": "Walking or light yoga", "sets": "1", "reps": "30-45 min", "rest": "-"}
                ],
                "Sunday - Rest": [
                    {"exercise": "Complete rest or gentle stretching", "sets": "-", "reps": "-", "rest": "-"}
                ]
            }
        else:
            routines = {
                "Monday - HIIT & Strength": [
                    {"exercise": "Warm-up: Jogging", "sets": "1", "reps": "5 min", "rest": "-"},
                    {"exercise": "Burpees", "sets": "3", "reps": "10", "rest": "45s"},
                    {"exercise": "Jump Squats", "sets": "3", "reps": "12", "rest": "45s"},
                    {"exercise": "Mountain Climbers", "sets": "3", "reps": "20", "rest": "45s"},
                    {"exercise": "Push-ups", "sets": "3", "reps": "12-15", "rest": "60s"},
                    {"exercise": "Plank", "sets": "3", "reps": "45-60s", "rest": "60s"}
                ],
                "Tuesday - Cardio": [
                    {"exercise": "Running/Jogging", "sets": "1", "reps": "35-40 min", "rest": "-"}
                ],
                "Wednesday - Full Body Strength": [
                    {"exercise": "Squats", "sets": "4", "reps": "15", "rest": "60s"},
                    {"exercise": "Dumbbell Rows", "sets": "3", "reps": "12 each arm", "rest": "60s"},
                    {"exercise": "Lunges", "sets": "3", "reps": "12 each leg", "rest": "60s"},
                    {"exercise": "Dumbbell Press", "sets": "3", "reps": "12", "rest": "60s"},
                    {"exercise": "Russian Twists", "sets": "3", "reps": "20", "rest": "45s"}
                ],
                "Thursday - HIIT Cardio": [
                    {"exercise": "20 min HIIT: 30s sprint, 30s walk", "sets": "20", "reps": "30s/30s", "rest": "-"}
                ],
                "Friday - Upper Body & Core": [
                    {"exercise": "Push-ups", "sets": "4", "reps": "15", "rest": "60s"},
                    {"exercise": "Dips", "sets": "3", "reps": "12", "rest": "60s"},
                    {"exercise": "Shoulder Press", "sets": "3", "reps": "12", "rest": "60s"},
                    {"exercise": "Plank Variations", "sets": "3", "reps": "60s", "rest": "60s"},
                    {"exercise": "Leg Raises", "sets": "3", "reps": "15", "rest": "60s"}
                ],
                "Saturday - Active Recovery": [
                    {"exercise": "Cycling or swimming", "sets": "1", "reps": "30-45 min", "rest": "-"}
                ],
                "Sunday - Rest": [
                    {"exercise": "Rest day with light stretching", "sets": "-", "reps": "-", "rest": "-"}
                ]
            }
            
    elif goal == "Muscle Gain":
        routines = {
            "Monday - Chest & Triceps": [
                {"exercise": "Warm-up", "sets": "1", "reps": "5-10 min", "rest": "-"},
                {"exercise": "Bench Press", "sets": "4", "reps": "8-12", "rest": "90s"},
                {"exercise": "Incline Dumbbell Press", "sets": "3", "reps": "10-12", "rest": "90s"},
                {"exercise": "Chest Flyes", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Tricep Dips", "sets": "3", "reps": "10-12", "rest": "60s"},
                {"exercise": "Tricep Pushdowns", "sets": "3", "reps": "12-15", "rest": "60s"},
                {"exercise": "Overhead Tricep Extension", "sets": "3", "reps": "12", "rest": "60s"}
            ],
            "Tuesday - Back & Biceps": [
                {"exercise": "Warm-up", "sets": "1", "reps": "5-10 min", "rest": "-"},
                {"exercise": "Deadlifts", "sets": "4", "reps": "8-10", "rest": "120s"},
                {"exercise": "Pull-ups/Lat Pulldowns", "sets": "4", "reps": "10-12", "rest": "90s"},
                {"exercise": "Barbell Rows", "sets": "3", "reps": "10-12", "rest": "90s"},
                {"exercise": "Bicep Curls", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Hammer Curls", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Face Pulls", "sets": "3", "reps": "15", "rest": "60s"}
            ],
            "Wednesday - Rest or Light Cardio": [
                {"exercise": "20-30 min light cardio or rest", "sets": "1", "reps": "20-30 min", "rest": "-"}
            ],
            "Thursday - Legs": [
                {"exercise": "Warm-up", "sets": "1", "reps": "5-10 min", "rest": "-"},
                {"exercise": "Squats", "sets": "4", "reps": "8-12", "rest": "120s"},
                {"exercise": "Leg Press", "sets": "3", "reps": "12-15", "rest": "90s"},
                {"exercise": "Romanian Deadlifts", "sets": "3", "reps": "10-12", "rest": "90s"},
                {"exercise": "Leg Curls", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Leg Extensions", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Calf Raises", "sets": "4", "reps": "15-20", "rest": "60s"}
            ],
            "Friday - Shoulders & Abs": [
                {"exercise": "Warm-up", "sets": "1", "reps": "5-10 min", "rest": "-"},
                {"exercise": "Overhead Press", "sets": "4", "reps": "8-12", "rest": "90s"},
                {"exercise": "Lateral Raises", "sets": "3", "reps": "12-15", "rest": "60s"},
                {"exercise": "Front Raises", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Rear Delt Flyes", "sets": "3", "reps": "12-15", "rest": "60s"},
                {"exercise": "Planks", "sets": "3", "reps": "60s", "rest": "60s"},
                {"exercise": "Hanging Leg Raises", "sets": "3", "reps": "12-15", "rest": "60s"}
            ],
            "Saturday - Active Recovery": [
                {"exercise": "Light cardio (20-30 min)", "sets": "1", "reps": "20-30 min", "rest": "-"},
                {"exercise": "Stretching and mobility work", "sets": "1", "reps": "15 min", "rest": "-"}
            ],
            "Sunday - Rest": [
                {"exercise": "Complete rest day", "sets": "-", "reps": "-", "rest": "-"}
            ]
        }
        
    else:
        routines = {
            "Monday - Full Body": [
                {"exercise": "Warm-up", "sets": "1", "reps": "5-10 min", "rest": "-"},
                {"exercise": "Squats", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Push-ups", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Dumbbell Rows", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Lunges", "sets": "3", "reps": "10 each leg", "rest": "60s"},
                {"exercise": "Plank", "sets": "3", "reps": "45s", "rest": "60s"}
            ],
            "Tuesday - Cardio": [
                {"exercise": "Running, cycling, or swimming", "sets": "1", "reps": "30 min", "rest": "-"}
            ],
            "Wednesday - Upper Body": [
                {"exercise": "Warm-up", "sets": "1", "reps": "5-10 min", "rest": "-"},
                {"exercise": "Bench Press or Push-ups", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Shoulder Press", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Bicep Curls", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Tricep Extensions", "sets": "3", "reps": "12", "rest": "60s"}
            ],
            "Thursday - Active Recovery": [
                {"exercise": "Yoga or stretching", "sets": "1", "reps": "30 min", "rest": "-"}
            ],
            "Friday - Lower Body": [
                {"exercise": "Warm-up", "sets": "1", "reps": "5-10 min", "rest": "-"},
                {"exercise": "Squats", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Deadlifts or Romanian Deadlifts", "sets": "3", "reps": "10", "rest": "90s"},
                {"exercise": "Leg Press", "sets": "3", "reps": "12", "rest": "60s"},
                {"exercise": "Calf Raises", "sets": "3", "reps": "15", "rest": "45s"}
            ],
            "Saturday - Cardio": [
                {"exercise": "Moderate cardio activity", "sets": "1", "reps": "30-40 min", "rest": "-"}
            ],
            "Sunday - Rest": [
                {"exercise": "Rest day", "sets": "-", "reps": "-", "rest": "-"}
            ]
        }
    
    return routines

st.set_page_config(page_title="Health & Fitness Planner", page_icon="💪", layout="wide")

st.markdown("""
<style>
    /* Global Color Palette */
    :root {
        --primary-teal: #006D77;
        --accent-coral: #FF6F61;
        --soft-mint: #E6FFFA;
        --warm-neutral: #F5F5F5;
    }
    
    /* Enhanced Cards */
    .metric-card {
        background: linear-gradient(135deg, #006D77 0%, #00A8B5 100%);
        padding: 20px;
        border-radius: 15px;
        box-shadow: 0 8px 20px rgba(0,0,0,0.1);
        color: white;
        text-align: center;
    }
    
    /* Section Headers */
    .section-header {
        color: #005057;
        font-weight: 800;
        font-size: 32px;
        margin-bottom: 20px;
        border-left: 5px solid #FF6F61;
        padding-left: 15px;
    }
    
    /* Info Cards */
    .info-card {
        background: white;
        padding: 25px;
        border-radius: 15px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.08);
        margin: 15px 0;
    }
    
    /* Pill Badges */
    .pill-badge {
        display: inline-block;
        padding: 8px 16px;
        border-radius: 20px;
        background: #FF6F61;
        color: white;
        font-weight: 600;
        font-size: 14px;
        margin: 5px;
    }
    
    /* Improved Typography - Make everything more visible */
    .stApp {
        background-color: #FFFFFF;
    }
    
    /* Headers - Darker and Bigger */
    h1 {
        color: #004d54 !important;
        font-weight: 800 !important;
        font-size: 2.5rem !important;
    }
    
    h2 {
        color: #005057 !important;
        font-weight: 700 !important;
        font-size: 2rem !important;
    }
    
    h3 {
        color: #006D77 !important;
        font-weight: 700 !important;
        font-size: 1.5rem !important;
    }
    
    h4 {
        color: #000000 !important;
        font-weight: 800 !important;
        font-size: 1.4rem !important;
    }
    
    /* All paragraph text - Much darker and bigger */
    p, li, span, div {
        color: #000000 !important;
        font-size: 1.1rem !important;
        line-height: 1.6 !important;
    }
    
    /* Labels - Make very visible */
    label {
        color: #000000 !important;
        font-weight: 700 !important;
        font-size: 1.2rem !important;
    }
    
    /* Streamlit specific label styling */
    .stTextInput label, .stNumberInput label, .stSelectbox label, .stCheckbox label {
        color: #000000 !important;
        font-weight: 700 !important;
        font-size: 1.25rem !important;
    }
    
    /* Input fields text */
    input, textarea, select {
        color: #000000 !important;
        font-size: 1.2rem !important;
        font-weight: 600 !important;
        background-color: #FFFFFF !important;
        cursor: text !important;
    }
    
    /* Show text cursor in all input fields */
    .stTextInput input,
    .stNumberInput input,
    .stTextArea textarea {
        cursor: text !important;
        caret-color: #000000 !important;
    }
    
    /* Make caret visible and blinking */
    input:focus, textarea:focus {
        caret-color: #000000 !important;
        outline: 2px solid #4CAF50 !important;
        outline-offset: 0px !important;
    }
    
    /* Ensure input fields are focusable */
    .stTextInput input:focus,
    .stNumberInput input:focus {
        caret-color: #000000 !important;
        cursor: text !important;
    }
    
    /* Show pointer cursor for select boxes */
    .stSelectbox select,
    .stSelectbox div[role="button"] {
        cursor: pointer !important;
    }
    
    /* Streamlit input field text */
    .stTextInput input, .stNumberInput input, .stSelectbox select {
        color: #000000 !important;
        font-size: 1.2rem !important;
        font-weight: 600 !important;
    }
    
    /* Selectbox dropdown styling */
    .stSelectbox > div > div {
        color: #000000 !important;
        font-weight: 700 !important;
        font-size: 1.2rem !important;
        background-color: #FFFFFF !important;
    }
    
    /* Selectbox selected value */
    .stSelectbox [data-baseweb="select"] > div {
        color: #000000 !important;
        font-weight: 700 !important;
        font-size: 1.2rem !important;
    }
    
    /* Selectbox options in dropdown */
    [role="option"] {
        color: #000000 !important;
        font-weight: 700 !important;
        font-size: 1.2rem !important;
        background-color: #FFFFFF !important;
    }
    
    /* Dropdown menu items */
    [role="listbox"] [role="option"] {
        color: #000000 !important;
        font-weight: 700 !important;
        font-size: 1.2rem !important;
    }
    
    /* Dropdown menu items on hover */
    [role="option"]:hover {
        background-color: #E3F2FD !important;
        color: #000000 !important;
    }
    
    /* Selectbox selected option */
    [data-baseweb="select"] span {
        color: #000000 !important;
        font-weight: 700 !important;
    }
    
    /* All dropdown list items */
    ul[role="listbox"] li {
        color: #000000 !important;
        font-weight: 700 !important;
        font-size: 1.2rem !important;
    }
    
    /* Dropdown menu background */
    [data-baseweb="popover"] {
        background-color: #FFFFFF !important;
    }
    
    /* Selectbox dropdown text */
    .stSelectbox div[data-baseweb="select"] div {
        color: #000000 !important;
        font-weight: 700 !important;
    }
    
    /* Better contrast for info boxes */
    .stAlert {
        background-color: #E3F2FD !important;
        border-left: 5px solid #2196F3 !important;
    }
    
    .stAlert p, .stAlert strong, .stAlert li, .stAlert span {
        color: #000000 !important;
        font-size: 1.1rem !important;
        font-weight: 500 !important;
    }
    
    /* Success boxes */
    .stSuccess {
        background-color: #E8F5E9 !important;
        border-left: 5px solid #4CAF50 !important;
    }
    
    .stSuccess p {
        color: #000000 !important;
        font-size: 1.1rem !important;
        font-weight: 600 !important;
    }
    
    /* Warning boxes */
    .stWarning {
        background-color: #FFF3E0 !important;
        border-left: 5px solid #FF9800 !important;
    }
    
    .stWarning p {
        color: #000000 !important;
        font-size: 1.1rem !important;
        font-weight: 600 !important;
    }
    
    /* Metric values - Make very visible */
    [data-testid="stMetricValue"] {
        color: #000000 !important;
        font-size: 2rem !important;
        font-weight: 700 !important;
    }
    
    [data-testid="stMetricLabel"] {
        color: #000000 !important;
        font-size: 1.2rem !important;
        font-weight: 600 !important;
    }
    
    /* Expander text */
    .streamlit-expanderHeader {
        color: #000000 !important;
        font-size: 1.2rem !important;
        font-weight: 600 !important;
    }
    
    /* Button Enhancements - Bigger and more visible */
    .stButton>button {
        background: linear-gradient(135deg, #FF6F61 0%, #FF9A8D 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 16px 32px !important;
        font-weight: 700 !important;
        font-size: 1.2rem !important;
        box-shadow: 0 4px 12px rgba(255,111,97,0.3) !important;
        transition: all 0.3s ease !important;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.2) !important;
    }
    
    .stButton>button:hover {
        box-shadow: 0 6px 16px rgba(255,111,97,0.4) !important;
        transform: translateY(-2px) !important;
    }
    
    /* All button text must be white */
    .stButton>button p, .stButton>button span, .stButton>button div {
        color: #FFFFFF !important;
        font-weight: 700 !important;
    }
    
    /* Form submit buttons */
    .stFormSubmitButton>button {
        background: linear-gradient(135deg, #4CAF50 0%, #66BB6A 100%) !important;
        color: #FFFFFF !important;
        font-size: 1.3rem !important;
        font-weight: 700 !important;
        padding: 18px 36px !important;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.2) !important;
    }
    
    .stFormSubmitButton>button p, .stFormSubmitButton>button span, .stFormSubmitButton>button div {
        color: #FFFFFF !important;
        font-weight: 700 !important;
    }
    
    /* Download buttons */
    .stDownloadButton>button {
        background: linear-gradient(135deg, #2196F3 0%, #42A5F5 100%) !important;
        color: #FFFFFF !important;
        font-size: 1.2rem !important;
        font-weight: 700 !important;
        padding: 16px 32px !important;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.2) !important;
    }
    
    .stDownloadButton>button p, .stDownloadButton>button span, .stDownloadButton>button div {
        color: #FFFFFF !important;
        font-weight: 700 !important;
    }
    
    /* Sidebar text */
    .css-1d391kg, .css-17lntkn {
        color: #000000 !important;
        font-size: 1.1rem !important;
    }
    
    /* Sidebar background */
    [data-testid="stSidebar"] {
        background-color: #F5F5F5 !important;
    }
    
    /* Sidebar content */
    [data-testid="stSidebar"] * {
        color: #000000 !important;
    }
    
    /* Hide "Press Enter to submit form" message */
    .stTextInput > div > div > input + div,
    .stNumberInput > div > div > input + div {
        display: none !important;
    }
    
    /* Hide form instructions */
    [data-testid="InputInstructions"] {
        display: none !important;
    }
    
    /* Hide any instruction text below inputs */
    .stTextInput .instructions,
    .stNumberInput .instructions,
    .stSelectbox .instructions {
        display: none !important;
    }
    
    /* Radio button text */
    .stRadio label {
        color: #000000 !important;
        font-size: 1.25rem !important;
        font-weight: 700 !important;
    }
    
    /* Sidebar radio buttons - section navigation */
    .stRadio > label > div[data-testid="stMarkdownContainer"] > p {
        color: #000000 !important;
        font-size: 1.25rem !important;
        font-weight: 700 !important;
    }
    
    /* Radio button labels in sidebar */
    [role="radiogroup"] label {
        color: #000000 !important;
        font-weight: 700 !important;
        font-size: 1.25rem !important;
    }
    
    /* Radio button text spans */
    .stRadio label span {
        color: #000000 !important;
        font-weight: 700 !important;
    }
</style>
""", unsafe_allow_html=True)

load_user_profile()

st.sidebar.title("🏋️ Fitness Planner")

if st.session_state.user_profile:
    st.sidebar.markdown(f"**👤 Welcome, {st.session_state.user_profile['name']}!**")
    st.sidebar.markdown(f"📧 {st.session_state.user_profile['email']}")
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        logout()

st.sidebar.markdown("---")
st.sidebar.markdown("### Choose a Section")
page = st.sidebar.radio("", ["🏠 Home & BMI Calculator", "📅 Weekly Meal Planner", "💪 Workout Routines", "🍴 Meal Database & Planning", "📊 Progress Tracker"], label_visibility="collapsed")

st.sidebar.markdown("---")
st.sidebar.success("""
**💡 Quick Guide:**  
1️⃣ Start with BMI Calculator  
2️⃣ Get your personalized plans  
3️⃣ Track your progress  
4️⃣ Stay consistent!
""")

if page == "🏠 Home & BMI Calculator":
    st.markdown("<h1 style='text-align: center; color: #004d54;'>💪 Personalized Health & Fitness Planner</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; font-size: 22px; color: #000000; font-weight: 500;'>Your personalized health and fitness plan!</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.session_state.user_profile:
        profile = st.session_state.user_profile
        name = profile['name']
        email = profile['email']
        age = profile['age']
        gender = profile['gender']
        height = profile['height']
        weight = profile['weight']
        goal = profile['goal']
        activity_level = profile['activity_level']
        diet_preference = profile['diet_preference']
        
        st.success(f"👋 **Welcome back, {name}!** Here's your personalized health plan based on your profile.")
        
        bmi = calculate_bmi(weight, height)
        bmi_category, emoji = get_bmi_category(bmi)
        
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<h2 class="section-header">📊 Your BMI Analysis</h2>', unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(f"""
            <div class="info-card" style="background: linear-gradient(135deg, #006D77 0%, #00A8B5 100%); color: white; text-align: center;">
                <h4 style="color: white; margin: 0;">BMI Value</h4>
                <h1 style="color: white; font-size: 48px; margin: 10px 0;">{bmi}</h1>
            </div>
            """, unsafe_allow_html=True)
        with col2:
            st.markdown(f"""
            <div class="info-card" style="background: linear-gradient(135deg, #FF6F61 0%, #FF9A8D 100%); color: white; text-align: center;">
                <h4 style="color: white; margin: 0;">Your Goal</h4>
                <h2 style="color: white; font-size: 28px; margin: 10px 0;">{goal}</h2>
            </div>
            """, unsafe_allow_html=True)
        with col3:
            st.markdown(f"""
            <div class="info-card" style="background: linear-gradient(135deg, #17A2B8 0%, #5DADE2 100%); color: white; text-align: center;">
                <h4 style="color: white; margin: 0;">Diet Type</h4>
                <h2 style="color: white; font-size: 28px; margin: 10px 0;">{diet_preference}</h2>
            </div>
            """, unsafe_allow_html=True)
        
        bmi_min, bmi_max = 15, 40
        bmi_progress = min(max((bmi - bmi_min) / (bmi_max - bmi_min), 0), 1)
        st.progress(bmi_progress, text=f"BMI: {bmi} on scale (15-40)")
        
        if bmi_category == "Underweight":
            category_color = "#E3F2FD"
            text_color = "#1565C0"
            gradient = "linear-gradient(135deg, #64B5F6 0%, #42A5F5 100%)"
        elif bmi_category == "Normal Weight":
            category_color = "#E8F5E9"
            text_color = "#2E7D32"
            gradient = "linear-gradient(135deg, #66BB6A 0%, #43A047 100%)"
        elif bmi_category == "Overweight":
            category_color = "#FFF9C4"
            text_color = "#F57F17"
            gradient = "linear-gradient(135deg, #FDD835 0%, #FBC02D 100%)"
        else:
            category_color = "#FFEBEE"
            text_color = "#C62828"
            gradient = "linear-gradient(135deg, #EF5350 0%, #E53935 100%)"
        
        st.markdown(f"""
        <div style="background: {gradient}; padding: 30px; border-radius: 20px; text-align: center; margin: 20px 0; box-shadow: 0 10px 30px rgba(0,0,0,0.15);">
            <h2 style="margin: 10px 0; font-size: 36px; color: white; font-weight: 700;">BMI Category: {bmi_category}</h2>
        </div>
        """, unsafe_allow_html=True)
        
        st.info("📋 **BMI Reference Chart:**\n\n" +
               "🔵 **Underweight:** BMI < 18.5\n\n" +
               "🟢 **Normal Weight:** BMI 18.5 - 24.9\n\n" +
               "🟡 **Overweight:** BMI 25.0 - 29.9\n\n" +
               "🔴 **Obese:** BMI ≥ 30.0")
        
        height_m = height / 100
        target_bmi_low = 18.5
        target_bmi_high = 24.9
        ideal_weight_low = target_bmi_low * (height_m ** 2)
        ideal_weight_high = target_bmi_high * (height_m ** 2)
        ideal_weight_mid = (ideal_weight_low + ideal_weight_high) / 2
        
        if bmi_category != "Normal Weight":
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown('<h2 class="section-header">🎯 Weight Goals & Timeline</h2>', unsafe_allow_html=True)
            
            col1, col2 = st.columns(2)
            with col1:
                st.write("**Target Weight Range (Normal BMI):**")
                st.write(f"• Ideal Range: **{ideal_weight_low:.1f} kg - {ideal_weight_high:.1f} kg**")
                st.write(f"• Recommended Target: **{ideal_weight_mid:.1f} kg**")
                
                if bmi_category in ["Overweight", "Obese"]:
                    weight_to_lose = weight - ideal_weight_high
                    st.write(f"• Weight to Lose: **{weight_to_lose:.1f} kg**")
                    weeks_needed = int(weight_to_lose / 0.5)
                    months_needed = weeks_needed / 4
                    st.write(f"• Estimated Timeline: **{weeks_needed} weeks** (~{months_needed:.1f} months)")
                    st.info("💡 Healthy weight loss: 0.5 kg per week")
                else:
                    weight_to_gain = ideal_weight_low - weight
                    st.write(f"• Weight to Gain: **{weight_to_gain:.1f} kg**")
                    weeks_needed = int(weight_to_gain / 0.5)
                    months_needed = weeks_needed / 4
                    st.write(f"• Estimated Timeline: **{weeks_needed} weeks** (~{months_needed:.1f} months)")
                    st.info("💡 Healthy weight gain: 0.5 kg per week")
            
            with col2:
                st.write("**Daily Goals:**")
                if bmi_category in ["Overweight", "Obese"]:
                    st.write("• ✅ Create 500 calorie daily deficit")
                    st.write("• ✅ Exercise 30-45 minutes daily")
                    st.write("• ✅ Drink 2.5-3 liters of water")
                    st.write("• ✅ Get 7-8 hours of sleep")
                    st.write("• ✅ Track your meals and portions")
                    st.write("• ✅ Avoid processed and sugary foods")
                else:
                    st.write("• ✅ Create 300 calorie daily surplus")
                    st.write("• ✅ Strength training 3-4 times/week")
                    st.write("• ✅ Drink 2.5-3 liters of water")
                    st.write("• ✅ Get 8-9 hours of sleep")
                    st.write("• ✅ Eat protein-rich foods regularly")
                    st.write("• ✅ Have 5-6 small meals per day")
        
        bmr = calculate_bmr(weight, height, age, gender)
        tdee = calculate_tdee(bmr, activity_level)
        calorie_target, calorie_note = get_calorie_target(tdee, goal)
        protein_g, carbs_g, fat_g = get_macros(calorie_target, goal)
        
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<h2 class="section-header">💧 Hydration Recommendations</h2>', unsafe_allow_html=True)
        
        water_intake = calculate_water_intake(weight, activity_level, goal)
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Daily Water Intake", f"{water_intake} liters")
            st.write(f"**That's approximately {int(water_intake * 4)} glasses (250ml each)**")
        with col2:
            st.info("💧 **Hydration Tips:**\n" +
                   "• Drink water upon waking up\n" +
                   "• Keep a water bottle with you\n" +
                   "• Drink before, during, and after exercise\n" +
                   "• Increase intake in hot weather")
        
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown('<h2 class="section-header">🍽️ Your Daily Nutrition Plan & Food Targets</h2>', unsafe_allow_html=True)
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.write("**Daily Nutrition Targets:**")
            st.write(f"• Daily Calories: **{calorie_target} calories**")
            st.write(f"• Protein: **{protein_g}g** (4 calories/gram)")
            st.write(f"• Carbohydrates: **{carbs_g}g** (4 calories/gram)")
            st.write(f"• Fats: **{fat_g}g** (9 calories/gram)")
            st.info(calorie_note)
            
            st.write("**Daily Food Targets:**")
            if diet_preference == "Vegetarian":
                st.write("• Whole Grains: **150-200g** (roti, rice, oats)")
                st.write("• Pulses/Dals: **100-150g** (rajma, moong, chana)")
                st.write("• Vegetables: **300-400g** (mixed colors)")
                st.write("• Fruits: **200-300g** (seasonal)")
                st.write("• Dairy/Paneer: **300-400g** (milk, curd, paneer)")
                st.write("• Nuts/Seeds: **30-40g** (almonds, walnuts)")
            else:
                st.write("• Whole Grains: **150-200g** (roti, rice, oats)")
                st.write("• Protein: **150-200g** (chicken, fish, eggs)")
                st.write("• Vegetables: **300-400g** (mixed colors)")
                st.write("• Fruits: **200-300g** (seasonal)")
                st.write("• Dairy: **250-300g** (milk, curd)")
                st.write("• Healthy Fats: **25-30g** (oils, nuts)")
        
        with col2:
            st.write(f"**Quick Meal Ideas ({diet_preference}):**")
            if diet_preference == "Vegetarian":
                if goal == "Weight Loss":
                    st.write("• **Breakfast**: Moong dal chilla with mint chutney")
                    st.write("• **Lunch**: Brown rice with dal and mixed vegetables")
                    st.write("• **Dinner**: Vegetable soup with grilled paneer")
                    st.write("• **Snacks**: Roasted makhana, sprouted moong")
                elif goal == "Muscle Gain":
                    st.write("• **Breakfast**: Paratha with paneer bhurji and shake")
                    st.write("• **Lunch**: Rice with rajma curry and paneer")
                    st.write("• **Dinner**: Roti with paneer curry and dal")
                    st.write("• **Snacks**: Protein shake, paneer cubes, nuts")
                else:
                    st.write("• **Breakfast**: Idli with sambar and chutney")
                    st.write("• **Lunch**: Roti with dal and vegetable sabzi")
                    st.write("• **Dinner**: Khichdi with curd and papad")
                    st.write("• **Snacks**: Fresh fruit, roasted makhana")
            else:
                if goal == "Weight Loss":
                    st.write("• **Breakfast**: Egg bhurji with multigrain toast")
                    st.write("• **Lunch**: Grilled chicken with brown rice")
                    st.write("• **Dinner**: Fish tikka with steamed vegetables")
                    st.write("• **Snacks**: Boiled eggs, roasted chicken")
                elif goal == "Muscle Gain":
                    st.write("• **Breakfast**: Egg bhurji with paratha and shake")
                    st.write("• **Lunch**: Rice with chicken curry and dal")
                    st.write("• **Dinner**: Roti with chicken curry and vegetables")
                    st.write("• **Snacks**: Protein shake, boiled eggs")
                else:
                    st.write("• **Breakfast**: Egg omelette with roti and chutney")
                    st.write("• **Lunch**: Roti with chicken curry and dal")
                    st.write("• **Dinner**: Rice with fish curry and vegetables")
                    st.write("• **Snacks**: Boiled eggs, chicken soup")
        
        st.markdown("""
        <div class="info-card" style="background: linear-gradient(135deg, #FF6F61 0%, #FF9A8D 100%); color: white; text-align: center;">
            <h3 style="color: white;">📅 Want a detailed 7-day meal plan?</h3>
            <p style="color: white;">Visit the <strong>Weekly Meal Planner</strong> page for personalized Indian meal plans!</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        st.warning("⚠️ **Important**: This is a general guide. Consult healthcare professionals before starting any new diet or exercise program.")
    
    else:
        st.info("👆 Fill in your details above and click 'Generate My Plan' to get started!")

elif page == "📅 Weekly Meal Planner":
    st.markdown("<h1 style='text-align: center; color: #004d54;'>📅 Weekly Meal Planner</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; font-size: 22px; color: #000000; font-weight: 500;'>Get a detailed 7-day Indian meal plan tailored to your goals!</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    st.info("🍽️ **Create Your Meal Plan!** Get a complete week of delicious, balanced Indian meals designed for your specific goals and dietary preferences.")
    
    with st.form("meal_plan_form"):
        st.markdown("### 📝 Plan Your Week")
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("📝 Your Name", value="User", help="Optional: For saving your meal plan")
            goal = st.selectbox("🎯 Fitness Goal", ["Weight Loss", "Muscle Gain", "Maintenance"],
                              help="Choose your primary goal")
            diet_type = st.selectbox("🥗 Diet Preference", ["Vegetarian", "Non-Vegetarian"],
                                    help="Select your dietary preference")
        with col2:
            calories = st.number_input("🔥 Daily Calorie Target", min_value=1000, max_value=5000, value=2000, step=50,
                                      help="Your target calories per day (from BMI calculator)")
            save_plan = st.checkbox("💾 Save this meal plan to database", value=True,
                                   help="Save to view later")
        
        st.markdown("---")
        generate_plan = st.form_submit_button("✨ Generate My Weekly Meal Plan", use_container_width=True)
    
    if generate_plan:
        meal_plan = generate_weekly_meal_plan(calories, goal, diet_type.lower())
        protein_g, carbs_g, fat_g = get_macros(calories, goal)
        
        st.success(f"✅ Generated **{diet_type}** meal plan for **{goal}** with **{calories} calories/day**")
        
        st.subheader("📊 Daily Macros")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Protein", f"{protein_g}g")
        with col2:
            st.metric("Carbs", f"{carbs_g}g")
        with col3:
            st.metric("Fats", f"{fat_g}g")
        
        if save_plan:
            db = get_db()
            try:
                new_plan = MealPlan(
                    user_name=name,
                    week_start_date=datetime.utcnow(),
                    goal=goal,
                    daily_calories=calories,
                    meal_data=json.dumps(meal_plan)
                )
                db.add(new_plan)
                db.commit()
                st.success("✅ Meal plan saved!")
            except Exception as e:
                st.error(f"Error saving meal plan: {e}")
                db.rollback()
            finally:
                db.close()
        
        st.markdown("---")
        st.subheader("🗓️ Your 7-Day Meal Plan")
        
        for day, meals in meal_plan.items():
            with st.expander(f"**{day}**", expanded=False):
                st.write(f"🌅 **Breakfast:** {meals['breakfast']}")
                st.write(f"🌞 **Lunch:** {meals['lunch']}")
                st.write(f"🌙 **Dinner:** {meals['dinner']}")
                st.write(f"🍎 **Snacks:** {meals['snacks']}")

elif page == "💪 Workout Routines":
    st.markdown("<h1 style='text-align: center; color: #004d54;'>🏋️ Detailed Workout Routines</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; font-size: 22px; color: #000000; font-weight: 500;'>Get your complete weekly workout plan with exercises, sets, and reps!</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    st.info("💪 **Build Your Workout Plan!** Get a structured weekly routine with specific exercises, sets, reps, and rest periods tailored to your fitness level and goals.")
    
    with st.form("workout_form"):
        st.markdown("### 📝 Create Your Workout Plan")
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        with col1:
            goal = st.selectbox("🎯 Fitness Goal", ["Weight Loss", "Muscle Gain", "Maintenance"],
                              help="Your primary fitness objective")
            age = st.number_input("🎂 Age", min_value=15, max_value=100, value=25,
                                help="Used to determine appropriate fitness level")
        with col2:
            bmi = st.number_input("📊 Your BMI", min_value=15.0, max_value=50.0, value=22.0, step=0.1,
                                help="Get this from the BMI Calculator page")
        
        st.markdown("---")
        generate_workout = st.form_submit_button("✨ Generate My Workout Plan", use_container_width=True)
    
    if generate_workout:
        if bmi < 18.5:
            bmi_category = "Underweight"
        elif bmi < 25:
            bmi_category = "Normal Weight"
        elif bmi < 30:
            bmi_category = "Overweight"
        else:
            bmi_category = "Obese"
        
        routines = generate_detailed_workout_routine(goal, bmi_category, age)
        
        st.success(f"✅ Generated workout plan for **{goal}**")
        
        st.info("💡 **Tips:**\n" +
               "• Always warm up before exercising\n" +
               "• Focus on proper form over heavy weights\n" +
               "• Rest at least 1-2 days per week\n" +
               "• Stay hydrated throughout your workout\n" +
               "• Progressively increase intensity as you get stronger")
        
        st.markdown("---")
        st.subheader("📅 Your Weekly Workout Schedule")
        
        for day, exercises in routines.items():
            with st.expander(f"**{day}**", expanded=False):
                if exercises and len(exercises) > 0:
                    for ex in exercises:
                        if ex['sets'] == "-":
                            st.write(f"**{ex['exercise']}**")
                        else:
                            st.write(f"**{ex['exercise']}** - {ex['sets']} sets × {ex['reps']} reps (Rest: {ex['rest']})")
                else:
                    st.write("Rest day or light activity")

elif page == "🍴 Meal Database & Planning":
    st.markdown("<h1 style='text-align: center; color: #004d54;'>🍴 Nutritional Database & Meal Planning</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; font-size: 22px; color: #000000; font-weight: 500;'>Browse nutritional info and create custom meals!</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    st.info("🔍 **Explore Our Food Database!** Browse nutritional information for common Indian foods and create custom meals to track your calories and macros.")
    
    tab1, tab2 = st.tabs(["📚 Browse Foods", "🍽️ Create Custom Meal"])
    
    with tab1:
        st.markdown("### 📚 Food Database")
        st.write("Browse nutritional information for various Indian foods (per 100g serving)")
        
        db = get_db()
        try:
            foods = db.query(FoodItem).order_by(FoodItem.name).all()
            
            if foods:
                st.write(f"**{len(foods)} foods in database**")
                
                search_term = st.text_input("🔍 Search foods", "")
                
                if search_term:
                    foods = [f for f in foods if search_term.lower() in f.name.lower()]
                
                for food in foods:
                    with st.expander(f"{food.name}"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.write(f"**Serving:** {food.serving_size}")
                            st.write(f"**Calories:** {food.calories}")
                        with col2:
                            st.write(f"**Protein:** {food.protein}g")
                            st.write(f"**Carbs:** {food.carbs}g")
                            st.write(f"**Fats:** {food.fats}g")
            else:
                st.info("No foods in database yet")
        except Exception as e:
            st.error(f"Error loading foods: {e}")
        finally:
            db.close()
    
    with tab2:
        st.subheader("🍽️ Create Custom Meal")
        st.write("Select foods to create your custom meal and see total nutrition")
        
        db = get_db()
        try:
            foods = db.query(FoodItem).order_by(FoodItem.name).all()
            
            if foods:
                if 'selected_foods' not in st.session_state:
                    st.session_state.selected_foods = []
                
                food_names = [f.name for f in foods]
                selected_food = st.selectbox("Select a food to add", food_names)
                servings = st.number_input("Number of servings", min_value=0.5, max_value=10.0, value=1.0, step=0.5)
                
                if st.button("Add to Meal"):
                    food_item = next((f for f in foods if f.name == selected_food), None)
                    if food_item:
                        st.session_state.selected_foods.append({
                            'name': food_item.name,
                            'servings': servings,
                            'calories': food_item.calories * servings,
                            'protein': food_item.protein * servings,
                            'carbs': food_item.carbs * servings,
                            'fats': food_item.fats * servings
                        })
                        st.success(f"Added {servings} serving(s) of {selected_food}")
                
                if st.session_state.selected_foods:
                    st.markdown("---")
                    st.subheader("Your Custom Meal")
                    
                    total_calories = 0
                    total_protein = 0
                    total_carbs = 0
                    total_fats = 0
                    
                    for i, item in enumerate(st.session_state.selected_foods):
                        col1, col2 = st.columns([4, 1])
                        with col1:
                            st.write(f"**{item['name']}** - {item['servings']} serving(s)")
                            st.write(f"Calories: {item['calories']:.0f} | Protein: {item['protein']:.1f}g | Carbs: {item['carbs']:.1f}g | Fats: {item['fats']:.1f}g")
                        with col2:
                            if st.button("Remove", key=f"remove_{i}"):
                                st.session_state.selected_foods.pop(i)
                                st.rerun()
                        
                        total_calories += item['calories']
                        total_protein += item['protein']
                        total_carbs += item['carbs']
                        total_fats += item['fats']
                    
                    st.markdown("---")
                    st.subheader("📊 Total Nutrition")
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Calories", f"{total_calories:.0f}")
                    with col2:
                        st.metric("Protein", f"{total_protein:.1f}g")
                    with col3:
                        st.metric("Carbs", f"{total_carbs:.1f}g")
                    with col4:
                        st.metric("Fats", f"{total_fats:.1f}g")
                    
                    if st.button("Clear Meal"):
                        st.session_state.selected_foods = []
                        st.rerun()
            else:
                st.info("No foods available in database")
        except Exception as e:
            st.error(f"Error: {e}")
        finally:
            db.close()

elif page == "📊 Progress Tracker":
    st.markdown("<h1 style='text-align: center; color: #004d54;'>📊 Progress Tracker</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; font-size: 22px; color: #000000; font-weight: 500;'>Track your fitness journey and see your improvements!</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.session_state.user_profile:
        default_user = st.session_state.user_profile['name']
    else:
        default_user = "User"
    
    current_progress_streak, longest_progress_streak = calculate_streak(default_user, "progress")
    current_workout_streak, longest_workout_streak = calculate_streak(default_user, "workout")
    
    st.markdown("### 🔥 Your Streaks")
    col1, col2 = st.columns(2)
    
    with col1:
        progress_msg, progress_color = get_streak_message(current_progress_streak)
        st.markdown(f"""
        <div style='background: linear-gradient(135deg, {progress_color} 0%, {progress_color}99 100%); 
                    padding: 25px; border-radius: 15px; text-align: center; box-shadow: 0 4px 6px rgba(0,0,0,0.1);'>
            <h2 style='color: white; margin: 0;'>📝 Progress Logging</h2>
            <h1 style='color: white; font-size: 48px; margin: 10px 0;'>{current_progress_streak} 🔥</h1>
            <p style='color: white; margin: 5px 0; font-size: 18px;'>{progress_msg}</p>
            <p style='color: white; margin: 0; font-size: 14px;'>Longest: {longest_progress_streak} days</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        workout_msg, workout_color = get_streak_message(current_workout_streak)
        st.markdown(f"""
        <div style='background: linear-gradient(135deg, {workout_color} 0%, {workout_color}99 100%); 
                    padding: 25px; border-radius: 15px; text-align: center; box-shadow: 0 4px 6px rgba(0,0,0,0.1);'>
            <h2 style='color: white; margin: 0;'>💪 Workout Streak</h2>
            <h1 style='color: white; font-size: 48px; margin: 10px 0;'>{current_workout_streak} 🔥</h1>
            <p style='color: white; margin: 5px 0; font-size: 18px;'>{workout_msg}</p>
            <p style='color: white; margin: 0; font-size: 14px;'>Longest: {longest_workout_streak} days</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    st.info("📈 **Monitor Your Progress!** Log your measurements regularly to see your transformation over time. Track weight, body measurements, and fitness metrics.")
    
    tab1, tab2 = st.tabs(["📝 Log Progress", "📊 View Progress"])
    
    with tab1:
        st.markdown("### 📝 Log Your Progress")
        st.write("Record your measurements to track changes over time")
        
        with st.form("progress_form"):
            if st.session_state.user_profile:
                name = st.session_state.user_profile['name']
                height_default = st.session_state.user_profile['height']
                st.info(f"📝 Logging progress for: **{name}**")
            else:
                name = "User"
                height_default = 170
            
            date = st.date_input("📅 Date", value=datetime.now(), help="Date of this measurement")
            
            st.markdown("---")
            st.markdown("#### ⚖️ Weight & Basic Metrics")
            col1, col2 = st.columns(2)
            with col1:
                weight = st.number_input("⚖️ Current Weight (kg)", min_value=30.0, max_value=300.0, value=70.0, step=0.1)
                height = st.number_input("📏 Height (cm)", min_value=100.0, max_value=250.0, value=float(height_default), step=0.1)
            with col2:
                body_fat = st.number_input("📊 Body Fat % (optional)", min_value=0.0, max_value=100.0, value=0.0, step=0.1)
                muscle_mass = st.number_input("💪 Muscle Mass kg (optional)", min_value=0.0, max_value=200.0, value=0.0, step=0.1)
            
            st.markdown("---")
            st.markdown("#### 📏 Body Measurements (cm, optional)")
            col1, col2, col3 = st.columns(3)
            with col1:
                chest = st.number_input("Chest", min_value=0.0, max_value=200.0, value=0.0, step=0.5)
                waist = st.number_input("Waist", min_value=0.0, max_value=200.0, value=0.0, step=0.5)
            with col2:
                hips = st.number_input("Hips", min_value=0.0, max_value=200.0, value=0.0, step=0.5)
                thighs = st.number_input("Thighs", min_value=0.0, max_value=200.0, value=0.0, step=0.5)
            with col3:
                arms = st.number_input("Arms", min_value=0.0, max_value=100.0, value=0.0, step=0.5)
            
            st.markdown("---")
            st.markdown("#### 💓 Fitness Metrics (optional)")
            col1, col2 = st.columns(2)
            with col1:
                resting_hr = st.number_input("❤️ Resting Heart Rate (bpm)", min_value=0, max_value=200, value=0, step=1)
            with col2:
                workout_duration = st.number_input("⏱️ Workout Duration (minutes)", min_value=0, max_value=300, value=0, step=5)
            
            st.markdown("---")
            notes = st.text_area("📝 Notes (optional)", placeholder="How are you feeling? Any achievements or challenges?")
            
            st.markdown("---")
            submit_progress = st.form_submit_button("✅ Save My Progress", use_container_width=True)
        
        if submit_progress:
            bmi = calculate_bmi(weight, height)
            
            db = get_db()
            try:
                new_entry = ProgressEntry(
                    user_name=name,
                    date=datetime.combine(date, datetime.min.time()),
                    weight=weight,
                    bmi=bmi,
                    chest=chest if chest > 0 else None,
                    waist=waist if waist > 0 else None,
                    hips=hips if hips > 0 else None,
                    thighs=thighs if thighs > 0 else None,
                    arms=arms if arms > 0 else None,
                    body_fat_percentage=body_fat if body_fat > 0 else None,
                    muscle_mass=muscle_mass if muscle_mass > 0 else None,
                    resting_heart_rate=resting_hr if resting_hr > 0 else None,
                    workout_duration_minutes=workout_duration if workout_duration > 0 else None,
                    notes=notes
                )
                db.add(new_entry)
                db.commit()
                
                update_daily_streak(
                    user_name=name,
                    streak_date=date,
                    workout_completed=(workout_duration > 0),
                    progress_logged=True
                )
                
                current_progress_streak, longest_progress_streak = calculate_streak(name, "progress")
                current_workout_streak, longest_workout_streak = calculate_streak(name, "workout")
                
                success_msg = "✅ Progress logged successfully!"
                if current_progress_streak > 0:
                    streak_msg, _ = get_streak_message(current_progress_streak)
                    success_msg += f"\n\n🔥 Progress Streak: {current_progress_streak} days! {streak_msg}"
                if workout_duration > 0 and current_workout_streak > 0:
                    workout_streak_msg, _ = get_streak_message(current_workout_streak)
                    success_msg += f"\n💪 Workout Streak: {current_workout_streak} days! {workout_streak_msg}"
                
                st.success(success_msg)
            except Exception as e:
                st.error(f"Error saving progress: {e}")
                db.rollback()
            finally:
                db.close()
    
    with tab2:
        st.markdown("### 📊 View Your Progress")
        st.write("See how far you've come on your fitness journey!")
        
        if st.session_state.user_profile:
            name_to_view = st.session_state.user_profile['name']
            st.info(f"📊 Viewing progress for: **{name_to_view}**")
        else:
            name_to_view = "User"
        
        db = get_db()
        try:
            entries = db.query(ProgressEntry).filter(
                ProgressEntry.user_name == name_to_view
            ).order_by(ProgressEntry.date.desc()).all()
            
            if entries:
                st.write(f"**{len(entries)} entries found for {name_to_view}**")
                
                if len(entries) >= 2:
                    latest = entries[0]
                    oldest = entries[-1]
                    weight_change = latest.weight - oldest.weight
                    bmi_change = latest.bmi - oldest.bmi
                    
                    st.markdown("---")
                    st.subheader("📈 Overall Progress Summary")
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Current Weight", f"{latest.weight} kg", delta=f"{weight_change:+.1f} kg")
                    with col2:
                        st.metric("Current BMI", f"{latest.bmi}", delta=f"{bmi_change:+.1f}")
                    with col3:
                        if latest.body_fat_percentage and oldest.body_fat_percentage:
                            bf_change = latest.body_fat_percentage - oldest.body_fat_percentage
                            st.metric("Body Fat %", f"{latest.body_fat_percentage}%", delta=f"{bf_change:+.1f}%")
                        elif latest.body_fat_percentage:
                            st.metric("Body Fat %", f"{latest.body_fat_percentage}%")
                        else:
                            st.metric("Body Fat %", "N/A")
                    with col4:
                        if latest.muscle_mass and oldest.muscle_mass:
                            muscle_change = latest.muscle_mass - oldest.muscle_mass
                            st.metric("Muscle Mass", f"{latest.muscle_mass} kg", delta=f"{muscle_change:+.1f} kg")
                        elif latest.muscle_mass:
                            st.metric("Muscle Mass", f"{latest.muscle_mass} kg")
                        else:
                            st.metric("Muscle Mass", "N/A")
                    
                    if latest.waist and oldest.waist:
                        st.markdown("---")
                        st.subheader("📏 Body Measurements Progress")
                        col1, col2, col3, col4, col5 = st.columns(5)
                        
                        measurements = [
                            ("Chest", latest.chest, oldest.chest),
                            ("Waist", latest.waist, oldest.waist),
                            ("Hips", latest.hips, oldest.hips),
                            ("Thighs", latest.thighs, oldest.thighs),
                            ("Arms", latest.arms, oldest.arms)
                        ]
                        
                        for i, (name, current, old) in enumerate(measurements):
                            with [col1, col2, col3, col4, col5][i]:
                                if current and old:
                                    change = current - old
                                    st.metric(name, f"{current} cm", delta=f"{change:+.1f} cm")
                                elif current:
                                    st.metric(name, f"{current} cm")
                    
                    if latest.resting_heart_rate or latest.workout_duration_minutes:
                        st.markdown("---")
                        st.subheader("💪 Fitness Metrics")
                        col1, col2 = st.columns(2)
                        with col1:
                            if latest.resting_heart_rate:
                                if oldest.resting_heart_rate:
                                    hr_change = latest.resting_heart_rate - oldest.resting_heart_rate
                                    st.metric("Resting Heart Rate", f"{latest.resting_heart_rate} bpm", delta=f"{hr_change:+d} bpm")
                                else:
                                    st.metric("Resting Heart Rate", f"{latest.resting_heart_rate} bpm")
                        with col2:
                            if latest.workout_duration_minutes:
                                if oldest.workout_duration_minutes:
                                    duration_change = latest.workout_duration_minutes - oldest.workout_duration_minutes
                                    st.metric("Workout Duration", f"{latest.workout_duration_minutes} min", delta=f"{duration_change:+d} min")
                                else:
                                    st.metric("Workout Duration", f"{latest.workout_duration_minutes} min")
                
                st.markdown("---")
                st.subheader("📋 Detailed Progress History")
                
                for entry in entries:
                    with st.expander(f"📅 {entry.date.strftime('%Y-%m-%d')}"):
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.write("**Weight & BMI:**")
                            st.write(f"• Weight: {entry.weight} kg")
                            st.write(f"• BMI: {entry.bmi}")
                            if entry.body_fat_percentage:
                                st.write(f"• Body Fat: {entry.body_fat_percentage}%")
                            if entry.muscle_mass:
                                st.write(f"• Muscle Mass: {entry.muscle_mass} kg")
                        
                        with col2:
                            if any([entry.chest, entry.waist, entry.hips, entry.thighs, entry.arms]):
                                st.write("**Body Measurements (cm):**")
                                if entry.chest:
                                    st.write(f"• Chest: {entry.chest}")
                                if entry.waist:
                                    st.write(f"• Waist: {entry.waist}")
                                if entry.hips:
                                    st.write(f"• Hips: {entry.hips}")
                                if entry.thighs:
                                    st.write(f"• Thighs: {entry.thighs}")
                                if entry.arms:
                                    st.write(f"• Arms: {entry.arms}")
                        
                        with col3:
                            if entry.resting_heart_rate or entry.workout_duration_minutes:
                                st.write("**Fitness Metrics:**")
                                if entry.resting_heart_rate:
                                    st.write(f"• Resting HR: {entry.resting_heart_rate} bpm")
                                if entry.workout_duration_minutes:
                                    st.write(f"• Workout: {entry.workout_duration_minutes} min")
                        
                        if entry.notes:
                            st.write(f"**Notes:** {entry.notes}")
            else:
                st.info(f"No progress entries found for {name_to_view}")
        except Exception as e:
            st.error(f"Error loading progress: {e}")
        finally:
            db.close()
