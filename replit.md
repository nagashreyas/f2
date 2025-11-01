# Overview

This is a fitness and nutrition tracking application built with Streamlit. The application helps users track their health metrics, calculate nutritional requirements, and manage meal plans. It provides BMI calculations, calorie tracking based on TDEE (Total Daily Energy Expenditure), and personalized recommendations based on user goals (weight loss, muscle gain, or maintenance).

## Recent Changes (November 2025)

### Email-Based Authentication System (November 1, 2025)
Implemented secure email-based authentication to protect user data:
- **Registration**: Users create accounts with email, password, and personal information (collected once during signup)
- **Login Gate**: All app sections require authentication before access
- **Session Management**: User profile data stored in session state and auto-populated across all sections
- **Password Security**: Bcrypt hashing for secure password storage
- **User Enumeration Protection**: Generic error messages prevent account discovery attacks
- **Auto-Population**: Personal data (name, age, height, goals, etc.) automatically used in Progress Tracker, BMI Calculator, and all other sections

### Streak Tracking Feature
Added gamification through daily streak tracking to motivate users:
- **Progress Logging Streaks**: Tracks consecutive days of logging health metrics
- **Workout Streaks**: Tracks consecutive days of completing workouts (when workout_duration > 0)
- **Visual Display**: Beautiful gradient cards showing current and longest streaks
- **Milestone Celebrations**: Special messages for reaching 3, 7, 30, 60, and 100+ day streaks
- **Automatic Tracking**: Streaks are automatically updated when users log their progress

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture

**Framework**: Streamlit web framework
- **Rationale**: Streamlit provides a simple, Python-native way to build interactive web applications without requiring separate frontend/backend codebases
- **Benefits**: Rapid development, automatic UI updates, built-in state management
- **Trade-offs**: Less flexibility for complex UI interactions compared to React/Vue, but perfectly suited for data-driven dashboards

## Backend Architecture

**Language**: Python
- Core business logic implemented in `app.py` with helper functions for health calculations
- Key computational modules:
  - BMI calculation (weight/height²)
  - BMR calculation using Mifflin-St Jeor Equation
  - TDEE calculation with activity level multipliers
  - Calorie target determination based on fitness goals

**Design Pattern**: Function-based utilities
- **Rationale**: Simple, stateless calculation functions that are easy to test and maintain
- **Structure**: Pure functions for health metrics, keeping business logic separate from UI and data layers

## Data Storage

**Database**: SQLAlchemy ORM with SQL database (using DATABASE_URL environment variable)
- **Rationale**: Provides database-agnostic abstraction layer, allowing flexibility in deployment environments
- **Schema Design**:
  - `UserProfile`: Stores user demographics, fitness goals, and authentication credentials (email, password)
  - `ProgressEntry`: Tracks time-series health metrics (weight, body measurements, workout data)
  - `MealPlan`: Manages nutritional planning
  - `FoodItem`: Stores food database for meal planning
  - `DailyStreak`: Tracks daily completion of progress logging and workout activities for streak gamification

**Data Relationships**:
- User profiles linked to progress entries via `user_name` field
- Meal plans associated with users (implementation details not visible in provided code)
- Daily streaks linked to users via `user_name` field for tracking consistency
- Design supports multiple users with unique names as identifiers

**Database Initialization**:
- `init_db()`: Creates database schema
- `seed_food_database()`: Populates initial food item database

## Authentication & Authorization

**Authentication Module** (`auth.py`):
- **Email/Password Authentication**: Users create accounts with email and password
- **Bcrypt Password Hashing**: Passwords securely hashed using bcrypt library
- **Session Management**: Streamlit session state tracks authenticated users
- **Login Flow**: 
  1. Unauthenticated users see login/registration page
  2. Successful login loads user profile into session state
  3. Session persists across page navigation
- **Security Features**:
  - Generic error messages prevent user enumeration attacks
  - Password confirmation during registration
  - Minimum password length enforcement (6 characters)
  - Secure password hashing with bcrypt salt
- **Profile Management**:
  - User profiles collected once during registration
  - Data includes: name, email, age, gender, height, weight, fitness goals, activity level, diet preference
  - Profile data automatically loaded from database on login
  - Session state propagates user data to all sections (no re-entry required)

# External Dependencies

## Python Libraries

**Streamlit**: Web application framework
- Purpose: UI rendering and user interaction handling
- Handles routing, state management, and component rendering

**SQLAlchemy**: Database ORM
- Purpose: Database abstraction and object-relational mapping
- Provides database connection management and query building

**Bcrypt**: Password hashing library
- Purpose: Secure password hashing and verification
- Uses salt-based hashing to protect user credentials

**PyYAML**: YAML parser (installed as dependency)
- Purpose: Configuration file parsing
- Installed with streamlit-authenticator package

**Math & DateTime**: Standard Python libraries
- Purpose: Mathematical calculations and date/time handling
- Used for health metric computations and progress tracking

## Database Configuration

**Environment Variables**:
- `DATABASE_URL`: Database connection string
- **Rationale**: Allows deployment flexibility across different environments (development, staging, production)
- Supports multiple database backends (PostgreSQL, MySQL, SQLite, etc.)

## Third-Party Services

**None currently integrated**, but architecture supports:
- Nutrition APIs for food data enrichment
- Fitness tracker integrations (potential future additions)
- Cloud storage for user data backups

## Deployment Considerations

- Application expects `DATABASE_URL` environment variable to be configured
- Database schema auto-created on initialization
- Food database seeded automatically on startup
- No external API dependencies in current implementation