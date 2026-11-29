import random
from datetime import date, datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from database import get_connection
app = Flask(__name__)
from functools import wraps
import os
import time
import smtplib
import secrets
import hashlib
import razorpay
from dotenv import load_dotenv
from email.message import EmailMessage
load_dotenv()
def send_reset_otp(receiver_email, otp):

    sender_email = os.getenv("GMAIL_EMAIL")
    sender_password = os.getenv("GMAIL_APP_PASSWORD")

    if not sender_email:
        raise Exception("GMAIL_EMAIL is missing from .env")

    if not sender_password:
        raise Exception("GMAIL_APP_PASSWORD is missing from .env")

    message = EmailMessage()

    message["Subject"] = "AI Diet - Password Reset OTP"
    message["From"] = sender_email
    message["To"] = receiver_email

    message.set_content(f"""
Hello,

We received a request to reset your AI Diet account password.

Your OTP is:

{otp}

This OTP is valid for 5 minutes.

If you did not request this password reset, please ignore this email.

Regards,
AI Diet Recommendation System
""")

    with smtplib.SMTP("smtp.gmail.com", 587) as server:

        server.starttls()

        server.login(
            sender_email,
            sender_password
        )

        server.send_message(message)
def send_email(receiver_email, subject, html_content):

    sender_email = os.getenv("GMAIL_EMAIL")
    sender_password = os.getenv("GMAIL_APP_PASSWORD")

    if not sender_email:
        raise Exception("GMAIL_EMAIL is missing from .env")

    if not sender_password:
        raise Exception("GMAIL_APP_PASSWORD is missing from .env")

    message = EmailMessage()

    message["Subject"] = subject
    message["From"] = sender_email
    message["To"] = receiver_email

    message.set_content(
        "Please open this email in an HTML-compatible email client."
    )

    message.add_alternative(
        html_content,
        subtype="html"
    )

    with smtplib.SMTP("smtp.gmail.com", 587) as server:

        server.starttls()

        server.login(
            sender_email,
            sender_password
        )

        server.send_message(message)
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")
razorpay_client = razorpay.Client(
    auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET)
)
from functools import wraps
from datetime import date
from flask import session, redirect, url_for, flash


def get_active_subscription(user_id):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            us.subscription_id,
            us.plan_id,
            dp.plan_name,
            dp.features,
            us.start_date,
            us.end_date,
            us.status
        FROM user_subscriptions us
        INNER JOIN diet_plans dp
            ON us.plan_id = dp.plan_id
        WHERE us.user_id = %s
          AND LOWER(us.status) = 'active'
          AND us.start_date <= %s
          AND (
                us.end_date IS NULL
                OR us.end_date >= %s
              )
          AND dp.is_active = TRUE
        ORDER BY us.created_at DESC
        LIMIT 1
    """, (
        user_id,
        date.today(),
        date.today()
    ))

    subscription = cur.fetchone()

    cur.close()
    conn.close()

    return subscription
def has_feature(user_id, feature_name):
    

    subscription = get_active_subscription(user_id)

    # No active subscription
    if not subscription:
        return False

    features = subscription[3] or ""

    return feature_name.lower() in features.lower()
from functools import wraps


def feature_required(feature_name):

    def decorator(f):

        @wraps(f)
        def decorated_function(*args, **kwargs):

            # Get logged-in user
            user_id = session.get("user_id")

            # If user is not logged in
            if not user_id:

                return redirect(url_for("login"))


            # Check whether user's plan has this feature
            if not has_feature(user_id, feature_name):

                flash(
                    f"Your current plan does not include {feature_name}.",
                    "warning"
                )

                return redirect(url_for("subscription"))


            # Feature is available
            return f(*args, **kwargs)


        return decorated_function


    return decorator
from functools import wraps

def subscription_required(feature_name):

    def decorator(f):

        @wraps(f)
        def decorated_function(*args, **kwargs):

            user_id = session.get("user_id")

            if not user_id:
                return redirect(url_for("login"))

            subscription = get_active_subscription(user_id)

            print("DEBUG USER:", user_id)
            print("DEBUG SUBSCRIPTION:", subscription)

            if not subscription:
                flash(
                    "Please activate a subscription to access this feature.",
                    "warning"
                )
                return redirect(url_for("plans"))

            features = subscription[3] or ""

            print("DEBUG FEATURES:", repr(features))
            print("DEBUG REQUIRED:", repr(feature_name))

            features_text = str(features).strip().lower()
            required_feature = str(feature_name).strip().lower()

            if required_feature not in features_text:

                print("DEBUG FEATURE CHECK: FAILED")

                flash(
                    f"Your current plan does not include {feature_name}.",
                    "warning"
                )

                return redirect(url_for("plans"))

            print("DEBUG FEATURE CHECK: PASSED")

            return f(*args, **kwargs)

        return decorated_function

    return decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("login"))

        return f(*args, **kwargs)

    return decorated_function

@app.context_processor
def inject_subscription():

    user_id = session.get("user_id")

    if not user_id:
        return {
            "current_subscription": None
        }

    return {
        "current_subscription": get_active_subscription(user_id)
    }

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        # User not logged in
        if "user_id" not in session:
            return redirect(url_for("login"))

        # User is not admin
        if session.get("role") != "admin":
            flash("Access Denied!", "danger")
            return redirect(url_for("dashboard"))

        return f(*args, **kwargs)

    return decorated_function
app.secret_key = "ai_diet_system_secret_key_2026"
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
import psycopg2
from werkzeug.utils import secure_filename
import pandas as pd
import os
from sklearn.preprocessing import MinMaxScaler
import pandas as pd
from flask import redirect
from flask import flash, redirect, url_for
from sklearn.preprocessing import MinMaxScaler, StandardScaler, LabelEncoder
import shutil
import shutil
import numpy as np
from datetime import datetime
import joblib

from sklearn.model_selection import train_test_split

from sklearn.ensemble import RandomForestClassifier

from sklearn.tree import DecisionTreeClassifier

from sklearn.linear_model import LogisticRegression

from sklearn.neighbors import KNeighborsClassifier

from sklearn.svm import SVC
from sklearn.metrics import mean_squared_error
from sklearn.naive_bayes import GaussianNB
from sklearn.ensemble import RandomForestRegressor
from sklearn.tree import DecisionTreeRegressor
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import KNeighborsRegressor
from sklearn.svm import SVR
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    r2_score,
    mean_absolute_error,
    mean_squared_error
)

from flask import session, flash, redirect, url_for

from werkzeug.security import generate_password_hash, check_password_hash
df = pd.read_csv("dataset/nutrition_plans.csv")
print(df.columns)

def get_dataset_path(dataset):
    if dataset == "nutrition":
        return "dataset/nutrition_plans.csv"
    else:
        return "dataset/diat_plan.csv"


def get_backup_path(dataset):
    if dataset == "nutrition":
        return "dataset/nutrition_plans_backup.csv"
    else:
        return "dataset/diat_plan_backup.csv"
    
def get_connection():

    conn = psycopg2.connect(
        host="localhost",
        database="ai_diet_system",
        user="postgres",
        password="tanisha",
        port="5432"
    )

    return conn
@app.route('/')
def home():
    return redirect('/login')

@app.route('/login', methods=['GET', 'POST'])
def login():

    print("LOGIN PAGE OPENED")

    if request.method == 'POST':

        print("POST REQUEST RECEIVED")

        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'user')

        print("EMAIL:", email)
        print("ROLE:", role)

        conn = None
        cur = None

        try:

            conn = get_connection()
            cur = conn.cursor()

            cur.execute("""
                SELECT
                    user_id,
                    name,
                    email,
                    password,
                    role
                FROM users
                WHERE LOWER(email) = LOWER(%s)
            """, (email,))

            user = cur.fetchone()

            print("DATABASE RESULT:", user)

            if user is None:
                print("USER NOT FOUND")
                flash("User not found.", "error")
                return redirect(url_for('login'))

            print("CHECK PASSWORD")

            if not check_password_hash(user[3], password):
                print("PASSWORD WRONG")
                flash("Wrong Password.", "error")
                return redirect(url_for('login'))

            print("PASSWORD CORRECT")

            if user[4] != role:
                print("ROLE DOES NOT MATCH")
                flash("Invalid Role.", "error")
                return redirect(url_for('login'))

            # Store login information
            session['user_id'] = user[0]
            session['name'] = user[1]
            session['role'] = user[4]

            print("LOGIN SUCCESS")

            # Welcome back email
            try:

                login_email_html = f"""
                <html>
                <body>
                    <h2>Welcome Back to AI Diet! 🌿</h2>

                    <p>Hello <b>{user[1]}</b>,</p>

                    <p>
                        Welcome back to your AI Diet account.
                        You have successfully logged in.
                    </p>

                    <p>
                        Continue your journey toward a healthier lifestyle
                        with personalized nutrition recommendations.
                    </p>

                    <p>
                        Regards,<br>
                        <b>AI Diet Team</b>
                    </p>
                </body>
                </html>
                """

                send_email(
                    user[2],
                    "Welcome Back to AI Diet! 🌿",
                    login_email_html
                )

                print("LOGIN EMAIL SENT SUCCESSFULLY")

            except Exception as email_error:

                print("LOGIN EMAIL ERROR:", repr(email_error))

            # Close database connection
            cur.close()
            conn.close()

            conn = None
            cur = None

            # --------------------------------
            # ADMIN LOGIN
            # --------------------------------

            if role == "admin":

                print("GO ADMIN")

                return redirect(url_for('admin_dashboard'))

            # --------------------------------
            # NORMAL USER LOGIN
            # --------------------------------

            print("GO USER DASHBOARD")

            # IMPORTANT:
            # Every normal user goes to Dashboard first.
            # Subscription is NOT checked here.
            # AI Recommendation is a FREE feature.
            # Subscription checks will happen only
            # when the user opens subscription-required features.

            return redirect(url_for('dashboard'))

        except Exception as e:

            print("LOGIN ERROR:", repr(e))

            flash("Unable to login. Please try again.", "error")

            return redirect(url_for('login'))

        finally:

            if cur:
                cur.close()

            if conn:
                conn.close()

    return render_template('login.html')
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():

    if request.method == 'POST':

        email = request.form.get('email', '').strip().lower()

        if not email:
            flash("Please enter your email.", "error")
            return redirect(url_for('forgot_password'))

        conn = None
        cur = None

        try:

            conn = get_connection()
            cur = conn.cursor()

            cur.execute("""
                SELECT user_id, name, email
                FROM users
                WHERE LOWER(email) = %s
            """, (email,))

            user = cur.fetchone()

            if not user:

                flash(
                    "If this email is registered, an OTP has been sent.",
                    "success"
                )

                return redirect(url_for('forgot_password'))

            # Generate 6 digit OTP
            otp = f"{secrets.randbelow(1000000):06d}"

            # Save reset information in session
            session['reset_user_id'] = user[0]
            session['reset_email'] = user[2]
            session['reset_otp'] = hashlib.sha256(
                otp.encode()
            ).hexdigest()

            session['reset_otp_expires'] = (
                datetime.utcnow() + timedelta(minutes=5)
            ).isoformat()

            session['reset_otp_attempts'] = 0

            # Send OTP to user's email
            send_reset_otp(
                user[2],
                otp
            )

            flash(
                "OTP has been sent to your email.",
                "success"
            )

            return redirect(
                url_for('verify_reset_otp')
            )

        except Exception as e:

            if conn:
                conn.rollback()

            print(
                "FORGOT PASSWORD ERROR:",
                repr(e)
            )

            flash(
                "Unable to send OTP. Please try again.",
                "error"
            )

            return redirect(
                url_for('forgot_password')
            )

        finally:

            if cur:
                cur.close()

            if conn:
                conn.close()

    return render_template(
        'forgot_password.html'
    )
@app.route('/verify-reset-otp', methods=['GET', 'POST'])
def verify_reset_otp():

    # User must have started password reset
    if 'reset_user_id' not in session:
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':

        entered_otp = request.form.get(
            'otp',
            ''
        ).strip()

        # =====================================================
        # CHECK OTP ENTERED
        # =====================================================

        if not entered_otp:

            flash(
                "Please enter the OTP.",
                "error"
            )

            return redirect(
                url_for('verify_reset_otp')
            )

        # =====================================================
        # CHECK OTP EXPIRY
        # =====================================================

        expiry_string = session.get(
            'reset_otp_expires'
        )

        if not expiry_string:

            flash(
                "OTP has expired. Please request a new OTP.",
                "error"
            )

            return redirect(
                url_for('forgot_password')
            )

        expiry = datetime.fromisoformat(
            expiry_string
        )

        if datetime.utcnow() > expiry:

            session.pop('reset_otp', None)

            flash(
                "OTP has expired. Please request a new OTP.",
                "error"
            )

            return redirect(
                url_for('forgot_password')
            )

        # =====================================================
        # LIMIT ATTEMPTS
        # =====================================================

        attempts = session.get(
            'reset_otp_attempts',
            0
        )

        if attempts >= 5:

            session.pop('reset_otp', None)

            flash(
                "Too many incorrect attempts. Request a new OTP.",
                "error"
            )

            return redirect(
                url_for('forgot_password')
            )

        # =====================================================
        # VERIFY OTP
        # =====================================================

        entered_hash = hashlib.sha256(
            entered_otp.encode()
        ).hexdigest()

        stored_hash = session.get(
            'reset_otp'
        )

        if entered_hash != stored_hash:

            session['reset_otp_attempts'] = attempts + 1

            flash(
                "Invalid OTP.",
                "error"
            )

            return redirect(
                url_for('verify_reset_otp')
            )

        # =====================================================
        # OTP CORRECT
        # =====================================================

        session['reset_verified'] = True

        session.pop('reset_otp', None)
        session.pop('reset_otp_expires', None)
        session.pop('reset_otp_attempts', None)

        return redirect(
            url_for('reset_password')
        )

    return render_template(
        'verify_reset_otp.html'
    )
@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():

    if not session.get('reset_verified'):
        return redirect(url_for('forgot_password'))

    user_id = session.get('reset_user_id')

    if not user_id:
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':

        new_password = request.form.get(
            'new_password',
            ''
        ).strip()

        confirm_password = request.form.get(
            'confirm_password',
            ''
        ).strip()

        # ==========================================
        # VALIDATION
        # ==========================================

        if not new_password:

            flash(
                "Please enter a new password.",
                "error"
            )

            return redirect(url_for('reset_password'))

        if len(new_password) < 6:

            flash(
                "Password must be at least 6 characters.",
                "error"
            )

            return redirect(url_for('reset_password'))

        if new_password != confirm_password:

            flash(
                "Passwords do not match.",
                "error"
            )

            return redirect(url_for('reset_password'))

        # ==========================================
        # HASH NEW PASSWORD
        # ==========================================

        password_hash = generate_password_hash(
            new_password
        )

        conn = None
        cur = None

        try:

            conn = get_connection()
            cur = conn.cursor()

            cur.execute("""
                UPDATE users
                SET password = %s
                WHERE user_id = %s
            """, (
                password_hash,
                user_id
            ))

            conn.commit()

            # ======================================
            # CLEAR PASSWORD RESET SESSION
            # ======================================

            session.pop('reset_user_id', None)
            session.pop('reset_email', None)
            session.pop('reset_verified', None)
            session.pop('reset_otp', None)
            session.pop('reset_otp_expires', None)
            session.pop('reset_otp_attempts', None)

            flash(
                "Password reset successfully. Please login.",
                "success"
            )

            return redirect(url_for('login'))

        except Exception as e:

            if conn:
                conn.rollback()

            print(
                "RESET PASSWORD ERROR:",
                repr(e)
            )

            flash(
                "Unable to reset password. Please try again.",
                "error"
            )

            return redirect(
                url_for('reset_password')
            )

        finally:

            if cur:
                cur.close()

            if conn:
                conn.close()

    return render_template(
        'reset_password.html'
    )
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        address = request.form["address"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        # Password Match Check
        if password != confirm_password:
            flash("Passwords do not match!", "danger")
            return redirect(url_for("register"))

        conn = get_connection()
        cur = conn.cursor()

        # Check Email
        cur.execute(
            "SELECT * FROM users WHERE email=%s",
            (email,)
        )

        existing_user = cur.fetchone()

        if existing_user:

            flash("Email already registered!", "warning")

            cur.close()
            conn.close()

            return redirect(url_for("register"))

        # Encrypt Password
        hashed_password = generate_password_hash(password)

        # Insert User
        cur.execute("""
            INSERT INTO users
            (name,email,password,address,role)
            VALUES(%s,%s,%s,%s,%s)
        """,(
            name,
            email,
            hashed_password,
            address,
            "user"
        ))

        conn.commit()

        cur.close()
        conn.close()

        flash("Registration Successful! Please Login.","success")

        return redirect(url_for("login"))

    return render_template("register.html")

# =============================================================
# DASHBOARD
# =============================================================
@app.route('/dashboard')
@login_required
def dashboard():

    user_id = session["user_id"]
    today = date.today()

    conn = get_connection()
    cur = conn.cursor()

    try:

        # =========================================================
        # 1. USER DETAILS
        # =========================================================

        cur.execute("""
            SELECT
                user_id,
                name,
                email,
                address
            FROM users
            WHERE user_id = %s
        """, (user_id,))

        user = cur.fetchone()

        if not user:
            cur.close()
            conn.close()

            flash("User account not found.", "error")
            return redirect(url_for("logout"))

        # =========================================================
        # 2. LATEST HEALTH ASSESSMENT
        # =========================================================

        cur.execute("""
            SELECT
                bmi,
                weight,
                water_intake,
                goal,
                activity_level
            FROM health_assessment
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (user_id,))

        health = cur.fetchone()

        # =========================================================
        # 3. DEFAULT VALUES
        # =========================================================

        bmi = 0.0
        calories = 0.0
        protein = 0.0
        water = 0.0
        weight = 0.0
        goal = None
        activity_level = None

        if health:

            try:
                bmi = float(health[0]) if health[0] is not None else 0.0
            except (TypeError, ValueError):
                bmi = 0.0

            try:
                weight = float(health[1]) if health[1] is not None else 0.0
            except (TypeError, ValueError):
                weight = 0.0

            try:
                water = float(health[2]) if health[2] is not None else 0.0
            except (TypeError, ValueError):
                water = 0.0

            goal = health[3]
            activity_level = health[4]

            if goal == "Weight Loss":

                calories = round(weight * 25)
                protein = round(weight * 1.4)

            elif goal == "Weight Gain":

                calories = round(weight * 35)
                protein = round(weight * 1.8)

            else:

                calories = round(weight * 30)
                protein = round(weight * 1.2)

        # =========================================================
        # 4. TODAY'S MEALS
        # =========================================================

        cur.execute("""
            SELECT
                meal_type,
                food_name,
                serving_grams,
                calories,
                protein,
                carbs,
                fat
            FROM user_meal_plan
            WHERE user_id = %s
              AND plan_date = %s
            ORDER BY
                CASE
                    WHEN LOWER(meal_type) = 'breakfast' THEN 1
                    WHEN LOWER(meal_type) = 'lunch' THEN 2
                    WHEN LOWER(meal_type) = 'snack' THEN 3
                    WHEN LOWER(meal_type) = 'dinner' THEN 4
                    ELSE 5
                END,
                plan_id
        """, (user_id, today))

        meal_rows = cur.fetchall()

        today_meals = []

        for row in meal_rows:

            try:
                serving_grams = (
                    float(row[2])
                    if row[2] is not None
                    else 0.0
                )
            except (TypeError, ValueError):
                serving_grams = 0.0

            try:
                meal_calories = (
                    float(row[3])
                    if row[3] is not None
                    else 0.0
                )
            except (TypeError, ValueError):
                meal_calories = 0.0

            try:
                meal_protein = (
                    float(row[4])
                    if row[4] is not None
                    else 0.0
                )
            except (TypeError, ValueError):
                meal_protein = 0.0

            try:
                meal_carbs = (
                    float(row[5])
                    if row[5] is not None
                    else 0.0
                )
            except (TypeError, ValueError):
                meal_carbs = 0.0

            try:
                meal_fat = (
                    float(row[6])
                    if row[6] is not None
                    else 0.0
                )
            except (TypeError, ValueError):
                meal_fat = 0.0

            today_meals.append({
                "meal_type": row[0],
                "food_name": row[1],
                "serving_grams": serving_grams,
                "calories": meal_calories,
                "protein": meal_protein,
                "carbs": meal_carbs,
                "fat": meal_fat
            })

        # =========================================================
        # 5. TODAY'S MEAL TOTALS
        # =========================================================

        today_calories = round(
            sum(meal["calories"] for meal in today_meals)
        )

        today_protein = round(
            sum(meal["protein"] for meal in today_meals),
            1
        )

        today_carbs = round(
            sum(meal["carbs"] for meal in today_meals),
            1
        )

        today_fat = round(
            sum(meal["fat"] for meal in today_meals),
            1
        )

        # =========================================================
        # 6. WATER TRACKER
        # =========================================================

        water_consumed = 0.0

        try:

            cur.execute("""
                SELECT
                    COALESCE(SUM(water_consumed), 0)
                FROM water_tracking
                WHERE user_id = %s
                  AND tracking_date = %s
            """, (user_id, today))

            water_result = cur.fetchone()

            if water_result and water_result[0] is not None:

                try:
                    water_consumed = float(water_result[0])
                except (TypeError, ValueError):
                    water_consumed = 0.0

        except Exception as water_error:

            print(
                "WATER TRACKING ERROR:",
                water_error
            )

            conn.rollback()
            water_consumed = 0.0

        # =========================================================
        # 7. WATER GOAL
        # =========================================================

        water_goal = 0.0

        if health and health[2] is not None:

            try:
                water_goal = float(health[2])
            except (TypeError, ValueError):
                water_goal = 0.0

        if water_goal > 0:

            water_percentage = min(
                100,
                round(
                    (water_consumed / water_goal) * 100
                )
            )

        else:

            water_percentage = 0

        # =========================================================
        # 8. ACTIVE SUBSCRIPTION
        # =========================================================

        cur.execute("""
            SELECT
                us.subscription_id,
                us.user_id,
                us.plan_id,
                dp.plan_name,
                us.start_date,
                us.end_date,
                us.status,
                dp.price,
                dp.duration_days,
                dp.features
            FROM user_subscriptions us
            INNER JOIN diet_plans dp
                ON us.plan_id = dp.plan_id
            WHERE us.user_id = %s
              AND LOWER(us.status) = 'active'
              AND us.start_date <= %s
              AND (
                    us.end_date IS NULL
                    OR us.end_date >= %s
              )
              AND dp.is_active = TRUE
            ORDER BY
                us.end_date DESC NULLS LAST,
                us.created_at DESC
            LIMIT 1
        """, (user_id, today, today))

        subscription = cur.fetchone()

        # =========================================================
        # 9. ACTIVE PLAN
        # =========================================================

        active_plan = None
        plan_features = []

        if subscription:

            subscription_id = subscription[0]
            subscription_user_id = subscription[1]
            plan_id = subscription[2]
            plan_name = subscription[3]
            start_date = subscription[4]
            end_date = subscription[5]
            status = subscription[6]
            price = subscription[7]
            duration_days = subscription[8]
            features = subscription[9]

            if end_date:

                remaining_days = max(
                    0,
                    (end_date - today).days
                )

            else:

                remaining_days = None

            active_plan = {
                "subscription_id": subscription_id,
                "user_id": subscription_user_id,
                "plan_id": plan_id,
                "plan_name": plan_name,
                "start_date": start_date,
                "end_date": end_date,
                "status": status,
                "price": price,
                "duration_days": duration_days,
                "features": features,
                "remaining_days": remaining_days
            }

            plan_features = [
                feature.strip().lower()
                for feature in str(
                    features or ""
                ).split(",")
                if feature.strip()
            ]

        # =========================================================
        # 10. CURRENT SUBSCRIPTION
        # =========================================================

        current_subscription = subscription

        # =========================================================
        # 11. AI RECOMMENDATIONS
        # =========================================================

        recommendations = []

        if health:

            if goal == "Weight Loss":

                recommendations = [
                    "Maintain a moderate calorie deficit.",
                    "Increase protein intake to support muscle retention.",
                    "Drink enough water throughout the day.",
                    "Include vegetables and fruits in your meals."
                ]

            elif goal == "Weight Gain":

                recommendations = [
                    "Increase healthy calorie intake.",
                    "Include protein-rich foods in every meal.",
                    "Add healthy fats such as nuts and seeds.",
                    "Maintain regular meal timing."
                ]

            else:

                recommendations = [
                    "Maintain a balanced diet.",
                    "Keep your protein intake consistent.",
                    "Stay hydrated throughout the day.",
                    "Include a variety of fruits and vegetables."
                ]

        # =========================================================
        # 12. WEIGHT PROGRESS
        # =========================================================

        cur.execute("""
            SELECT
                assessment_date,
                weight
            FROM (
                SELECT
                    DATE(created_at) AS assessment_date,
                    weight,
                    created_at,
                    ROW_NUMBER() OVER (
                        PARTITION BY DATE(created_at)
                        ORDER BY created_at DESC
                    ) AS rn
                FROM health_assessment
                WHERE user_id = %s
                  AND weight IS NOT NULL
            ) AS daily_weights
            WHERE rn = 1
            ORDER BY assessment_date ASC
        """, (user_id,))

        weight_rows = cur.fetchall()

        weight_dates = []
        weight_values = []

        for row in weight_rows:

            if row[0] is not None and row[1] is not None:

                weight_dates.append(
                    row[0].strftime("%d %b %Y")
                )

                try:

                    weight_values.append(
                        float(row[1])
                    )

                except (TypeError, ValueError):

                    weight_values.append(0.0)

        # =========================================================
        # 13. SIMPLE PROGRESS SUMMARY
        # =========================================================

        starting_weight = 0.0
        current_weight = weight

        if weight_values:

            starting_weight = weight_values[0]
            current_weight = weight_values[-1]

        weight_change = round(
            current_weight - starting_weight,
            2
        )

        # =========================================================
        # 14. TODAY'S VERIFICATION STATUS
        # =========================================================

        today_verification = None
        today_verification_pending = False

        today_plan_available = (
            len(today_meals) > 0
        )

        try:

            cur.execute("""
                SELECT
                    total_questions,
                    correct_answers,
                    adherence_score
                FROM meal_verification
                WHERE user_id = %s
                  AND verification_date = %s
                LIMIT 1
            """, (user_id, today))

            today_verification = cur.fetchone()

            # -----------------------------------------------------
            # Reminder appears ONLY when:
            #
            # 1. User has an active subscription
            # 2. Today's meal plan is available
            # 3. Today's verification is not completed
            # -----------------------------------------------------

            today_verification_pending = (
                subscription is not None
                and today_plan_available
                and today_verification is None
            )

        except Exception as verification_error:

            print(
                "VERIFICATION ERROR:",
                verification_error
            )

            conn.rollback()

        # =========================================================
        # 15. APPROVED USER REVIEWS
        # =========================================================

        approved_reviews = []

        try:

            cur.execute("""
                SELECT
                    pr.review_id,
                    u.name,
                    u.email,

                    (
                        SELECT ha.age
                        FROM health_assessment ha
                        WHERE ha.user_id = pr.user_id
                        ORDER BY ha.created_at DESC
                        LIMIT 1
                    ) AS age,

                    pr.rating,
                    pr.goal,
                    pr.diet_preference,
                    pr.cuisine,
                    pr.duration_followed,
                    pr.review_message,
                    pr.progress_image,
                    pr.progress_video,
                    pr.created_at

                FROM plan_reviews pr

                JOIN users u
                    ON pr.user_id = u.user_id

                WHERE LOWER(pr.status) = 'approved'

                ORDER BY
                    pr.rating DESC,
                    pr.created_at DESC

                LIMIT 5
            """)

            review_rows = cur.fetchall()

            for row in review_rows:

                # -------------------------------------------------
                # Mask Email For Public Dashboard
                # -------------------------------------------------

                email = row[2] or ""

                if "@" in email:

                    email_name, email_domain = email.split(
                        "@",
                        1
                    )

                    if len(email_name) > 2:

                        masked_email = (
                            email_name[:2]
                            + "*" * max(
                                2,
                                len(email_name) - 2
                            )
                            + "@"
                            + email_domain
                        )

                    else:

                        masked_email = (
                            "***@"
                            + email_domain
                        )

                else:

                    masked_email = email

                # -------------------------------------------------
                # Add Approved Review
                # -------------------------------------------------

                approved_reviews.append({

                    "review_id": row[0],

                    "name": row[1],

                    "email": masked_email,

                    "age": row[3],

                    "rating": row[4],

                    "goal": row[5],

                    "diet": row[6],

                    "cuisine": row[7],

                    "duration": row[8],

                    "message": row[9],

                    "image": row[10],

                    "video": row[11],

                    "created_at": row[12]

                })

        except Exception as review_error:

            print(
                "APPROVED REVIEWS ERROR:",
                review_error
            )

            approved_reviews = []

        # =========================================================
        # 16. CLOSE DATABASE
        # =========================================================

        cur.close()
        conn.close()

        # =========================================================
        # 17. RENDER DASHBOARD
        # =========================================================

        return render_template(
            "dashboard.html",

            user=user,

            bmi=bmi,
            weight=weight,
            goal=goal,
            activity_level=activity_level,

            calories=calories,
            protein=protein,

            today_calories=today_calories,
            today_protein=today_protein,
            today_carbs=today_carbs,
            today_fat=today_fat,

            water=water,
            water_goal=water_goal,
            water_consumed=water_consumed,
            water_percentage=water_percentage,

            today_meals=today_meals,

            subscription=subscription,
            current_subscription=current_subscription,
            active_plan=active_plan,
            plan_features=plan_features,

            remaining_days=(
                active_plan["remaining_days"]
                if active_plan
                else 0
            ),

            recommendations=recommendations,

            weight_dates=weight_dates,
            weight_values=weight_values,
            starting_weight=starting_weight,
            current_weight=current_weight,
            weight_change=weight_change,

            today_verification=today_verification,
            today_verification_pending=today_verification_pending,
            today_plan_available=today_plan_available,

            approved_reviews=approved_reviews
        )

    except Exception as e:

        print(
            "DASHBOARD ERROR:",
            e
        )

        try:

            conn.rollback()
            cur.close()
            conn.close()

        except Exception:
            pass

        return (
            f"<h2>Dashboard Error</h2>"
            f"<pre>{e}</pre>",
            500
        )
# =============================================================
# ADD WATER
# =============================================================

@app.route('/water/add', methods=['POST'])
@login_required
def add_water():

    user_id = session["user_id"]

    # =========================================================
    # GET WATER AMOUNT
    # =========================================================

    try:

        amount = float(
            request.form.get(
                "amount",
                0
            )
        )

    except (TypeError, ValueError):

        amount = 0


    # =========================================================
    # VALIDATE
    # =========================================================

    if amount <= 0:

        flash(
            "Please enter a valid water amount.",
            "error"
        )

        return redirect(
            url_for('dashboard')
        )


    conn = get_connection()
    cur = conn.cursor()

    today = date.today()


    try:

        # =====================================================
        # CHECK TODAY'S WATER RECORD
        # =====================================================

        cur.execute("""
            SELECT
                water_consumed
            FROM water_tracking
            WHERE user_id = %s
              AND tracking_date = %s
            LIMIT 1
        """, (
            user_id,
            today
        ))

        existing = cur.fetchone()


        # =====================================================
        # UPDATE EXISTING RECORD
        # =====================================================

        if existing:

            current_water = 0.0

            try:

                current_water = float(
                    existing[0] or 0
                )

            except (TypeError, ValueError):

                current_water = 0.0


            new_total = current_water + amount


            cur.execute("""
                UPDATE water_tracking
                SET water_consumed = %s
                WHERE user_id = %s
                  AND tracking_date = %s
            """, (
                new_total,
                user_id,
                today
            ))


        # =====================================================
        # INSERT FIRST WATER RECORD FOR TODAY
        # =====================================================

        else:

            cur.execute("""
                INSERT INTO water_tracking
                (
                    user_id,
                    tracking_date,
                    water_consumed
                )
                VALUES
                (
                    %s,
                    %s,
                    %s
                )
            """, (
                user_id,
                today,
                amount
            ))


        # =====================================================
        # SAVE
        # =====================================================

        conn.commit()


        flash(
            f"{amount:g} L water added successfully.",
            "success"
        )


    except Exception as e:

        conn.rollback()

        print(
            "ADD WATER ERROR:",
            e
        )

        flash(
            "Unable to update water intake.",
            "error"
        )


    finally:

        cur.close()
        conn.close()


    return redirect(
        url_for('dashboard')
    )


def get_user_subscription(user_id):
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT
                us.subscription_id,
                us.plan_id,
                us.start_date,
                us.end_date,
                us.status,
                dp.plan_name,
                dp.features
            FROM user_subscriptions us
            LEFT JOIN diet_plans dp
                ON us.plan_id = dp.plan_id
            WHERE us.user_id = %s
            ORDER BY us.end_date DESC NULLS LAST
            LIMIT 1
        """, (user_id,))

        subscription = cur.fetchone()

        if not subscription:
            return {
                "active": False,
                "expired": False,
                "plan_id": None,
                "plan_name": "Free",
                "features": []
            }

        (
            subscription_id,
            plan_id,
            start_date,
            end_date,
            status,
            plan_name,
            features
        ) = subscription

        today = date.today()

        # Check expiry
        expired = False

        if end_date and end_date < today:
            expired = True

        # Check status
        active = (
            str(status).lower() == "active"
            and not expired
        )

        # Convert features safely
        if features is None:
            feature_list = []

        elif isinstance(features, list):
            feature_list = features

        elif isinstance(features, str):
            feature_list = [
                f.strip()
                for f in features.split(",")
                if f.strip()
            ]

        else:
            feature_list = []

        return {
            "active": active,
            "expired": expired,
            "subscription_id": subscription_id,
            "plan_id": plan_id,
            "plan_name": plan_name or "Free",
            "start_date": start_date,
            "end_date": end_date,
            "status": status,
            "features": feature_list
        }

    finally:
        cur.close()
        conn.close()
def has_subscription_feature(user_id, feature_name):
    subscription = get_user_subscription(user_id)

    if not subscription["active"]:
        return False

    features = [
        str(feature).strip().lower()
        for feature in subscription.get("features", [])
    ]

    return feature_name.strip().lower() in features
@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html')

@app.route('/assessment', methods=['GET', 'POST'])
@login_required
def assessment():

    if request.method == "POST":

        user_id = session["user_id"]

        # -----------------------------
        # Personal Information
        # -----------------------------
        age = int(request.form['age'])
        gender = request.form['gender']

        height = float(request.form['height'])
        weight = float(request.form['weight'])

        # -----------------------------
        # Lifestyle
        # -----------------------------
        activity_level = request.form['activity_level']
        sleep_hours = int(request.form['sleep_hours'])
        water_intake = float(request.form['water_intake'])

        exercise_frequency = request.form['exercise_frequency']
        meals_per_day = int(request.form['meals_per_day'])

        # -----------------------------
        # Health Goal
        # -----------------------------
        goal = request.form['goal']

        # -----------------------------
        # Diet Preference
        # -----------------------------
        diet_preference = request.form['diet_preference']
        preferred_cuisine = request.form['preferred_cuisine']

        # -----------------------------
        # Medical Information
        # -----------------------------
        medical_condition = request.form['medical_condition']
        allergies = request.form['allergies']
        additional_notes = request.form['additional_notes']

        # -----------------------------
        # BMI Calculation
        # -----------------------------
        bmi = weight / ((height / 100) ** 2)

        # -----------------------------
        # Save Assessment
        # -----------------------------
        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO health_assessment
            (
                user_id,
                age,
                gender,
                height,
                weight,
                bmi,
                goal,
                activity_level,
                diet_preference,
                sleep_hours,
                water_intake,
                medical_condition,
                additional_notes,
                exercise_frequency,
                allergies,
                meals_per_day,
                preferred_cuisine
            )

            VALUES
            (
                %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s
            )
        """,
        (
            user_id,
            age,
            gender,
            height,
            weight,
            bmi,
            goal,
            activity_level,
            diet_preference,
            sleep_hours,
            water_intake,
            medical_condition,
            additional_notes,
            exercise_frequency,
            allergies,
            meals_per_day,
            preferred_cuisine
        ))

        conn.commit()

        cur.close()
        conn.close()

        return redirect('/recommendation')

    return render_template('assessment.html')
@app.route('/bmi', methods=['GET','POST'])
@login_required
def bmi():

    bmi = None
    category = ""
    status = ""
    height = None
    weight = None


    user_id = session['user_id']


    conn = get_connection()
    cur = conn.cursor()


    # If user calculates BMI
    if request.method == "POST":

        height = float(request.form["height"])
        weight = float(request.form["weight"])


        height_meter = height / 100

        bmi = round(weight / (height_meter * height_meter), 2)


        if bmi < 18.5:
            category = "Underweight"
            status = "Need weight gain"

        elif bmi < 25:
            category = "Normal Weight"
            status = "Healthy"

        elif bmi < 30:
            category = "Overweight"
            status = "Need weight control"

        else:
            category = "Obese"
            status = "Need medical guidance"



        # Save BMI into health_assessment table
        cur.execute("""
            UPDATE health_assessment
            SET height=%s,
                weight=%s,
                bmi=%s
            WHERE user_id=%s
        """,
        (
            height,
            weight,
            bmi,
            user_id
        ))


        conn.commit()


        print("BMI:", bmi)
        print("Category:", category)



    # Load previous BMI when returning to page
    else:

        cur.execute("""
            SELECT height, weight, bmi
            FROM health_assessment
            WHERE user_id=%s
            ORDER BY created_at DESC
            LIMIT 1
        """,
        (user_id,))


        data = cur.fetchone()


        if data:

            height = data[0]
            weight = data[1]
            bmi = data[2]


            if bmi < 18.5:
                category = "Underweight"
                status = "Need weight gain"

            elif bmi < 25:
                category = "Normal Weight"
                status = "Healthy"

            elif bmi < 30:
                category = "Overweight"
                status = "Need weight control"

            else:
                category = "Obese"
                status = "Need medical guidance"



    cur.close()
    conn.close()


    return render_template(
        "bmi.html",
        bmi=bmi,
        category=category,
        status=status,
        height=height,
        weight=weight
    )
@app.route('/calorie', methods=['GET','POST'])
@login_required
def calorie():

    user_id = session['user_id']
    ai_summary = []


    conn = get_connection()
    cur = conn.cursor()


    cur.execute("""
    SELECT age,
           gender,
           height,
           weight,
           activity_level,
           goal,
           diet_preference,
           bmi
    FROM health_assessment
    WHERE user_id=%s
    ORDER BY created_at DESC
    LIMIT 1
""",(user_id,))


    data = cur.fetchone()


    calories = 0
    protein = 0
    carbs = 0
    water = 0


    if data:

        age = data[0]
        gender = data[1]
        height = data[2]
        weight = data[3]
        activity = data[4]
        goal = data[5]
        diet = data[6]
        bmi = data[7]


        # BMR

        if gender == "Male":

            bmr = (
                10*weight +
                6.25*height -
                5*age +
                5
            )

        else:

            bmr = (
                10*weight +
                6.25*height -
                5*age -
                161
            )


        activity_factor = {
            "Sedentary":1.2,
            "Lightly Active":1.375,
            "Moderately Active":1.55,
            "Very Active":1.725
        }


        calories = round(
            bmr * activity_factor.get(activity,1.2)
        )


        # Goal adjustment

        if goal == "Weight Loss":
            calories -= 500

        elif goal == "Weight Gain":
            calories += 500



        protein = round(weight * 1.5)

        carbs = round((calories * 0.45)/4)

        water = round(weight * 0.04,2)
        # AI Nutrition Summary Prediction
        
    if bmi < 18.5:
        ai_summary.append(
        "AI Prediction: Your BMI indicates underweight. Increase calorie and protein intake."
    )
    elif bmi < 25:
        ai_summary.append(
        "AI Prediction: Your BMI is healthy. Maintain your balanced nutrition plan."
    )
    else:
        ai_summary.append(
        "AI Prediction: Focus on calorie control and healthy food choices."
    )
        if goal == "Weight Loss":
            ai_summary.append(
        "AI Recommendation: Choose high protein, low calorie meals for weight management."
    )
            if diet == "Vegetarian":
                ai_summary.append(
        "AI Recommendation: Prefer foods like lentils, tofu, paneer, beans and vegetables."
    )



    cur.close()
    conn.close()


    return render_template(
        "calorie.html",
        ai_summary=ai_summary,
        age=age,
        gender=gender,
        height=height,
        weight=weight,
        activity=activity,
        goal=goal,
        calories=calories,
        protein=protein,
        carbs=carbs,
        water=water
    )

@app.route('/recommendation')
@login_required
def user_recommendation():

    conn = get_connection()
    cur = conn.cursor()

    # -----------------------------------------
    # Fetch latest assessment
    # -----------------------------------------
    cur.execute("""
        SELECT
            age,
            gender,
            height,
            weight,
            bmi,
            goal,
            activity_level,
            diet_preference,
            sleep_hours,
            water_intake,
            medical_condition,
            additional_notes,
            preferred_cuisine
        FROM health_assessment
        WHERE user_id=%s
        ORDER BY created_at DESC
        LIMIT 1
    """, (session["user_id"],))

    assessment = cur.fetchone()

    if not assessment:
        cur.close()
        conn.close()
        return redirect(url_for("assessment"))

    # -----------------------------------------
    # User Data
    # -----------------------------------------
    age = assessment[0]
    gender = assessment[1]
    height = assessment[2]
    weight = assessment[3]
    bmi = round(assessment[4], 1)

    goal = assessment[5]
    activity = assessment[6]
    diet = assessment[7]

    sleep = assessment[8]
    water = assessment[9]

    medical = assessment[10]
    notes = assessment[11]

    # -----------------------------------------
    # Cuisine
    # -----------------------------------------
    cuisine = assessment[12]
    selected_cuisine = cuisine.strip() if cuisine else ""

    # -----------------------------------------
    # Normalize Goal
    # -----------------------------------------
    # Assessment page uses "Maintain Weight"
    # Recommendation logic uses "Maintenance"
    if goal == "Maintain Weight":
        goal = "Maintenance"

    # -----------------------------------------
    # Normalize Diet
    # -----------------------------------------
    diet = diet.strip() if diet else ""

    # -----------------------------------------
    # BMR Calculation
    # -----------------------------------------
    if gender.lower() == "male":

        bmr = (
            (10 * weight)
            + (6.25 * height)
            - (5 * age)
            + 5
        )

    else:

        bmr = (
            (10 * weight)
            + (6.25 * height)
            - (5 * age)
            - 161
        )

    # -----------------------------------------
    # Activity Multiplier
    # -----------------------------------------
    activity_levels = {
        "Sedentary": 1.2,
        "Lightly Active": 1.375,
        "Moderately Active": 1.55,
        "Very Active": 1.725,
        "Extra Active": 1.9
    }

    multiplier = activity_levels.get(activity, 1.2)

    daily_calories = round(bmr * multiplier)

    # -----------------------------------------
    # Protein Requirement
    # -----------------------------------------
    if goal == "Weight Loss":

        protein = round(weight * 1.4)

    elif goal == "Weight Gain":

        protein = round(weight * 1.8)

    elif goal == "Muscle Gain":

        protein = round(weight * 1.8)

    elif goal == "Maintenance":

        protein = round(weight * 1.2)

    else:

        protein = round(weight * 1.2)

    # -----------------------------------------
    # Meal Calorie Target
    # -----------------------------------------
    if goal == "Weight Loss":

        meal_calorie_target = max(
            300,
            round((daily_calories - 300) / 3)
        )

    elif goal == "Weight Gain":

        meal_calorie_target = round(
            (daily_calories + 300) / 3
        )

    elif goal == "Muscle Gain":

        meal_calorie_target = round(
            (daily_calories + 250) / 3
        )

    else:

        # Maintenance
        meal_calorie_target = round(
            daily_calories / 3
        )

    # -----------------------------------------
    # Recommended Meals
    # -----------------------------------------
    #
    # Diet rules:
    #
    # Vegetarian     -> vegetarian = 1
    # Vegan          -> vegan = 1
    # Non-Vegetarian -> vegetarian = 0
    # Jain           -> vegetarian = 1
    #
    # Jain is treated as vegetarian-compatible
    # because the foods table does not contain
    # a separate Jain column.
    # -----------------------------------------

    recommended_foods = []

    if diet == "Vegetarian":

        diet_condition = "vegetarian = 1"

    elif diet == "Vegan":

        diet_condition = "vegan = 1"

    elif diet == "Non-Vegetarian":

        diet_condition = "vegetarian = 0"

    elif diet == "Jain":

        diet_condition = "vegetarian = 1"

    else:

        # Safe default
        diet_condition = "vegetarian = 1"

    # -----------------------------------------
    # Build Recommendation Query
    # -----------------------------------------

    if selected_cuisine:

        query = f"""
            SELECT
                meal_name,
                calories,
                protein
            FROM (
                SELECT DISTINCT ON (meal_name)
                    meal_name,
                    calories,
                    protein
                FROM foods
                WHERE {diet_condition}
                  AND is_healthy = 1
                  AND LOWER(TRIM(cuisine)) = LOWER(TRIM(%s))
                ORDER BY
                    meal_name,
                    ABS(calories - %s),
                    ABS(protein - %s)
            ) AS unique_foods
            ORDER BY
                ABS(calories - %s),
                ABS(protein - %s)
            LIMIT 5
        """

        cur.execute(
            query,
            (
                selected_cuisine,
                meal_calorie_target,
                protein / 3,
                meal_calorie_target,
                protein / 3
            )
        )

    else:

        query = f"""
            SELECT
                meal_name,
                calories,
                protein
            FROM (
                SELECT DISTINCT ON (meal_name)
                    meal_name,
                    calories,
                    protein
                FROM foods
                WHERE {diet_condition}
                  AND is_healthy = 1
                ORDER BY
                    meal_name,
                    ABS(calories - %s),
                    ABS(protein - %s)
            ) AS unique_foods
            ORDER BY
                ABS(calories - %s),
                ABS(protein - %s)
            LIMIT 5
        """

        cur.execute(
            query,
            (
                meal_calorie_target,
                protein / 3,
                meal_calorie_target,
                protein / 3
            )
        )

    recommended_foods = cur.fetchall()

    # -----------------------------------------
    # Health Analysis
    # -----------------------------------------

    if bmi < 18.5:

        bmi_analysis = (
            "Your BMI indicates that you are underweight. "
            "Increase calorie intake with nutritious foods."
        )

    elif bmi < 25:

        bmi_analysis = (
            "Your BMI falls within the healthy range. "
            "Maintain a balanced diet and regular exercise."
        )

    elif bmi < 30:

        bmi_analysis = (
            "Your BMI indicates that you are overweight. "
            "Weight loss is recommended."
        )

    else:

        bmi_analysis = (
            "Your BMI indicates obesity. "
            "Consult a healthcare professional."
        )

    # -----------------------------------------
    # Calorie Analysis
    # -----------------------------------------

    calorie_analysis = (
        f"Your estimated daily calorie requirement is "
        f"{daily_calories} kcal/day."
    )

    # -----------------------------------------
    # Protein Analysis
    # -----------------------------------------

    if goal == "Weight Loss":

        protein_analysis = (
            f"For healthy weight loss, consume approximately "
            f"{protein}g protein daily."
        )

    elif goal == "Weight Gain":

        protein_analysis = (
            f"For healthy weight gain, consume approximately "
            f"{protein}g protein daily."
        )

    elif goal == "Muscle Gain":

        protein_analysis = (
            f"For muscle development, consume approximately "
            f"{protein}g protein daily."
        )

    else:

        protein_analysis = (
            f"Maintain approximately {protein}g protein daily."
        )

    # -----------------------------------------
    # Water Analysis
    # -----------------------------------------

    if water is None:
        water = 0

    if water < 2:

        water_analysis = (
            "Increase your water intake."
        )

    elif water <= 3.5:

        water_analysis = (
            "Your hydration level is good."
        )

    else:

        water_analysis = (
            "Excellent hydration. Keep it up."
        )

    # -----------------------------------------
    # AI Goal Prediction
    # -----------------------------------------

    if goal == "Weight Loss":

        if bmi >= 25:

            prediction = "Weight Loss Plan"

            prediction_text = (
                "Based on your BMI, activity level, and health assessment, "
                "the AI recommends a Weight Loss Plan to help you achieve "
                "a healthier body weight."
            )

        else:

            prediction = "Healthy Weight Loss Plan"

            prediction_text = (
                "Based on your healthy BMI and selected goal, "
                "the AI recommends a Healthy Weight Loss Plan "
                "focused on reducing body fat while maintaining muscle."
            )

    elif goal == "Weight Gain":

        prediction = "Weight Gain Plan"

        prediction_text = (
            "Based on your profile, the AI recommends a Weight Gain Plan "
            "with increased calories and protein intake."
        )

    elif goal == "Muscle Gain":

        prediction = "Muscle Gain Plan"

        prediction_text = (
            "Based on your profile, activity level, and selected goal, "
            "the AI recommends a Muscle Gain Plan with adequate calories "
            "and protein to support muscle development."
        )

    else:

        prediction = "Weight Maintenance Plan"

        prediction_text = (
            "Based on your profile and health assessment, "
            "the AI recommends maintaining your current healthy lifestyle."
        )

    # -----------------------------------------
    # Personalized Recommendations
    # -----------------------------------------

    recommendations = []

    if goal == "Weight Loss":

        recommendations.append(
            "Eat 4–5 balanced meals per day."
        )

        recommendations.append(
            "Increase fruits and vegetables."
        )

        recommendations.append(
            "Consume lean protein sources."
        )

        recommendations.append(
            "Limit sugary drinks and processed foods."
        )

        recommendations.append(
            "Exercise for at least 30 minutes daily."
        )

    elif goal == "Weight Gain":

        recommendations.append(
            "Increase healthy calorie intake."
        )

        recommendations.append(
            "Eat protein-rich foods."
        )

        recommendations.append(
            "Include healthy fats such as nuts and seeds."
        )

        recommendations.append(
            "Perform strength training regularly."
        )

        recommendations.append(
            "Eat every 3–4 hours."
        )

    elif goal == "Muscle Gain":

        recommendations.append(
            "Include protein-rich foods in your meals."
        )

        recommendations.append(
            "Maintain sufficient calorie intake."
        )

        recommendations.append(
            "Include strength training regularly."
        )

        recommendations.append(
            "Include healthy carbohydrates for energy."
        )

        recommendations.append(
            "Maintain adequate hydration and sleep."
        )

    else:

        recommendations.append(
            "Maintain a balanced diet."
        )

        recommendations.append(
            "Eat fresh fruits and vegetables."
        )

        recommendations.append(
            "Stay physically active."
        )

        recommendations.append(
            "Drink sufficient water."
        )

        recommendations.append(
            "Sleep 7–8 hours daily."
        )

    # -----------------------------------------
    # Diet Preference Recommendation
    # -----------------------------------------

    if diet == "Vegetarian":

        recommendations.append(
            "Include paneer, tofu, lentils and beans."
        )

    elif diet == "Vegan":

        recommendations.append(
            "Include soy products, quinoa and chickpeas."
        )

    elif diet == "Jain":

        recommendations.append(
            "Choose vegetarian foods suitable for your Jain dietary preferences."
        )

    else:

        recommendations.append(
            "Include lean chicken, fish and eggs."
        )

    # -----------------------------------------
    # Cuisine Recommendation
    # -----------------------------------------

    if selected_cuisine:

        recommendations.append(
            f"Recommended meals are selected according to your "
            f"{selected_cuisine} cuisine preference."
        )

    # -----------------------------------------
    # Risk Alerts
    # -----------------------------------------

    if bmi >= 30:

        risk_alert = (
            "High BMI detected. Consider consulting a healthcare professional."
        )

    elif bmi >= 25:

        risk_alert = (
            "You are slightly overweight. Regular exercise is recommended."
        )

    elif bmi < 18.5:

        risk_alert = (
            "You are underweight. Increase nutritious calorie intake."
        )

    else:

        risk_alert = (
            "No major health risks detected from the current assessment."
        )

    # -----------------------------------------
    # Confidence / Recommendation Match Score
    # -----------------------------------------

    if recommended_foods:
        match_scores = []

        target_calories = max(float(meal_calorie_target or 0), 1)
        target_protein = max(float(protein or 0) / 3, 1)

        for food in recommended_foods:
            food_calories = float(food[1] or 0)
            food_protein = float(food[2] or 0)

            calorie_match = max(
                0,
                100 - (
                    abs(food_calories - target_calories)
                    / target_calories * 100
                )
            )

            protein_match = max(
                0,
                100 - (
                    abs(food_protein - target_protein)
                    / target_protein * 100
                )
            )

            food_score = (
                calorie_match * 0.60
                + protein_match * 0.40
            )

            match_scores.append(food_score)

        confidence = round(sum(match_scores) / len(match_scores))
    else:
        confidence = 0

    confidence = max(0, min(confidence, 100))

    # -----------------------------------------
    # Close Database
    # -----------------------------------------

    cur.close()
    conn.close()

    # -----------------------------------------
    # Render Recommendation Page
    # -----------------------------------------

    return render_template(
        "recommendation.html",

        age=age,
        gender=gender,
        height=height,
        weight=weight,

        bmi=bmi,

        goal=goal,
        activity=activity,
        diet=diet,
        cuisine=cuisine,

        sleep=sleep,
        water=water,

        medical=medical,
        notes=notes,

        calories=daily_calories,
        protein=protein,

        bmi_analysis=bmi_analysis,
        calorie_analysis=calorie_analysis,
        protein_analysis=protein_analysis,
        water_analysis=water_analysis,

        prediction=prediction,
        prediction_text=prediction_text,

        recommendations=recommendations,
        risk_alert=risk_alert,

        confidence=confidence,

        recommended_foods=recommended_foods
    )
# =============================================================
# AI CHATBOT
# =============================================================

@app.route('/chatbot', methods=['POST'])
@login_required
def chatbot():

    user_id = session["user_id"]

    try:

        # =====================================================
        # GET USER MESSAGE
        # =====================================================

        data = request.get_json()

        if not data:
            return {
                "success": False,
                "message": "No message received."
            }, 400

        user_message = data.get("message", "").strip()

        if not user_message:
            return {
                "success": False,
                "message": "Please enter a question."
            }, 400


        # =====================================================
        # GET LATEST HEALTH ASSESSMENT
        # =====================================================

        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT
                age,
                gender,
                height,
                weight,
                bmi,
                goal,
                activity_level,
                diet_preference,
                water_intake,
                preferred_cuisine
            FROM health_assessment
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (user_id,))

        assessment = cur.fetchone()

        cur.close()
        conn.close()


        # =====================================================
        # CHECK HEALTH ASSESSMENT
        # =====================================================

        if not assessment:

            return {
                "success": True,
                "reply": (
                    "Please complete your Health Assessment first. "
                    "After that, I can give you personalized diet "
                    "and nutrition guidance."
                )
            }


        # =====================================================
        # GET ASSESSMENT VALUES
        # =====================================================

        (
            age,
            gender,
            height,
            weight,
            bmi,
            goal,
            activity_level,
            diet_preference,
            water_intake,
            preferred_cuisine
        ) = assessment


        # =====================================================
        # CALCULATE CALORIE / PROTEIN TARGETS
        # SAME LOGIC AS DASHBOARD
        # =====================================================

        try:

            weight_value = (
                float(weight)
                if weight is not None
                else 0.0
            )

        except (TypeError, ValueError):

            weight_value = 0.0


        if goal == "Weight Loss":

            daily_calories = round(
                weight_value * 25
            )

            protein = round(
                weight_value * 1.4
            )


        elif goal == "Weight Gain":

            daily_calories = round(
                weight_value * 35
            )

            protein = round(
                weight_value * 1.8
            )


        else:

            daily_calories = round(
                weight_value * 30
            )

            protein = round(
                weight_value * 1.2
            )


        # =====================================================
        # BASIC USER MESSAGE
        # =====================================================

        message_lower = user_message.lower()


        # =====================================================
        # CALORIE QUESTIONS
        # =====================================================

        if (
            "calorie" in message_lower
            or "calories" in message_lower
            or "calory" in message_lower
            or "celory" in message_lower
            or "celories" in message_lower
        ):

            reply = (
                f"Based on your latest Health Assessment, "
                f"your daily calorie target is approximately "
                f"{daily_calories} kcal. "
                f"Your current goal is {goal}."
            )


        # =====================================================
        # PROTEIN QUESTIONS
        # =====================================================

        elif "protein" in message_lower:

            reply = (
                f"Your current protein target is approximately "
                f"{protein} g per day. "
                f"Since your goal is {goal}, try to include "
                f"protein sources throughout your meals."
            )


        # =====================================================
        # WATER QUESTIONS
        # =====================================================

        elif (
            "water" in message_lower
            or "hydration" in message_lower
        ):

            try:

                water_value = (
                    float(water_intake)
                    if water_intake is not None
                    else 0.0
                )

            except (TypeError, ValueError):

                water_value = 0.0


            reply = (
                f"Your current water target from your Health "
                f"Assessment is approximately {water_value:.1f} L "
                f"per day. "
                f"Try to spread your water intake throughout the day."
            )


        # =====================================================
        # BMI QUESTIONS
        # =====================================================

        elif "bmi" in message_lower:

            try:

                bmi_value = (
                    float(bmi)
                    if bmi is not None
                    else 0.0
                )

            except (TypeError, ValueError):

                bmi_value = 0.0


            reply = (
                f"Your latest recorded BMI is approximately "
                f"{bmi_value:.1f}. "
                f"Your height is {height} cm and your weight is "
                f"{weight} kg."
            )


        # =====================================================
        # GOAL QUESTIONS
        # =====================================================

        elif "goal" in message_lower:

            reply = (
                f"Your current health goal is {goal}. "
                f"Your activity level is {activity_level}, "
                f"and your diet preference is {diet_preference}."
            )


        # =====================================================
        # SPECIFIC FOOD QUESTIONS
        # =====================================================

        elif (
            "tofu" in message_lower
            or "rice" in message_lower
            or "vegetable" in message_lower
            or "vegetables" in message_lower
            or "paneer" in message_lower
            or "dal" in message_lower
            or "lentil" in message_lower
            or "lentils" in message_lower
        ):

            if "tofu" in message_lower:

                reply = (
                    f"Yes, tofu can be a good option for your "
                    f"{diet_preference} diet and {goal.lower()} goal. "
                    f"It provides plant-based protein and can be "
                    f"included in balanced meals. "
                    f"For your Chinese cuisine preference, "
                    f"vegetable tofu stir-fry is one suitable option. "
                    f"Keep the portion balanced with your daily "
                    f"calorie target of approximately "
                    f"{daily_calories} kcal."
                )

            elif (
                "vegetable" in message_lower
                or "vegetables" in message_lower
            ):

                reply = (
                    f"Vegetables are a useful part of a balanced "
                    f"{diet_preference} diet. "
                    f"For your {goal.lower()} goal, include a variety "
                    f"of vegetables in your meals and combine them "
                    f"with a suitable protein source."
                )

            elif "paneer" in message_lower:

                reply = (
                    f"Paneer can be included in a vegetarian diet "
                    f"in a controlled portion. "
                    f"For your {goal.lower()} goal, choose a suitable "
                    f"portion and balance it with vegetables and "
                    f"other nutrient-rich foods."
                )

            elif (
                "dal" in message_lower
                or "lentil" in message_lower
                or "lentils" in message_lower
            ):

                reply = (
                    f"Dal and lentils can be good protein-rich options "
                    f"for your vegetarian diet. "
                    f"They can be included as part of balanced meals "
                    f"for your {goal.lower()} goal."
                )

            elif "rice" in message_lower:

                reply = (
                    f"Rice can be included in your diet, especially "
                    f"when the portion is appropriate for your "
                    f"{goal.lower()} goal. "
                    f"Consider pairing rice with vegetables and a "
                    f"protein source such as tofu or dal."
                )

            else:

                reply = (
                    f"You can include this food as part of a balanced "
                    f"{diet_preference} diet while keeping your "
                    f"{goal.lower()} goal in mind."
                )


        # =====================================================
        # DIET QUESTIONS
        # =====================================================

        elif (
            "diet" in message_lower
            or "vegetarian" in message_lower
            or "vegan" in message_lower
        ):

            reply = (
                f"Your selected diet preference is "
                f"{diet_preference}. "
                f"I can help you choose meals that match "
                f"your diet preference and your {goal.lower()} goal."
            )


        # =====================================================
        # CUISINE QUESTIONS
        # =====================================================

        elif (
            "cuisine" in message_lower
            or "indian" in message_lower
            or "chinese" in message_lower
            or "mexican" in message_lower
            or "mediterranean" in message_lower
        ):

            cuisine_text = (
                preferred_cuisine
                if preferred_cuisine
                else "your selected preference"
            )

            reply = (
                f"Your selected cuisine preference is "
                f"{cuisine_text}. "
                f"I can use this preference when suggesting "
                f"meal ideas."
            )


        # =====================================================
        # MEAL SUGGESTION QUESTIONS
        # =====================================================

        elif (
            "meal" in message_lower
            or "food" in message_lower
            or "suggest a meal" in message_lower
            or "meal suggestion" in message_lower
            or "what should i eat" in message_lower
            or "what can i eat" in message_lower
        ):

            cuisine_text = (
                preferred_cuisine
                if preferred_cuisine
                else "your preferred cuisine"
            )

            diet_text = (
                diet_preference
                if diet_preference
                else "your selected diet"
            )

            reply = (
                f"For your {goal} goal and {diet_text} diet, "
                f"I suggest a {cuisine_text} meal such as "
                f"vegetable tofu stir-fry with brown rice. "
                f"This can be a balanced meal option with "
                f"vegetables, protein, and carbohydrates. "
                f"Try to keep the portion suitable for your "
                f"daily calorie target of approximately "
                f"{daily_calories} kcal."
            )


        # =====================================================
        # HEALTHY EATING TIPS
        # =====================================================

        elif (
            "healthy eating" in message_lower
            or "healthy food" in message_lower
            or "eating tips" in message_lower
            or "nutrition tips" in message_lower
            or "healthy diet" in message_lower
            or "healthy tips" in message_lower
        ):

            reply = (
                f"Here are some healthy eating tips for your "
                f"{goal.lower()} goal:\n\n"
                f"1. Include plenty of vegetables and whole foods "
                f"in your meals.\n"
                f"2. Include a good protein source with each meal "
                f"to help meet your daily target of approximately "
                f"{protein} g.\n"
                f"3. Choose whole grains and keep portion sizes "
                f"appropriate for your calorie target of about "
                f"{daily_calories} kcal per day.\n"
                f"4. Limit highly processed foods, sugary drinks, "
                f"and excessive added sugar.\n"
                f"5. Stay hydrated and aim for your Health Assessment "
                f"water target throughout the day."
            )


        # =====================================================
        # DEFAULT RESPONSE
        # =====================================================

        else:

            reply = (
                f"I can help you with your {goal.lower()} goal. "
                f"You can ask me about calories, protein, water, "
                f"BMI, diet, cuisine, meal suggestions, healthy "
                f"eating tips, or specific foods."
            )


        # =====================================================
        # RETURN RESPONSE
        # =====================================================

        return {
            "success": True,
            "reply": reply
        }


    # =========================================================
    # ERROR HANDLING
    # =========================================================

    except Exception as e:

        print(
            "CHATBOT ERROR:",
            str(e)
        )

        return {
            "success": False,
            "message": (
                "Something went wrong while processing "
                "your question."
            )
        }, 500

@app.route('/nutrition')
@login_required
@subscription_required("Nutrition recommendation")
def nutrition():

    user_id = session["user_id"]

    conn = get_connection()
    cur = conn.cursor()

    try:

        # =========================================================
        # 1. GET LATEST HEALTH ASSESSMENT
        # =========================================================

        cur.execute("""
            SELECT
                age,
                gender,
                height,
                weight,
                bmi,
                goal,
                activity_level,
                diet_preference
            FROM health_assessment
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (user_id,))

        assessment = cur.fetchone()

        if not assessment:
            flash(
                "Please complete your Health Assessment first.",
                "warning"
            )
            return redirect(url_for("assessment"))

        (
            age,
            gender,
            height,
            weight,
            bmi,
            goal,
            activity_level,
            diet_preference
        ) = assessment

        # =========================================================
        # 2. SAFE NUMERIC CONVERSION
        # =========================================================

        try:
            age = int(age)
        except (TypeError, ValueError):
            age = 0

        try:
            height = float(height)
        except (TypeError, ValueError):
            height = 0.0

        try:
            weight = float(weight)
        except (TypeError, ValueError):
            weight = 0.0

        try:
            bmi = float(bmi) if bmi is not None else 0.0
        except (TypeError, ValueError):
            bmi = 0.0

        # =========================================================
        # 3. BMR
        # =========================================================

        if str(gender).strip().lower() == "male":

            bmr = (
                (10 * weight)
                + (6.25 * height)
                - (5 * age)
                + 5
            )

        else:

            bmr = (
                (10 * weight)
                + (6.25 * height)
                - (5 * age)
                - 161
            )

        # =========================================================
        # 4. ACTIVITY FACTOR
        # =========================================================

        activity_factor = {
            "Sedentary": 1.20,
            "Lightly Active": 1.375,
            "Moderately Active": 1.55,
            "Very Active": 1.725,
            "Extra Active": 1.90
        }

        calories = round(
            bmr * activity_factor.get(
                activity_level,
                1.20
            )
        )

        # =========================================================
        # 5. GOAL ADJUSTMENT
        # =========================================================

        if goal == "Weight Loss":

            calories -= 500

        elif goal == "Weight Gain":

            calories += 500

        calories = max(calories, 1200)

        # =========================================================
        # 6. DAILY NUTRITION TARGETS
        # =========================================================

        if goal == "Weight Loss":

            protein = round(weight * 1.5)

        elif goal == "Weight Gain":

            protein = round(weight * 1.8)

        else:

            protein = round(weight * 1.2)

        carbs = round((calories * 0.50) / 4)
        fat = round((calories * 0.25) / 9)
        fiber = 30
        water = round(weight * 0.035, 1)

        # =========================================================
        # 7. MEAL CALORIE TARGETS
        # =========================================================

        meal_targets = {
            "breakfast": {
                "calories": round(calories * 0.25),
                "protein": round(protein * 0.25)
            },
            "lunch": {
                "calories": round(calories * 0.35),
                "protein": round(protein * 0.35)
            },
            "snack": {
                "calories": round(calories * 0.10),
                "protein": round(protein * 0.10)
            },
            "dinner": {
                "calories": round(calories * 0.30),
                "protein": round(protein * 0.30)
            }
        }

        # =========================================================
        # 8. FETCH NUTRITION DATABASE
        # =========================================================

        cur.execute("""
            SELECT
                food,
                caloric_value,
                protein,
                carbohydrates,
                fat
            FROM nutrition_data
            WHERE food IS NOT NULL
              AND caloric_value IS NOT NULL
              AND protein IS NOT NULL
              AND carbohydrates IS NOT NULL
              AND fat IS NOT NULL
        """)

        rows = cur.fetchall()

        # =========================================================
        # 9. CLEAN NUTRITION DATA
        # =========================================================

        foods = []

        for row in rows:

            try:

                name = str(row[0]).strip()
                kcal = float(row[1])
                prot = float(row[2])
                carbs_value = float(row[3])
                fat_value = float(row[4])

                if not name:
                    continue

                if kcal <= 0:
                    continue

                if prot < 0:
                    continue

                if carbs_value < 0:
                    continue

                if fat_value < 0:
                    continue

                # Ignore unusably tiny records
                if kcal < 50:
                    continue

                foods.append({
                    "food": name,
                    "calories": kcal,
                    "protein": prot,
                    "carbohydrates": carbs_value,
                    "fat": fat_value
                })

            except (TypeError, ValueError):
                continue

        # =========================================================
        # 10. REMOVE UNSUITABLE FOODS
        # =========================================================

        excluded_keywords = [
            "chocolate",
            "candy",
            "cake",
            "cookie",
            "cookies",
            "donut",
            "doughnut",
            "pastry",
            "brownie",
            "ice cream",
            "icecream",
            "soda",
            "soft drink",
            "syrup",
            "frosting",
            "dessert",
            "chips",
            "crisps",
            "sweetened",
            "sugar",
            "jam",
            "jelly"
        ]

        non_vegetarian_keywords = [
            "chicken",
            "beef",
            "pork",
            "turkey",
            "lamb",
            "mutton",
            "duck",
            "goose",
            "fish",
            "salmon",
            "tuna",
            "sardine",
            "anchovy",
            "shrimp",
            "prawn",
            "crab",
            "lobster",
            "seafood",
            "meat",
            "bacon",
            "ham",
            "sausage"
        ]

        animal_product_keywords = [
            "milk",
            "cheese",
            "cream",
            "butter",
            "yogurt",
            "yoghurt",
            "paneer",
            "whey",
            "egg"
        ]

        filtered_foods = []

        for food in foods:

            name = food["food"].lower()

            if any(
                keyword in name
                for keyword in excluded_keywords
            ):
                continue

            if diet_preference == "Vegetarian":

                if any(
                    keyword in name
                    for keyword in non_vegetarian_keywords
                ):
                    continue

            elif diet_preference == "Vegan":

                if any(
                    keyword in name
                    for keyword in non_vegetarian_keywords
                ):
                    continue

                if any(
                    keyword in name
                    for keyword in animal_product_keywords
                ):
                    continue

            filtered_foods.append(food)

        # =========================================================
        # 11. MEAL KEYWORDS
        # =========================================================

        breakfast_keywords = [
            "oat",
            "oats",
            "cereal",
            "bread",
            "toast",
            "banana",
            "apple",
            "fruit",
            "berry",
            "berries",
            "almond",
            "peanut",
            "soy",
            "tofu",
            "yogurt",
            "yoghurt"
        ]

        lunch_keywords = [
            "rice",
            "lentil",
            "lentils",
            "bean",
            "beans",
            "chickpea",
            "pea",
            "peas",
            "vegetable",
            "tofu",
            "soy",
            "quinoa",
            "pasta"
        ]

        snack_keywords = [
            "apple",
            "banana",
            "orange",
            "fruit",
            "berry",
            "berries",
            "almond",
            "peanut",
            "nut",
            "seed",
            "yogurt",
            "yoghurt",
            "oat"
        ]

        dinner_keywords = [
            "rice",
            "lentil",
            "lentils",
            "bean",
            "beans",
            "chickpea",
            "pea",
            "peas",
            "vegetable",
            "tofu",
            "soy",
            "quinoa",
            "pasta"
        ]

        # =========================================================
        # 12. BUILD MEAL POOLS
        # =========================================================

        def keyword_pool(keywords):

            result = []

            for food in filtered_foods:

                name = food["food"].lower()

                if any(
                    keyword in name
                    for keyword in keywords
                ):
                    result.append(food)

            return result

        breakfast_pool = keyword_pool(breakfast_keywords)
        lunch_pool = keyword_pool(lunch_keywords)
        snack_pool = keyword_pool(snack_keywords)
        dinner_pool = keyword_pool(dinner_keywords)

        if len(breakfast_pool) < 5:
            breakfast_pool = filtered_foods

        if len(lunch_pool) < 5:
            lunch_pool = filtered_foods

        if len(snack_pool) < 5:
            snack_pool = filtered_foods

        if len(dinner_pool) < 5:
            dinner_pool = filtered_foods

        # =========================================================
        # 13. SMART FOOD COMBINATION SELECTION
        # =========================================================

        used_foods = set()

        def select_food_combination(
            pool,
            target_kcal,
            target_protein,
            min_items=2,
            max_items=3
        ):

            if not pool:
                return []

            # Remove duplicate food names
            unique = []
            seen = set()

            for food in pool:

                key = food["food"].strip().lower()

                if key in seen:
                    continue

                seen.add(key)
                unique.append(food)

            # Keep a manageable candidate set.
            # Candidates are chosen around the calorie target
            # but NOT ranked by protein alone.
            unique.sort(
                key=lambda food: abs(
                    food["calories"]
                    - (target_kcal / max_items)
                )
            )

            candidates = unique[:80]

            available = [
                food for food in candidates
                if food["food"] not in used_foods
            ]

            if len(available) < min_items:
                available = candidates

            best_combo = []
            best_score = float("inf")

            # -----------------------------------------------------
            # Score function
            # -----------------------------------------------------
            #
            # Calorie error is important.
            # Protein error is also important.
            # Large protein excess gets penalized.
            #

            def score_combination(combo):

                total_kcal = sum(
                    item["calories"]
                    for item in combo
                )

                total_protein = sum(
                    item["protein"]
                    for item in combo
                )

                calorie_error = abs(
                    total_kcal - target_kcal
                )

                protein_error = abs(
                    total_protein - target_protein
                )

                protein_excess = max(
                    0,
                    total_protein - (target_protein * 1.15)
                )

                # Strongly penalize excessive protein.
                score = (
                    calorie_error * 1.0
                    + protein_error * 2.0
                    + protein_excess * 3.0
                )

                return score

            # -----------------------------------------------------
            # 1 food
            # -----------------------------------------------------

            for food in available:

                combo = [food]

                if min_items <= 1:

                    current_score = score_combination(
                        combo
                    )

                    if current_score < best_score:

                        best_score = current_score
                        best_combo = combo

            # -----------------------------------------------------
            # 2 foods
            # -----------------------------------------------------

            for i in range(len(available)):

                food1 = available[i]

                for j in range(i + 1, len(available)):

                    food2 = available[j]

                    combo = [
                        food1,
                        food2
                    ]

                    current_score = score_combination(
                        combo
                    )

                    if current_score < best_score:

                        best_score = current_score
                        best_combo = combo

            # -----------------------------------------------------
            # 3 foods
            # -----------------------------------------------------

            if max_items >= 3:

                for i in range(len(available)):

                    food1 = available[i]

                    for j in range(
                        i + 1,
                        len(available)
                    ):

                        food2 = available[j]

                        # Quick upper bound
                        partial_kcal = (
                            food1["calories"]
                            + food2["calories"]
                        )

                        if partial_kcal > target_kcal * 1.25:
                            continue

                        for k in range(
                            j + 1,
                            len(available)
                        ):

                            food3 = available[k]

                            combo = [
                                food1,
                                food2,
                                food3
                            ]

                            current_score = score_combination(
                                combo
                            )

                            if current_score < best_score:

                                best_score = current_score
                                best_combo = combo

            # -----------------------------------------------------
            # Fallback
            # -----------------------------------------------------

            if not best_combo:

                available.sort(
                    key=lambda food: abs(
                        food["calories"]
                        - target_kcal
                    )
                )

                best_combo = available[:min_items]

            # Register selected foods
            for food in best_combo:

                used_foods.add(
                    food["food"]
                )

            return best_combo

        # =========================================================
        # 14. GENERATE BREAKFAST
        # =========================================================

        breakfast = select_food_combination(
            breakfast_pool,
            meal_targets["breakfast"]["calories"],
            meal_targets["breakfast"]["protein"],
            2,
            3
        )

        # =========================================================
        # 15. GENERATE LUNCH
        # =========================================================

        lunch = select_food_combination(
            lunch_pool,
            meal_targets["lunch"]["calories"],
            meal_targets["lunch"]["protein"],
            2,
            3
        )

        # =========================================================
        # 16. GENERATE SNACK
        # =========================================================

        snack = select_food_combination(
            snack_pool,
            meal_targets["snack"]["calories"],
            meal_targets["snack"]["protein"],
            1,
            2
        )

        # =========================================================
        # 17. GENERATE DINNER
        # =========================================================

        dinner = select_food_combination(
            dinner_pool,
            meal_targets["dinner"]["calories"],
            meal_targets["dinner"]["protein"],
            2,
            3
        )

        # =========================================================
        # 18. CALCULATE GENERATED TOTALS
        # =========================================================

        all_meals = (
            breakfast
            + lunch
            + snack
            + dinner
        )

        total_recommended_calories = round(
            sum(
                food["calories"]
                for food in all_meals
            )
        )

        total_recommended_protein = round(
            sum(
                food["protein"]
                for food in all_meals
            ),
            1
        )

        # =========================================================
        # 19. AI NUTRITION ADVICE
        # =========================================================

        if goal == "Weight Loss":

            advice = [
                "Maintain a moderate calorie deficit.",
                "Prioritize balanced protein intake to support muscle retention.",
                "Choose vegetables, fruits and high-fiber foods.",
                "Limit sugary drinks and highly processed foods.",
                "Drink enough water throughout the day."
            ]

        elif goal == "Weight Gain":

            advice = [
                "Increase calorie intake gradually using nutritious foods.",
                "Include protein-rich foods in every meal.",
                "Add healthy fats such as nuts and seeds.",
                "Maintain consistent meal timing.",
                "Stay hydrated throughout the day."
            ]

        else:

            advice = [
                "Maintain a balanced calorie intake.",
                "Keep protein intake consistent.",
                "Include a variety of fruits and vegetables.",
                "Stay physically active.",
                "Maintain regular meal timing."
            ]

        # =========================================================
        # 20. DEBUG OUTPUT
        # =========================================================

        def meal_kcal(meal):
            return round(
                sum(
                    item["calories"]
                    for item in meal
                )
            )

        def meal_protein(meal):
            return round(
                sum(
                    item["protein"]
                    for item in meal
                ),
                1
            )

        print("\n========================================")
        print("NUTRITION RECOMMENDATION")
        print("========================================")
        print("USER:", user_id)
        print("GOAL:", goal)
        print("DIET:", diet_preference)
        print("DAILY CALORIE TARGET:", calories)
        print("DAILY PROTEIN TARGET:", protein)

        print(
            "BREAKFAST:",
            meal_kcal(breakfast),
            "kcal /",
            meal_protein(breakfast),
            "g protein"
        )

        print(
            "LUNCH:",
            meal_kcal(lunch),
            "kcal /",
            meal_protein(lunch),
            "g protein"
        )

        print(
            "SNACK:",
            meal_kcal(snack),
            "kcal /",
            meal_protein(snack),
            "g protein"
        )

        print(
            "DINNER:",
            meal_kcal(dinner),
            "kcal /",
            meal_protein(dinner),
            "g protein"
        )

        print(
            "TOTAL:",
            total_recommended_calories,
            "kcal /",
            total_recommended_protein,
            "g protein"
        )

        print(
            "CALORIE DIFFERENCE:",
            total_recommended_calories - calories
        )

        print(
            "PROTEIN DIFFERENCE:",
            round(
                total_recommended_protein - protein,
                1
            )
        )

        print("========================================\n")

        # =========================================================
        # 21. RENDER
        # =========================================================

        return render_template(
            "nutrition.html",
            calories=calories,
            protein=protein,
            carbs=carbs,
            fat=fat,
            fiber=fiber,
            water=water,
            bmi=bmi,
            goal=goal,
            diet=diet_preference,
            breakfast=breakfast,
            lunch=lunch,
            snack=snack,
            dinner=dinner,
            advice=advice
        )

    except Exception as e:

        print("NUTRITION ERROR:", repr(e))

        conn.rollback()

        flash(
            "Unable to generate nutrition recommendations.",
            "danger"
        )

        return redirect(url_for("dashboard"))

    finally:

        cur.close()
        conn.close()

@app.route('/food')
@login_required
def food():

    user_id = session["user_id"]
    today = date.today()

    conn = get_connection()
    cur = conn.cursor()

    try:

        # =========================================================
        # 1. GET LATEST HEALTH ASSESSMENT
        # =========================================================

        cur.execute("""
            SELECT
                age,
                gender,
                height,
                weight,
                bmi,
                goal,
                activity_level,
                diet_preference
            FROM health_assessment
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (user_id,))

        assessment = cur.fetchone()

        if not assessment:

            flash(
                "Please complete your health assessment first.",
                "warning"
            )

            return redirect(url_for("assessment"))


        age = assessment[0]
        gender = assessment[1]
        height = float(assessment[2] or 0)
        weight = float(assessment[3] or 0)
        bmi = float(assessment[4] or 0)

        goal = assessment[5] or "Weight Maintenance"

        activity_level = (
            assessment[6]
            or "Moderately Active"
        )

        diet = assessment[7] or "Vegetarian"


        # =========================================================
        # 2. CALCULATE DAILY CALORIE TARGET
        # =========================================================

        if str(gender).lower() == "male":

            bmr = (
                10 * weight
                + 6.25 * height
                - 5 * age
                + 5
            )

        else:

            bmr = (
                10 * weight
                + 6.25 * height
                - 5 * age
                - 161
            )


        activity_factors = {

            "Sedentary": 1.20,

            "Lightly Active": 1.375,

            "Moderately Active": 1.55,

            "Very Active": 1.725,

            "Extra Active": 1.90

        }


        activity_factor = activity_factors.get(
            activity_level,
            1.55
        )


        maintenance_calories = (
            bmr * activity_factor
        )


        # =========================================================
        # 3. GOAL CALORIE ADJUSTMENT
        # =========================================================

        goal_lower = str(goal).lower()


        if "loss" in goal_lower:

            calories_target = (
                maintenance_calories - 500
            )

        elif "gain" in goal_lower:

            calories_target = (
                maintenance_calories + 300
            )

        else:

            calories_target = (
                maintenance_calories
            )


        # Safe calorie range

        calories_target = max(
            1200,
            min(calories_target, 4000)
        )

        calories_target = round(
            calories_target
        )


        # =========================================================
        # 4. PROTEIN TARGET
        # =========================================================

        if "loss" in goal_lower:

            protein_target = weight * 1.5

        elif "gain" in goal_lower:

            protein_target = weight * 1.6

        else:

            protein_target = weight * 1.2


        protein_target = round(
            protein_target
        )


        # =========================================================
        # 5. GET TODAY'S SAVED MEAL PLAN
        # =========================================================
        #
        # IMPORTANT:
        #
        # Food Recommendation does NOT generate another meal plan.
        #
        # It reads the exact plan generated by Weekly Planner.
        #
        # Therefore both pages remain synchronized.
        #


        cur.execute("""
            SELECT
                plan_id,
                plan_date,
                meal_type,
                food_name,
                serving_grams,
                calories,
                protein,
                carbs,
                fat
            FROM user_meal_plan
            WHERE user_id = %s
              AND plan_date = %s
            ORDER BY
                CASE
                    WHEN LOWER(meal_type) = 'breakfast'
                        THEN 1

                    WHEN LOWER(meal_type) = 'lunch'
                        THEN 2

                    WHEN LOWER(meal_type) IN
                        ('snack', 'evening snack')
                        THEN 3

                    WHEN LOWER(meal_type) = 'dinner'
                        THEN 4

                    ELSE 5
                END,
                plan_id
        """, (user_id, today))


        rows = cur.fetchall()


        # =========================================================
        # 6. IF TODAY'S PLAN DOES NOT EXIST
        # =========================================================

        if not rows:

            flash(
                "Today's meal plan has not been generated yet. "
                "Please open Weekly Planner first.",
                "warning"
            )

            return redirect(url_for("planner"))


        # =========================================================
        # 7. CONVERT DATABASE ROWS
        # =========================================================

        meal_plan = []


        for row in rows:

            raw_meal_type = str(
                row[2] or ""
            ).strip()


            if raw_meal_type.lower() in [
                "snack",
                "evening snack"
            ]:

                display_meal = "Evening Snack"

            else:

                display_meal = (
                    raw_meal_type.title()
                )


            meal = {

                "plan_id": row[0],

                "plan_date": row[1],

                "meal_type": display_meal,

                "food": row[3],

                "serving_grams": round(
                    float(row[4] or 0),
                    1
                ),

                "calories": round(
                    float(row[5] or 0),
                    1
                ),

                "protein": round(
                    float(row[6] or 0),
                    1
                ),

                "carbs": round(
                    float(row[7] or 0),
                    1
                ),

                "fat": round(
                    float(row[8] or 0),
                    1
                ),

                # Will be calculated below
                "preference": 0

            }


            meal_plan.append(
                meal
            )


        # =========================================================
        # 8. AI PREFERENCE SCORE
        # =========================================================

        def calculate_preference_score(food):

            score = 50


            food_calories = float(
                food.get("calories", 0) or 0
            )

            food_protein = float(
                food.get("protein", 0) or 0
            )

            food_carbs = float(
                food.get("carbs", 0) or 0
            )

            food_fat = float(
                food.get("fat", 0) or 0
            )


            # -----------------------------------------------------
            # PROTEIN
            # -----------------------------------------------------

            if food_protein >= 15:

                score += 20

            elif food_protein >= 10:

                score += 15

            elif food_protein >= 7:

                score += 10

            elif food_protein >= 4:

                score += 5


            # -----------------------------------------------------
            # WEIGHT LOSS
            # -----------------------------------------------------

            if "loss" in goal_lower:

                if food_calories <= 150:

                    score += 15

                elif food_calories <= 200:

                    score += 12

                elif food_calories <= 300:

                    score += 8

                elif food_calories <= 400:

                    score += 3


                if food_fat <= 5:

                    score += 8

                elif food_fat <= 10:

                    score += 5

                elif food_fat <= 15:

                    score += 2


            # -----------------------------------------------------
            # WEIGHT GAIN
            # -----------------------------------------------------

            elif "gain" in goal_lower:

                if food_calories >= 300:

                    score += 15

                elif food_calories >= 200:

                    score += 10

                elif food_calories >= 150:

                    score += 5


                if food_protein >= 10:

                    score += 10


            # -----------------------------------------------------
            # WEIGHT MAINTENANCE
            # -----------------------------------------------------

            else:

                if (
                    100 <= food_calories <= 300
                ):

                    score += 10

                elif (
                    300 < food_calories <= 400
                ):

                    score += 5


                if food_protein >= 8:

                    score += 8


            # -----------------------------------------------------
            # CARBOHYDRATE BALANCE
            # -----------------------------------------------------

            if 10 <= food_carbs <= 40:

                score += 5


            # -----------------------------------------------------
            # FINAL SCORE
            # -----------------------------------------------------

            score = max(
                0,
                min(score, 100)
            )


            return int(score)


        # =========================================================
        # 9. APPLY AI SCORE TO EVERY FOOD
        # =========================================================

        for item in meal_plan:

            item["preference"] = (
                calculate_preference_score(
                    item
                )
            )


        # =========================================================
        # 10. GROUP FOODS BY MEAL
        # =========================================================

        breakfast = [

            item for item in meal_plan

            if item["meal_type"].lower()
            == "breakfast"

        ]


        lunch = [

            item for item in meal_plan

            if item["meal_type"].lower()
            == "lunch"

        ]


        snack = [

            item for item in meal_plan

            if item["meal_type"].lower()
            == "evening snack"

        ]


        dinner = [

            item for item in meal_plan

            if item["meal_type"].lower()
            == "dinner"

        ]


        # =========================================================
        # 11. SELECT FIRST FOOD AS PREFERRED FOOD
        # =========================================================

        breakfast_best = (
            breakfast[0]
            if breakfast
            else None
        )


        lunch_best = (
            lunch[0]
            if lunch
            else None
        )


        snack_best = (
            snack[0]
            if snack
            else None
        )


        dinner_best = (
            dinner[0]
            if dinner
            else None
        )


        # =========================================================
        # 12. OTHER FOODS
        # =========================================================

        breakfast_other = breakfast[1:]

        lunch_other = lunch[1:]

        snack_other = snack[1:]

        dinner_other = dinner[1:]


        # =========================================================
        # 13. CHECK SNACK / DINNER DUPLICATES
        # =========================================================

        meal_duplicate = False

        alternative_dinner = None


        if snack and dinner:

            snack_names = {

                str(item["food"])
                .strip()
                .lower()

                for item in snack

            }


            dinner_names = {

                str(item["food"])
                .strip()
                .lower()

                for item in dinner

            }


            duplicate_names = (
                snack_names
                .intersection(
                    dinner_names
                )
            )


            if duplicate_names:

                meal_duplicate = True


                # Find another dinner food
                # that isn't already in snack

                for dinner_food in dinner:

                    dinner_name = (
                        str(
                            dinner_food["food"]
                        )
                        .strip()
                        .lower()
                    )


                    if dinner_name not in snack_names:

                        alternative_dinner = (
                            dinner_food
                        )

                        break


        # =========================================================
        # 14. ACTUAL MEAL PLAN TOTALS
        # =========================================================

        total_calories = round(
            sum(
                item["calories"]
                for item in meal_plan
            ),
            1
        )


        total_protein = round(
            sum(
                item["protein"]
                for item in meal_plan
            ),
            1
        )


        total_carbs = round(
            sum(
                item["carbs"]
                for item in meal_plan
            ),
            1
        )


        total_fat = round(
            sum(
                item["fat"]
                for item in meal_plan
            ),
            1
        )


        # =========================================================
        # 15. RENDER FOOD PAGE
        # =========================================================

        return render_template(

            "food.html",

            # -----------------------------------------------------
            # USER PROFILE
            # -----------------------------------------------------

            goal=goal,

            diet=diet,

            bmi=round(
                bmi,
                2
            ),


            # -----------------------------------------------------
            # TARGETS
            # -----------------------------------------------------

            calories=calories_target,

            protein=protein_target,


            # -----------------------------------------------------
            # COMPLETE SAVED MEAL PLAN
            # -----------------------------------------------------

            foods=meal_plan,


            # -----------------------------------------------------
            # BREAKFAST
            # -----------------------------------------------------

            breakfast=breakfast,

            breakfast_best=(
                breakfast_best
            ),

            breakfast_other=(
                breakfast_other
            ),


            # -----------------------------------------------------
            # LUNCH
            # -----------------------------------------------------

            lunch=lunch,

            lunch_best=(
                lunch_best
            ),

            lunch_other=(
                lunch_other
            ),


            # -----------------------------------------------------
            # EVENING SNACK
            # -----------------------------------------------------

            snack=snack,

            snack_best=(
                snack_best
            ),

            snack_other=(
                snack_other
            ),


            # -----------------------------------------------------
            # DINNER
            # -----------------------------------------------------

            dinner=dinner,

            dinner_best=(
                dinner_best
            ),

            dinner_other=(
                dinner_other
            ),


            # -----------------------------------------------------
            # DUPLICATE DETECTION
            # -----------------------------------------------------

            meal_duplicate=(
                meal_duplicate
            ),

            alternative_dinner=(
                alternative_dinner
            ),


            # -----------------------------------------------------
            # ACTUAL TOTALS
            # -----------------------------------------------------

            total_calories=(
                total_calories
            ),

            total_protein=(
                total_protein
            ),

            total_carbs=(
                total_carbs
            ),

            total_fat=(
                total_fat
            )

        )


    # =============================================================
    # ERROR HANDLING
    # =============================================================

    except Exception as e:

        print(
            "FOOD ROUTE ERROR:",
            str(e)
        )

        flash(
            "Unable to load today's food recommendations.",
            "danger"
        )

        return redirect(
            url_for("dashboard")
        )


    # =============================================================
    # CLOSE DATABASE
    # =============================================================

    finally:

        cur.close()

        conn.close()
@app.route('/meal-plan')
@login_required
@subscription_required("Personalized meal plan")
def meal_plan():

    user_id = session["user_id"]
    today = date.today()

    # =========================================================
    # 1. GET LATEST HEALTH ASSESSMENT
    # =========================================================

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            age,
            gender,
            height,
            weight,
            bmi,
            goal,
            activity_level,
            diet_preference
        FROM health_assessment
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,))

    assessment = cur.fetchone()

    cur.close()
    conn.close()

    if not assessment:

        flash(
            "Please complete your Health Assessment first.",
            "warning"
        )

        return redirect(url_for("assessment"))

    (
        age,
        gender,
        height,
        weight,
        bmi,
        goal,
        activity_level,
        diet_preference
    ) = assessment


    # =========================================================
    # 2. BMR CALCULATION
    # =========================================================

    if gender and gender.lower() == "male":

        bmr = (
            (10 * float(weight))
            + (6.25 * float(height))
            - (5 * int(age))
            + 5
        )

    else:

        bmr = (
            (10 * float(weight))
            + (6.25 * float(height))
            - (5 * int(age))
            - 161
        )


    # =========================================================
    # 3. ACTIVITY FACTOR
    # =========================================================

    activity_factor = {

        "Sedentary": 1.2,
        "Lightly Active": 1.375,
        "Moderately Active": 1.55,
        "Very Active": 1.725,
        "Extra Active": 1.9

    }

    calories = round(
        bmr *
        activity_factor.get(
            activity_level,
            1.2
        )
    )


    # =========================================================
    # 4. GOAL ADJUSTMENT
    # =========================================================

    if goal == "Weight Loss":

        calories -= 500

    elif goal == "Weight Gain":

        calories += 500


    # Prevent unrealistic low calorie target
    calories = max(
        calories,
        1200
    )


    # =========================================================
    # 5. PROTEIN TARGET
    # =========================================================

    protein_target = round(
        float(weight) * 1.5
    )


    # =========================================================
    # 6. CHECK WHETHER TODAY'S PLAN ALREADY EXISTS
    # =========================================================

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            plan_id,
            meal_type,
            food_name,
            serving_grams,
            calories,
            protein,
            carbs,
            fat
        FROM user_meal_plan
        WHERE user_id = %s
          AND plan_date = %s
        ORDER BY plan_id
    """, (
        user_id,
        today
    ))

    saved_rows = cur.fetchall()

    cur.close()
    conn.close()


    # =========================================================
    # 7. IF PLAN ALREADY EXISTS → LOAD IT
    # =========================================================

    if saved_rows:

        meal_plan = {

            "Breakfast": [],

            "Lunch": [],

            "Evening Snack": [],

            "Dinner": []

        }


        for row in saved_rows:

            (
                plan_id,
                meal_type,
                food_name,
                serving_grams,
                food_calories,
                food_protein,
                food_carbs,
                food_fat
            ) = row


            # Protect against unexpected meal names
            if meal_type not in meal_plan:
                meal_plan[meal_type] = []


            meal_plan[meal_type].append({

                "name": food_name,

                "serving_grams": float(
                    serving_grams
                ) if serving_grams is not None else 100,

                "calories": float(
                    food_calories
                ) if food_calories is not None else 0,

                "protein": float(
                    food_protein
                ) if food_protein is not None else 0,

                "carbs": float(
                    food_carbs
                ) if food_carbs is not None else 0,

                "fat": float(
                    food_fat
                ) if food_fat is not None else 0

            })


    # =========================================================
    # 8. OTHERWISE → GENERATE TODAY'S PLAN
    # =========================================================

    else:

        # -----------------------------------------------------
        # Meal calorie allocation
        # -----------------------------------------------------

        breakfast_target = calories * 0.25
        lunch_target = calories * 0.35
        snack_target = calories * 0.10
        dinner_target = calories * 0.30


        # -----------------------------------------------------
        # Get nutrition data
        # -----------------------------------------------------

        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT
                food,
                caloric_value,
                protein,
                carbohydrates,
                fat
            FROM nutrition_data
            WHERE caloric_value > 0
              AND protein >= 0
              AND carbohydrates >= 0
              AND fat >= 0
            LIMIT 3000
        """)

        rows = cur.fetchall()

        cur.close()
        conn.close()


        # -----------------------------------------------------
        # Convert database records
        # -----------------------------------------------------

        foods = []

        for row in rows:

            try:

                foods.append({

                    "name": str(
                        row[0]
                    ).strip(),

                    "calories": float(
                        row[1]
                    ),

                    "protein": float(
                        row[2]
                    ),

                    "carbs": float(
                        row[3]
                    ),

                    "fat": float(
                        row[4]
                    )

                })

            except (
                TypeError,
                ValueError
            ):

                continue


        # -----------------------------------------------------
        # Remove unsuitable foods
        # -----------------------------------------------------

        exclude_keywords = [

            "cake",
            "pie",
            "cookie",
            "cookies",
            "candy",
            "chocolate",
            "donut",
            "doughnut",
            "ice cream",
            "icecream",
            "pastry",
            "brownie",
            "soda",
            "soft drink",
            "syrup",
            "sugar",
            "sweetened",
            "frosting",
            "dessert",
            "chips",
            "crisps"

        ]


        filtered_foods = []

        for food in foods:

            name = food["name"].lower()


            if any(
                word in name
                for word in exclude_keywords
            ):
                continue


            filtered_foods.append(
                food
            )


        # -----------------------------------------------------
        # Diet preference filtering
        # -----------------------------------------------------

        non_vegetarian = [

            "chicken",
            "beef",
            "pork",
            "turkey",
            "lamb",
            "mutton",
            "duck",
            "goose",
            "fish",
            "salmon",
            "tuna",
            "sardine",
            "anchovy",
            "shrimp",
            "prawn",
            "crab",
            "lobster",
            "seafood",
            "meat"

        ]


        animal_products = [

            "milk",
            "cheese",
            "cream",
            "butter",
            "yogurt",
            "yoghurt",
            "paneer",
            "whey",
            "egg"

        ]


        diet_filtered = []


        for food in filtered_foods:

            name = food["name"].lower()


            if diet_preference == "Vegetarian":

                if any(
                    word in name
                    for word in non_vegetarian
                ):
                    continue


            elif diet_preference == "Vegan":

                if any(
                    word in name
                    for word in non_vegetarian
                ):
                    continue


                if any(
                    word in name
                    for word in animal_products
                ):
                    continue


            diet_filtered.append(
                food
            )


        # -----------------------------------------------------
        # Meal keywords
        # -----------------------------------------------------

        breakfast_keywords = [

            "oat",
            "cereal",
            "bread",
            "toast",
            "banana",
            "apple",
            "fruit",
            "berry",
            "berries",
            "yogurt",
            "yoghurt",
            "milk",
            "almond",
            "peanut",
            "soy",
            "tofu"

        ]


        lunch_keywords = [

            "rice",
            "lentil",
            "lentils",
            "bean",
            "beans",
            "pea",
            "peas",
            "chickpea",
            "vegetable",
            "tofu",
            "soy"

        ]


        snack_keywords = [

            "apple",
            "banana",
            "orange",
            "fruit",
            "berry",
            "berries",
            "almond",
            "peanut",
            "nut",
            "seed",
            "yogurt",
            "yoghurt"

        ]


        dinner_keywords = [

            "lentil",
            "lentils",
            "bean",
            "beans",
            "pea",
            "peas",
            "vegetable",
            "tofu",
            "soy",
            "rice"

        ]


        # -----------------------------------------------------
        # Keyword matching
        # -----------------------------------------------------

        def matches_keywords(
            food,
            keywords
        ):

            name = food["name"].lower()

            return any(
                keyword in name
                for keyword in keywords
            )


        breakfast_foods = [

            food

            for food in diet_filtered

            if matches_keywords(
                food,
                breakfast_keywords
            )

        ]


        lunch_foods = [

            food

            for food in diet_filtered

            if matches_keywords(
                food,
                lunch_keywords
            )

        ]


        snack_foods = [

            food

            for food in diet_filtered

            if matches_keywords(
                food,
                snack_keywords
            )

        ]


        dinner_foods = [

            food

            for food in diet_filtered

            if matches_keywords(
                food,
                dinner_keywords
            )

        ]


        # -----------------------------------------------------
        # Calculate serving size
        # -----------------------------------------------------

        def calculate_serving(
            food,
            target_calories
        ):

            original_calories = float(
                food["calories"]
            )


            if original_calories <= 0:

                grams = 100

            else:

                grams = (
                    target_calories /
                    original_calories
                ) * 100


            # Keep servings realistic
            grams = max(
                20,
                min(
                    grams,
                    200
                )
            )


            factor = grams / 100


            result = dict(food)


            result["serving_grams"] = round(
                grams,
                1
            )


            result["calories"] = round(
                food["calories"] *
                factor,
                1
            )


            result["protein"] = round(
                food["protein"] *
                factor,
                1
            )


            result["carbs"] = round(
                food["carbs"] *
                factor,
                1
            )


            result["fat"] = round(
                food["fat"] *
                factor,
                1
            )


            return result


        # -----------------------------------------------------
        # Select foods
        # -----------------------------------------------------

        def select_foods(
            food_list,
            target_calories,
            count
        ):

            if not food_list:

                food_list = diet_filtered


            available = list(
                food_list
            )


            random.shuffle(
                available
            )


            selected = []


            for food in available:

                selected.append(

                    calculate_serving(

                        food,

                        target_calories / count

                    )

                )


                if len(selected) >= count:

                    break


            return selected


        # -----------------------------------------------------
        # Generate meals
        # -----------------------------------------------------

        breakfast = select_foods(

            breakfast_foods,

            breakfast_target,

            3

        )


        lunch = select_foods(

            lunch_foods,

            lunch_target,

            3

        )


        snack = select_foods(

            snack_foods,

            snack_target,

            2

        )


        dinner = select_foods(

            dinner_foods,

            dinner_target,

            3

        )


        # -----------------------------------------------------
        # Fallback
        # -----------------------------------------------------

        if not breakfast:

            breakfast = select_foods(

                diet_filtered,

                breakfast_target,

                3

            )


        if not lunch:

            lunch = select_foods(

                diet_filtered,

                lunch_target,

                3

            )


        if not snack:

            snack = select_foods(

                diet_filtered,

                snack_target,

                2

            )


        if not dinner:

            dinner = select_foods(

                diet_filtered,

                dinner_target,

                3

            )


        # -----------------------------------------------------
        # Create meal plan
        # -----------------------------------------------------

        meal_plan = {

            "Breakfast": breakfast,

            "Lunch": lunch,

            "Evening Snack": snack,

            "Dinner": dinner

        }


        # =====================================================
        # SAVE TODAY'S PLAN
        # =====================================================

        conn = get_connection()
        cur = conn.cursor()


        for meal_type, foods_for_meal in meal_plan.items():

            for food in foods_for_meal:

                cur.execute("""
                    INSERT INTO user_meal_plan
                    (
                        user_id,
                        plan_date,
                        meal_type,
                        food_name,
                        serving_grams,
                        calories,
                        protein,
                        carbs,
                        fat
                    )
                    VALUES
                    (
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s
                    )
                """, (

                    user_id,

                    today,

                    meal_type,

                    food["name"],

                    food.get(
                        "serving_grams",
                        100
                    ),

                    food["calories"],

                    food["protein"],

                    food["carbs"],

                    food["fat"]

                ))


        conn.commit()

        cur.close()
        conn.close()


    # =========================================================
    # 9. CALCULATE DISPLAY TOTALS
    # =========================================================

    total_plan_calories = 0
    total_plan_protein = 0
    total_plan_carbs = 0
    total_plan_fat = 0


    for foods_for_meal in meal_plan.values():

        for food in foods_for_meal:

            total_plan_calories += float(
                food.get(
                    "calories",
                    0
                )
            )

            total_plan_protein += float(
                food.get(
                    "protein",
                    0
                )
            )

            total_plan_carbs += float(
                food.get(
                    "carbs",
                    0
                )
            )

            total_plan_fat += float(
                food.get(
                    "fat",
                    0
                )
            )


    total_plan_calories = round(
        total_plan_calories,
        1
    )

    total_plan_protein = round(
        total_plan_protein,
        1
    )

    total_plan_carbs = round(
        total_plan_carbs,
        1
    )

    total_plan_fat = round(
        total_plan_fat,
        1
    )


    # =========================================================
    # 10. RENDER
    # =========================================================

    return render_template(

        "meal_plan.html",

        goal=goal,

        diet=diet_preference,

        calories=calories,

        protein=protein_target,

        bmi=round(
            float(bmi),
            2
        ),

        meal_plan=meal_plan,

        total_plan_calories=total_plan_calories,

        total_plan_protein=total_plan_protein,

        total_plan_carbs=total_plan_carbs,

        total_plan_fat=total_plan_fat

    )
@app.route('/planner')
@login_required
@subscription_required("Personalized meal plan")
def planner():

    user_id = session["user_id"]

    today = date.today()
    week_end = today + timedelta(days=6)

    # =========================================================
    # 1. GET LATEST HEALTH ASSESSMENT
    # =========================================================

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            age,
            gender,
            height,
            weight,
            bmi,
            goal,
            activity_level,
            diet_preference
        FROM health_assessment
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,))

    assessment = cur.fetchone()

    cur.close()
    conn.close()

    if not assessment:

        flash(
            "Please complete your Health Assessment first.",
            "warning"
        )

        return redirect(url_for("assessment"))

    (
        age,
        gender,
        height,
        weight,
        bmi,
        goal,
        activity_level,
        diet_preference
    ) = assessment

    # =========================================================
    # 2. CALCULATE BMR
    # =========================================================

    if gender and gender.lower() == "male":

        bmr = (
            (10 * float(weight))
            + (6.25 * float(height))
            - (5 * int(age))
            + 5
        )

    else:

        bmr = (
            (10 * float(weight))
            + (6.25 * float(height))
            - (5 * int(age))
            - 161
        )

    # =========================================================
    # 3. ACTIVITY FACTOR
    # =========================================================

    activity_factor = {
        "Sedentary": 1.2,
        "Lightly Active": 1.375,
        "Moderately Active": 1.55,
        "Very Active": 1.725,
        "Extra Active": 1.9
    }

    daily_calories = round(
        bmr *
        activity_factor.get(
            activity_level,
            1.2
        )
    )

    # =========================================================
    # 4. GOAL ADJUSTMENT
    # =========================================================

    if goal == "Weight Loss":

        daily_calories -= 500

    elif goal == "Weight Gain":

        daily_calories += 500

    daily_calories = max(
        daily_calories,
        1200
    )

    # =========================================================
    # 5. PROTEIN TARGET
    # =========================================================

    protein_target = round(
        float(weight) * 1.5
    )

    # =========================================================
    # 6. CHECK EXISTING 7-DAY PLAN
    # =========================================================

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT COUNT(DISTINCT plan_date)
        FROM user_meal_plan
        WHERE user_id = %s
          AND plan_date BETWEEN %s AND %s
    """, (
        user_id,
        today,
        week_end
    ))

    existing_days = cur.fetchone()[0]

    cur.close()
    conn.close()

    print(
        f"PLANNER DEBUG: Existing days = {existing_days}/7"
    )

    # =========================================================
    # 7. GENERATE PLAN IF LESS THAN 7 DAYS EXIST
    # =========================================================

    if existing_days < 7:

        print(
            "PLANNER DEBUG: Generating complete 7-day plan..."
        )

        # -----------------------------------------------------
        # DELETE OLD / INCOMPLETE PLAN
        # -----------------------------------------------------

        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
            DELETE FROM user_meal_plan
            WHERE user_id = %s
              AND plan_date BETWEEN %s AND %s
        """, (
            user_id,
            today,
            week_end
        ))

        conn.commit()

        cur.close()
        conn.close()

        # =====================================================
        # 8. MEAL CALORIE ALLOCATION
        # =====================================================

        breakfast_target = daily_calories * 0.25
        lunch_target = daily_calories * 0.35
        snack_target = daily_calories * 0.10
        dinner_target = daily_calories * 0.30

        # =====================================================
        # 9. GET NUTRITION DATA
        # =====================================================

        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT
                food,
                caloric_value,
                protein,
                carbohydrates,
                fat
            FROM nutrition_data
            WHERE caloric_value > 0
              AND protein >= 0
              AND carbohydrates >= 0
              AND fat >= 0
            LIMIT 3000
        """)

        nutrition_rows = cur.fetchall()

        cur.close()
        conn.close()

        # =====================================================
        # 10. CONVERT DATABASE DATA
        # =====================================================

        foods = []

        for row in nutrition_rows:

            try:

                foods.append({

                    "name": str(
                        row[0]
                    ).strip(),

                    "calories": float(
                        row[1]
                    ),

                    "protein": float(
                        row[2]
                    ),

                    "carbs": float(
                        row[3]
                    ),

                    "fat": float(
                        row[4]
                    )

                })

            except (
                TypeError,
                ValueError
            ):

                continue

        # =====================================================
        # 11. REMOVE UNHEALTHY / DESSERT FOODS
        # =====================================================

        exclude_keywords = [

            "cake",
            "pie",
            "cookie",
            "cookies",
            "candy",
            "chocolate",
            "donut",
            "doughnut",
            "ice cream",
            "icecream",
            "pastry",
            "brownie",
            "soda",
            "soft drink",
            "syrup",
            "sugar",
            "sweetened",
            "frosting",
            "dessert",
            "chips",
            "crisps"

        ]

        filtered_foods = []

        for food in foods:

            name = food["name"].lower()

            if any(
                word in name
                for word in exclude_keywords
            ):
                continue

            filtered_foods.append(
                food
            )

        # =====================================================
        # 12. DIET FILTERING
        # =====================================================

        non_vegetarian = [

            "chicken",
            "beef",
            "pork",
            "turkey",
            "lamb",
            "mutton",
            "duck",
            "goose",
            "fish",
            "salmon",
            "tuna",
            "sardine",
            "anchovy",
            "shrimp",
            "prawn",
            "crab",
            "lobster",
            "seafood",
            "meat"

        ]

        animal_products = [

            "milk",
            "cheese",
            "cream",
            "butter",
            "yogurt",
            "yoghurt",
            "paneer",
            "whey",
            "egg"

        ]

        diet_filtered = []

        for food in filtered_foods:

            name = food["name"].lower()

            # -------------------------------------------------
            # VEGETARIAN
            # -------------------------------------------------

            if diet_preference == "Vegetarian":

                if any(
                    word in name
                    for word in non_vegetarian
                ):
                    continue

            # -------------------------------------------------
            # VEGAN
            # -------------------------------------------------

            elif diet_preference == "Vegan":

                if any(
                    word in name
                    for word in non_vegetarian
                ):
                    continue

                if any(
                    word in name
                    for word in animal_products
                ):
                    continue

            diet_filtered.append(
                food
            )

        # =====================================================
        # 13. MEAL KEYWORDS
        # =====================================================

        breakfast_keywords = [

            "oat",
            "cereal",
            "bread",
            "toast",
            "banana",
            "apple",
            "fruit",
            "berry",
            "berries",
            "yogurt",
            "yoghurt",
            "milk",
            "almond",
            "peanut",
            "soy",
            "tofu"

        ]

        lunch_keywords = [

            "rice",
            "lentil",
            "lentils",
            "bean",
            "beans",
            "pea",
            "peas",
            "chickpea",
            "vegetable",
            "tofu",
            "soy"

        ]

        snack_keywords = [

            "apple",
            "banana",
            "orange",
            "fruit",
            "berry",
            "berries",
            "almond",
            "peanut",
            "nut",
            "seed",
            "yogurt",
            "yoghurt"

        ]

        dinner_keywords = [

            "lentil",
            "lentils",
            "bean",
            "beans",
            "pea",
            "peas",
            "vegetable",
            "tofu",
            "soy",
            "rice"

        ]

        # =====================================================
        # 14. KEYWORD MATCHING
        # =====================================================

        def matches_keywords(
            food,
            keywords
        ):

            name = food["name"].lower()

            return any(
                keyword in name
                for keyword in keywords
            )

        # =====================================================
        # 15. CREATE MEAL FOOD LISTS
        # =====================================================

        breakfast_foods = [

            food
            for food in diet_filtered

            if matches_keywords(
                food,
                breakfast_keywords
            )

        ]

        lunch_foods = [

            food
            for food in diet_filtered

            if matches_keywords(
                food,
                lunch_keywords
            )

        ]

        snack_foods = [

            food
            for food in diet_filtered

            if matches_keywords(
                food,
                snack_keywords
            )

        ]

        dinner_foods = [

            food
            for food in diet_filtered

            if matches_keywords(
                food,
                dinner_keywords
            )

        ]

        # =====================================================
        # 16. FALLBACK
        # =====================================================

        if not breakfast_foods:
            breakfast_foods = diet_filtered

        if not lunch_foods:
            lunch_foods = diet_filtered

        if not snack_foods:
            snack_foods = diet_filtered

        if not dinner_foods:
            dinner_foods = diet_filtered

        # =====================================================
        # 17. SERVING SIZE CALCULATION
        # =====================================================

        def make_serving(
            food,
            target_calories
        ):

            original_calories = float(
                food["calories"]
            )

            if original_calories <= 0:

                grams = 100

            else:

                grams = (
                    target_calories /
                    original_calories
                ) * 100

            # Keep serving between 20g and 200g
            grams = max(
                20,
                min(
                    grams,
                    200
                )
            )

            factor = grams / 100

            return {

                "name": food["name"],

                "serving_grams": round(
                    grams,
                    1
                ),

                "calories": round(
                    food["calories"] * factor,
                    1
                ),

                "protein": round(
                    food["protein"] * factor,
                    1
                ),

                "carbs": round(
                    food["carbs"] * factor,
                    1
                ),

                "fat": round(
                    food["fat"] * factor,
                    1
                )

            }

        # =====================================================
        # 18. SELECT FOODS
        # =====================================================

        def select_foods(
            food_list,
            target_calories,
            count
        ):

            if not food_list:

                food_list = diet_filtered

            available = list(
                food_list
            )

            random.shuffle(
                available
            )

            selected = []

            for food in available:

                selected.append(
                    make_serving(
                        food,
                        target_calories / count
                    )
                )

                if len(selected) >= count:
                    break

            return selected

        # =====================================================
        # 19. SAVE COMPLETE 7-DAY PLAN
        # =====================================================

        conn = get_connection()
        cur = conn.cursor()

        try:

            for day_offset in range(7):

                plan_date = (
                    today +
                    timedelta(
                        days=day_offset
                    )
                )

                # ---------------------------------------------
                # BREAKFAST
                # ---------------------------------------------

                breakfast = select_foods(
                    breakfast_foods,
                    breakfast_target,
                    3
                )

                # ---------------------------------------------
                # LUNCH
                # ---------------------------------------------

                lunch = select_foods(
                    lunch_foods,
                    lunch_target,
                    3
                )

                # ---------------------------------------------
                # SNACK
                # ---------------------------------------------

                snack = select_foods(
                    snack_foods,
                    snack_target,
                    2
                )

                # ---------------------------------------------
                # DINNER
                # ---------------------------------------------

                dinner = select_foods(
                    dinner_foods,
                    dinner_target,
                    3
                )

                # ---------------------------------------------
                # DAY PLAN
                # ---------------------------------------------

                day_plan = {

                    "Breakfast": breakfast,

                    "Lunch": lunch,

                    "Evening Snack": snack,

                    "Dinner": dinner

                }

                # ---------------------------------------------
                # INSERT FOODS
                # ---------------------------------------------

                for meal_type, foods_for_meal in day_plan.items():

                    for food in foods_for_meal:

                        cur.execute("""
                            INSERT INTO user_meal_plan
                            (
                                user_id,
                                plan_date,
                                meal_type,
                                food_name,
                                serving_grams,
                                calories,
                                protein,
                                carbs,
                                fat
                            )
                            VALUES
                            (
                                %s,
                                %s,
                                %s,
                                %s,
                                %s,
                                %s,
                                %s,
                                %s,
                                %s
                            )
                        """, (

                            user_id,

                            plan_date,

                            meal_type,

                            food["name"],

                            food["serving_grams"],

                            food["calories"],

                            food["protein"],

                            food["carbs"],

                            food["fat"]

                        ))

            conn.commit()

            print(
                "PLANNER DEBUG: 7-day plan saved successfully."
            )

        except Exception as e:

            conn.rollback()

            print(
                "PLANNER ERROR:",
                e
            )

            raise

        finally:

            cur.close()
            conn.close()

    # =========================================================
    # 20. LOAD SAVED 7-DAY PLAN
    # =========================================================

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            plan_date,
            meal_type,
            food_name,
            serving_grams,
            calories,
            protein,
            carbs,
            fat
        FROM user_meal_plan
        WHERE user_id = %s
          AND plan_date BETWEEN %s AND %s
        ORDER BY plan_date, plan_id
    """, (
        user_id,
        today,
        week_end
    ))

    rows = cur.fetchall()

    cur.close()
    conn.close()

    # =========================================================
    # 21. BUILD ALL 7 DAYS FIRST
    # =========================================================

    weekly_plan = {}

    for day_offset in range(7):

        plan_date = (
            today +
            timedelta(
                days=day_offset
            )
        )

        date_key = plan_date.strftime(
            "%Y-%m-%d"
        )

        weekly_plan[date_key] = {

            "date": plan_date,

            "date_string": date_key,

            "day_name": plan_date.strftime(
                "%A"
            ),

            "day_number": plan_date.day,

            "month_name": plan_date.strftime(
                "%B"
            ),

            "meals": {

                "Breakfast": [],

                "Lunch": [],

                "Evening Snack": [],

                "Dinner": []

            }

        }

    # =========================================================
    # 22. PUT DATABASE MEALS INTO THE CORRECT DAY
    # =========================================================

    for row in rows:

        (
            plan_date,
            meal_type,
            food_name,
            serving_grams,
            food_calories,
            food_protein,
            food_carbs,
            food_fat
        ) = row

        date_key = plan_date.strftime(
            "%Y-%m-%d"
        )

        # Safety check
        if date_key not in weekly_plan:

            continue

        # Safety check for meal type
        if meal_type not in weekly_plan[
            date_key
        ]["meals"]:

            weekly_plan[
                date_key
            ]["meals"][meal_type] = []

        weekly_plan[
            date_key
        ]["meals"][meal_type].append({

            "name": str(
                food_name
            ),

            "serving_grams":
                float(serving_grams)
                if serving_grams is not None
                else 100,

            "calories":
                float(food_calories)
                if food_calories is not None
                else 0,

            "protein":
                float(food_protein)
                if food_protein is not None
                else 0,

            "carbs":
                float(food_carbs)
                if food_carbs is not None
                else 0,

            "fat":
                float(food_fat)
                if food_fat is not None
                else 0

        })

    # =========================================================
    # 23. DEBUG INFORMATION
    # =========================================================

    print(
        "PLANNER DEBUG: Total database rows =",
        len(rows)
    )

    print(
        "PLANNER DEBUG: Total days displayed =",
        len(weekly_plan)
    )

    print(
        "PLANNER DEBUG: Dates =",
        list(weekly_plan.keys())
    )

    # =========================================================
    # 24. RENDER PLANNER
    # =========================================================

    return render_template(
        "planner.html",

        weekly_plan=weekly_plan,

        goal=goal,

        diet=diet_preference,

        calories=daily_calories,

        protein=protein_target,

        bmi=round(
            float(bmi),
            2
        ),

        today_string=today.strftime(
            "%Y-%m-%d"
        )
    )

# ============================================================
# DAILY MEAL VERIFICATION
# ============================================================

@app.route('/progress')
@login_required
@subscription_required("Progress tracking")
def progress():

    user_id = session["user_id"]
    today = date.today()

    conn = get_connection()
    cur = conn.cursor()

    # =========================================================
    # 1. LATEST HEALTH ASSESSMENT
    # =========================================================

    cur.execute("""
        SELECT
            age,
            gender,
            height,
            weight,
            bmi,
            goal,
            activity_level,
            diet_preference
        FROM health_assessment
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,))

    health = cur.fetchone()

    if health:
        (
            age,
            gender,
            height,
            weight,
            bmi,
            goal,
            activity_level,
            diet
        ) = health

    else:
        age = 0
        gender = ""
        height = 0
        weight = 0
        bmi = 0
        goal = "Not Set"
        activity_level = ""
        diet = "Not Set"


    # =========================================================
    # 2. CURRENT / STARTING HEALTH VALUES
    # =========================================================

    cur.execute("""
        SELECT
            weight,
            bmi
        FROM health_assessment
        WHERE user_id = %s
        ORDER BY created_at ASC
        LIMIT 1
    """, (user_id,))

    starting_health = cur.fetchone()

    if starting_health:

        starting_weight = float(
            starting_health[0] or 0
        )

        starting_bmi = float(
            starting_health[1] or 0
        )

    else:

        starting_weight = float(
            weight or 0
        )

        starting_bmi = float(
            bmi or 0
        )


    current_weight = float(
        weight or 0
    )

    current_bmi = float(
        bmi or 0
    )


    weight_change = round(
        current_weight - starting_weight,
        2
    )

    bmi_change = round(
        current_bmi - starting_bmi,
        2
    )


    # =========================================================
    # 3. WEIGHT STATUS
    # =========================================================

    if goal and "loss" in str(goal).lower():

        if weight_change < 0:
            weight_status = "Moving toward your weight-loss goal."

        elif weight_change > 0:
            weight_status = "Weight has increased."

        else:
            weight_status = "Weight is currently stable."

    elif goal and "gain" in str(goal).lower():

        if weight_change > 0:
            weight_status = "Moving toward your weight-gain goal."

        elif weight_change < 0:
            weight_status = "Weight has decreased."

        else:
            weight_status = "Weight is currently stable."

    else:

        if abs(weight_change) < 0.5:
            weight_status = "Weight is stable."

        elif weight_change > 0:
            weight_status = "Weight has increased."

        else:
            weight_status = "Weight has decreased."


    # =========================================================
    # 4. DAILY CALORIE / PROTEIN TARGET
    # =========================================================

    daily_calories = 0
    protein_target = 0

    cur.execute("""
        SELECT
            calories,
            protein
        FROM user_meal_plan
        WHERE user_id = %s
          AND plan_date = %s
    """, (
        user_id,
        today
    ))

    today_meals = cur.fetchall()


    if today_meals:

        daily_calories = round(
            sum(
                float(row[0] or 0)
                for row in today_meals
            )
        )

        protein_target = round(
            sum(
                float(row[1] or 0)
                for row in today_meals
            ),
            1
        )


    # =========================================================
    # 5. FALLBACK TARGET FROM PREVIOUS PLAN
    # =========================================================

    if daily_calories == 0:

        cur.execute("""
            SELECT
                calories,
                protein
            FROM user_meal_plan
            WHERE user_id = %s
            ORDER BY plan_date DESC, plan_id DESC
            LIMIT 1
        """, (user_id,))

        previous_meal = cur.fetchone()

        if previous_meal:

            daily_calories = round(
                float(previous_meal[0] or 0)
            )

            protein_target = round(
                float(previous_meal[1] or 0),
                1
            )


    # =========================================================
    # 6. TODAY'S MEAL PLAN EXISTS?
    # =========================================================

    cur.execute("""
        SELECT COUNT(*)
        FROM user_meal_plan
        WHERE user_id = %s
          AND plan_date = %s
    """, (
        user_id,
        today
    ))

    today_plan_count = cur.fetchone()[0]

    today_plan_available = (
        today_plan_count > 0
    )


    # =========================================================
    # 7. TODAY'S VERIFICATION
    # =========================================================

    cur.execute("""
        SELECT
            total_questions,
            correct_answers,
            adherence_score
        FROM meal_verification
        WHERE user_id = %s
          AND verification_date = %s
        LIMIT 1
    """, (
        user_id,
        today
    ))

    today_verification = cur.fetchone()


    # =========================================================
    # 8. IMPORTANT:
    # TODAY IS PENDING IF:
    #
    # - today's plan exists
    # - today's verification does NOT exist
    # =========================================================

    today_verification_pending = (
        today_plan_available
        and today_verification is None
    )


    # =========================================================
    # 9. DAYS TRACKED
    # =========================================================

    cur.execute("""
        SELECT COUNT(*)
        FROM meal_verification
        WHERE user_id = %s
    """, (user_id,))

    days_tracked = cur.fetchone()[0] or 0


    # =========================================================
    # 10. AVERAGE ADHERENCE
    # =========================================================

    cur.execute("""
        SELECT
            COALESCE(AVG(adherence_score), 0)
        FROM meal_verification
        WHERE user_id = %s
    """, (user_id,))

    average_adherence = float(
        cur.fetchone()[0] or 0
    )

    average_adherence = round(
        average_adherence,
        2
    )


    # =========================================================
    # 11. BEST ADHERENCE
    # =========================================================

    cur.execute("""
        SELECT
            COALESCE(MAX(adherence_score), 0)
        FROM meal_verification
        WHERE user_id = %s
    """, (user_id,))

    best_adherence = float(
        cur.fetchone()[0] or 0
    )

    best_adherence = round(
        best_adherence,
        2
    )


    # =========================================================
    # 12. VERIFICATION HISTORY
    # =========================================================

    cur.execute("""
        SELECT
            verification_date,
            adherence_score
        FROM meal_verification
        WHERE user_id = %s
        ORDER BY verification_date ASC
    """, (user_id,))

    verification_rows = cur.fetchall()

    verification_history = []

    for row in verification_rows:

        verification_history.append({

            "date": row[0].strftime("%d %b"),

            "score": float(
                row[1] or 0
            )

        })


    # =========================================================
    # 13. HEALTH HISTORY
    # =========================================================

    cur.execute("""
        SELECT
            created_at,
            weight,
            bmi
        FROM health_assessment
        WHERE user_id = %s
        ORDER BY created_at ASC
    """, (user_id,))

    health_rows = cur.fetchall()

    health_history = []

    for row in health_rows:

        health_history.append({

            "date": row[0].strftime("%d %b"),

            "weight": float(
                row[1] or 0
            ),

            "bmi": float(
                row[2] or 0
            )

        })


    # =========================================================
    # 14. CALORIE HISTORY
    # =========================================================

    cur.execute("""
        SELECT
            plan_date,
            SUM(calories)
        FROM user_meal_plan
        WHERE user_id = %s
        GROUP BY plan_date
        ORDER BY plan_date ASC
    """, (user_id,))

    calorie_rows = cur.fetchall()

    calorie_history = []

    for row in calorie_rows:

        calorie_history.append({

            "date": row[0].strftime("%d %b"),

            "calories": round(
                float(row[1] or 0)
            ),

            "target": daily_calories

        })


    # =========================================================
    # 15. AVERAGE PLANNED CALORIES
    # =========================================================

    cur.execute("""
        SELECT
            COALESCE(
                AVG(day_total),
                0
            )
        FROM (
            SELECT
                plan_date,
                SUM(calories) AS day_total
            FROM user_meal_plan
            WHERE user_id = %s
            GROUP BY plan_date
        ) AS daily_plans
    """, (user_id,))

    average_planned_calories = round(
        float(
            cur.fetchone()[0] or 0
        )
    )


    # =========================================================
    # 16. CALORIE DIFFERENCE
    # =========================================================

    calorie_difference = round(
        average_planned_calories
        - daily_calories
    )


    # =========================================================
    # 17. CLOSE DATABASE
    # =========================================================

    cur.close()
    conn.close()


    # =========================================================
    # 18. RENDER PROGRESS PAGE
    # =========================================================

    return render_template(
    "progress.html",

    goal=goal,
    diet=diet,

    current_weight=current_weight,
    starting_weight=starting_weight,
    weight_change=weight_change,
    weight_status=weight_status,

    current_bmi=current_bmi,
    starting_bmi=starting_bmi,
    bmi_change=bmi_change,

    days_tracked=days_tracked,

    daily_calories=daily_calories,
    protein_target=protein_target,

    average_planned_calories=average_planned_calories,
    calorie_difference=calorie_difference,

    average_adherence=average_adherence,
    best_adherence=best_adherence,

    today_verification=today_verification,

    today_verification_pending=today_verification_pending,

    today_plan_available=today_plan_available,

    verification_history=verification_history,
    health_history=health_history,
    calorie_history=calorie_history
)
@app.route('/progress/verification', methods=['GET', 'POST'])
@login_required
def meal_verification():

    user_id = session["user_id"]
    today = date.today()

    # =========================================================
    # NO-CACHE HEADERS
    # =========================================================

    response_headers = {
        "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        "Pragma": "no-cache",
        "Expires": "0"
    }

    # =========================================================
    # CLEAR OLD VERIFICATION SESSION IF DATE CHANGED
    # =========================================================

    stored_date = session.get("meal_verification_date")

    if stored_date != today.isoformat():

        session.pop(
            "meal_verification_questions",
            None
        )

        session.pop(
            "meal_verification_date",
            None
        )

        # Important:
        # Do NOT delete database history.
        # Only clear the temporary quiz session.

    # =========================================================
    # CHECK IF TODAY IS ALREADY VERIFIED
    # =========================================================

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            verification_id,
            total_questions,
            correct_answers,
            adherence_score
        FROM meal_verification
        WHERE user_id = %s
          AND verification_date = %s
        LIMIT 1
    """, (
        user_id,
        today
    ))

    existing_verification = cur.fetchone()

    cur.close()
    conn.close()

    # =========================================================
    # IF TODAY IS ALREADY VERIFIED
    # =========================================================

    if existing_verification:

        session["verification_result"] = {
            "score": float(existing_verification[3] or 0),
            "correct": int(existing_verification[2] or 0),
            "total": int(existing_verification[1] or 0)
        }

        flash(
            "Today's meal verification has already been completed.",
            "info"
        )

        return redirect(
            url_for("progress")
        )

    # =========================================================
    # GET TODAY'S MEAL PLAN ONLY
    # =========================================================

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            plan_id,
            meal_type,
            food_name,
            serving_grams,
            calories,
            protein,
            carbs,
            fat
        FROM user_meal_plan
        WHERE user_id = %s
          AND plan_date = %s
        ORDER BY
            CASE meal_type
                WHEN 'Breakfast' THEN 1
                WHEN 'Lunch' THEN 2
                WHEN 'Evening Snack' THEN 3
                WHEN 'Dinner' THEN 4
                ELSE 5
            END,
            plan_id
    """, (
        user_id,
        today
    ))

    meal_rows = cur.fetchall()

    cur.close()
    conn.close()

    # =========================================================
    # NO TODAY'S MEAL PLAN
    # =========================================================

    if not meal_rows:

        session.pop(
            "meal_verification_questions",
            None
        )

        session.pop(
            "meal_verification_date",
            None
        )

        flash(
            "Today's meal plan is not available for verification.",
            "warning"
        )

        return redirect(
            url_for("progress")
        )

    # =========================================================
    # CREATE MEAL DICTIONARY
    # =========================================================

    meals = {
        "Breakfast": [],
        "Lunch": [],
        "Evening Snack": [],
        "Dinner": []
    }

    for row in meal_rows:

        (
            plan_id,
            meal_type,
            food_name,
            serving_grams,
            calories,
            protein,
            carbs,
            fat
        ) = row

        if meal_type not in meals:

            meals[meal_type] = []

        meals[meal_type].append({

            "plan_id": plan_id,

            "name": str(
                food_name or ""
            ),

            "serving": round(
                float(serving_grams or 0),
                1
            ),

            "calories": round(
                float(calories or 0),
                1
            ),

            "protein": round(
                float(protein or 0),
                1
            ),

            "carbs": round(
                float(carbs or 0),
                1
            ),

            "fat": round(
                float(fat or 0),
                1
            )

        })

    # =========================================================
    # CREATE QUESTIONS
    # =========================================================

    def create_questions():

        questions = []

        # -----------------------------------------------------
        # ALL TODAY'S FOODS
        # -----------------------------------------------------

        all_foods = []

        for meal_type, food_list in meals.items():

            for food in food_list:

                all_foods.append({
                    "meal": meal_type,
                    "food": food
                })

        if not all_foods:

            return []

        # -----------------------------------------------------
        # Q1 - BREAKFAST
        # -----------------------------------------------------

        if meals["Breakfast"]:

            food = random.choice(
                meals["Breakfast"]
            )

            questions.append({

                "id": "q1",

                "type": "yesno",

                "question":
                    f"Did you have {food['name']} for breakfast today?",

                "options": [
                    "Yes",
                    "No"
                ],

                "answer": "Yes"

            })

        # -----------------------------------------------------
        # Q2 - LUNCH
        # -----------------------------------------------------

        if meals["Lunch"]:

            food = random.choice(
                meals["Lunch"]
            )

            questions.append({

                "id": "q2",

                "type": "yesno",

                "question":
                    f"Did you have {food['name']} for lunch today?",

                "options": [
                    "Yes",
                    "No"
                ],

                "answer": "Yes"

            })

        # -----------------------------------------------------
        # Q3 - DINNER FOOD
        # -----------------------------------------------------

        if meals["Dinner"]:

            correct_food = random.choice(
                meals["Dinner"]
            )["name"]

            wrong_foods = [

                item["food"]["name"]

                for item in all_foods

                if item["food"]["name"] != correct_food

            ]

            wrong_foods = list(
                dict.fromkeys(
                    wrong_foods
                )
            )

            random.shuffle(
                wrong_foods
            )

            options = (
                [correct_food]
                + wrong_foods[:3]
            )

            random.shuffle(
                options
            )

            questions.append({

                "id": "q3",

                "type": "choice",

                "question":
                    "Which of these foods was included in your dinner today?",

                "options":
                    options,

                "answer":
                    correct_food

            })

        # -----------------------------------------------------
        # Q4 - SERVING SIZE
        # -----------------------------------------------------

        selected = random.choice(
            all_foods
        )

        food = selected["food"]

        correct_serving = round(
            food["serving"]
        )

        options = [

            f"{correct_serving} g",

            f"{max(20, correct_serving - 30)} g",

            f"{correct_serving + 40} g",

            f"{correct_serving + 70} g"

        ]

        options = list(
            dict.fromkeys(
                options
            )
        )

        random.shuffle(
            options
        )

        questions.append({

            "id": "q4",

            "type": "choice",

            "question":
                f"What was the planned serving size of {food['name']}?",

            "options":
                options,

            "answer":
                f"{correct_serving} g"

        })

        # -----------------------------------------------------
        # Q5 - EVENING SNACK
        # -----------------------------------------------------

        if meals["Evening Snack"]:

            food = random.choice(
                meals["Evening Snack"]
            )

            questions.append({

                "id": "q5",

                "type": "yesno",

                "question":
                    f"Was {food['name']} part of your evening snack?",

                "options": [
                    "Yes",
                    "No"
                ],

                "answer": "Yes"

            })

        # -----------------------------------------------------
        # Q6 - FOOD INCLUDED
        # -----------------------------------------------------

        selected = random.choice(
            all_foods
        )

        food = selected["food"]

        questions.append({

            "id": "q6",

            "type": "yesno",

            "question":
                f"Was {food['name']} included in your meal plan today?",

            "options": [
                "Yes",
                "No"
            ],

            "answer": "Yes"

        })

        # -----------------------------------------------------
        # Q7 - MEAL TYPE
        # -----------------------------------------------------

        selected = random.choice(
            all_foods
        )

        food = selected["food"]

        meal_type = selected["meal"]

        meal_options = [

            "Breakfast",
            "Lunch",
            "Evening Snack",
            "Dinner"

        ]

        questions.append({

            "id": "q7",

            "type": "choice",

            "question":
                f"When was {food['name']} planned?",

            "options":
                meal_options,

            "answer":
                meal_type

        })

        # -----------------------------------------------------
        # Q8 - CALORIES
        # -----------------------------------------------------

        selected = random.choice(
            all_foods
        )

        food = selected["food"]

        correct_calories = round(
            food["calories"]
        )

        options = [

            f"{correct_calories} kcal",

            f"{max(10, correct_calories - 40)} kcal",

            f"{correct_calories + 50} kcal",

            f"{correct_calories + 100} kcal"

        ]

        options = list(
            dict.fromkeys(
                options
            )
        )

        random.shuffle(
            options
        )

        questions.append({

            "id": "q8",

            "type": "choice",

            "question":
                f"Approximately how many calories were planned for {food['name']}?",

            "options":
                options,

            "answer":
                f"{correct_calories} kcal"

        })

        # -----------------------------------------------------
        # RANDOMIZE
        # -----------------------------------------------------

        random.shuffle(
            questions
        )

        return questions[:8]

    # =========================================================
    # POST
    # =========================================================

    if request.method == "POST":

        stored_questions = session.get(
            "meal_verification_questions"
        )

        stored_date = session.get(
            "meal_verification_date"
        )

        # -----------------------------------------------------
        # SECURITY CHECK
        # -----------------------------------------------------

        if not stored_questions:

            flash(
                "Verification session expired. Please start today's verification again.",
                "warning"
            )

            return redirect(
                url_for("meal_verification")
            )

        if stored_date != today.isoformat():

            session.pop(
                "meal_verification_questions",
                None
            )

            session.pop(
                "meal_verification_date",
                None
            )

            flash(
                "This verification is no longer valid. Please start today's verification again.",
                "warning"
            )

            return redirect(
                url_for("meal_verification")
            )

        # -----------------------------------------------------
        # DOUBLE CHECK DATABASE
        # -----------------------------------------------------

        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT verification_id
            FROM meal_verification
            WHERE user_id = %s
              AND verification_date = %s
            LIMIT 1
        """, (
            user_id,
            today
        ))

        already_done = cur.fetchone()

        cur.close()
        conn.close()

        if already_done:

            session.pop(
                "meal_verification_questions",
                None
            )

            session.pop(
                "meal_verification_date",
                None
            )

            flash(
                "Today's meal verification has already been completed.",
                "info"
            )

            return redirect(
                url_for("progress")
            )

        # -----------------------------------------------------
        # CHECK ANSWERS
        # -----------------------------------------------------

        total_questions = len(
            stored_questions
        )

        correct_answers = 0

        for question in stored_questions:

            question_id = question["id"]

            user_answer = request.form.get(
                question_id,
                ""
            ).strip()

            correct_answer = str(
                question["answer"]
            ).strip()

            if user_answer == correct_answer:

                correct_answers += 1

        # -----------------------------------------------------
        # CALCULATE SCORE
        # -----------------------------------------------------

        if total_questions > 0:

            adherence_score = round(

                (
                    correct_answers /
                    total_questions
                ) * 100,

                2

            )

        else:

            adherence_score = 0

        # =====================================================
        # SAVE TODAY'S RESULT
        # =====================================================

        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO meal_verification
            (
                user_id,
                verification_date,
                total_questions,
                correct_answers,
                adherence_score
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s
            )
            ON CONFLICT
            (
                user_id,
                verification_date
            )
            DO UPDATE SET

                total_questions =
                    EXCLUDED.total_questions,

                correct_answers =
                    EXCLUDED.correct_answers,

                adherence_score =
                    EXCLUDED.adherence_score
        """, (

            user_id,

            today,

            total_questions,

            correct_answers,

            adherence_score

        ))

        conn.commit()

        cur.close()
        conn.close()

        # =====================================================
        # CLEAR TEMPORARY QUIZ SESSION
        # =====================================================

        session.pop(
            "meal_verification_questions",
            None
        )

        session.pop(
            "meal_verification_date",
            None
        )

        # =====================================================
        # STORE TODAY'S RESULT
        # =====================================================

        session["verification_result"] = {

            "score":
                adherence_score,

            "correct":
                correct_answers,

            "total":
                total_questions

        }

        # =====================================================
        # GO TO PROGRESS
        # =====================================================

        return redirect(
            url_for("progress")
        )

    # =========================================================
    # GET - GENERATE TODAY'S QUESTIONS
    # =========================================================

    questions = create_questions()

    if not questions:

        flash(
            "Unable to create today's meal verification.",
            "warning"
        )

        return redirect(
            url_for("progress")
        )

    # =========================================================
    # STORE QUESTIONS FOR TODAY
    # =========================================================

    session["meal_verification_questions"] = questions

    session["meal_verification_date"] = (
        today.isoformat()
    )

    # =========================================================
    # RENDER VERIFICATION PAGE
    # =========================================================

    return render_template(
    "meal_verification.html",
    questions=questions,
    verification_date=today.strftime("%d %B %Y")
)

    # =========================================================
    # NO CACHE
    # =========================================================

    for key, value in response_headers.items():

        response.headers[key] = value

    return response
@app.route('/history')
@login_required
@subscription_required("Diet history")
def history():

    user_id = session["user_id"]
    today = date.today()

    conn = get_connection()
    cur = conn.cursor()

    try:

        # =========================================================
        # 1. CHECK TODAY'S MEAL PLAN
        # =========================================================

        cur.execute("""
            SELECT COUNT(*)
            FROM user_meal_plan
            WHERE user_id = %s
              AND plan_date = %s
        """, (
            user_id,
            today
        ))

        today_plan_count = cur.fetchone()[0] or 0

        today_plan_available = today_plan_count > 0


        # =========================================================
        # 2. CHECK TODAY'S PROGRESS VERIFICATION
        # =========================================================

        cur.execute("""
            SELECT
                verification_id,
                total_questions,
                correct_answers,
                adherence_score
            FROM meal_verification
            WHERE user_id = %s
              AND verification_date = %s
            LIMIT 1
        """, (
            user_id,
            today
        ))

        today_verification = cur.fetchone()


        # =========================================================
        # 3. IMPORTANT:
        # IF TODAY'S MEAL PLAN EXISTS BUT VERIFICATION
        # IS NOT COMPLETED, SEND USER TO VERIFICATION
        # =========================================================

        if today_plan_available and today_verification is None:

            flash(
                "Please complete today's progress tracking verification before viewing your Diet History.",
                "warning"
            )

            return redirect(
                url_for("meal_verification")
            )


        # =========================================================
        # 4. GET TODAY + PAST DIET PLANS
        #    FUTURE PLANNER DATES ARE EXCLUDED
        # =========================================================

        cur.execute("""
            SELECT
                ump.plan_date,

                COUNT(*) AS meals,

                COALESCE(
                    SUM(ump.calories),
                    0
                ) AS calories,

                COALESCE(
                    SUM(ump.protein),
                    0
                ) AS protein,

                COALESCE(
                    SUM(ump.carbs),
                    0
                ) AS carbs,

                COALESCE(
                    SUM(ump.fat),
                    0
                ) AS fat,

                ha.age,
                ha.gender,
                ha.height,
                ha.weight,
                ha.bmi,
                ha.goal,
                ha.activity_level,
                ha.diet_preference

            FROM user_meal_plan ump

            LEFT JOIN health_assessment ha
                ON ha.user_id = ump.user_id

            WHERE ump.user_id = %s
              AND ump.plan_date <= CURRENT_DATE

              AND ha.created_at = (
                  SELECT MAX(ha2.created_at)
                  FROM health_assessment ha2
                  WHERE ha2.user_id = ump.user_id
              )

            GROUP BY
                ump.plan_date,
                ha.age,
                ha.gender,
                ha.height,
                ha.weight,
                ha.bmi,
                ha.goal,
                ha.activity_level,
                ha.diet_preference

            ORDER BY
                ump.plan_date DESC
        """, (
            user_id,
        ))

        history_rows = cur.fetchall()


        # =========================================================
        # 5. GET LATEST HEALTH ASSESSMENT
        # =========================================================

        cur.execute("""
            SELECT
                age,
                gender,
                height,
                weight,
                bmi,
                goal,
                activity_level,
                diet_preference,
                created_at::date
            FROM health_assessment
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (
            user_id,
        ))

        today_assessment = cur.fetchone()


        # =========================================================
        # 6. PREPARE PLAN HISTORY
        #
        # HTML EXPECTS:
        #
        # plan[0]  = date
        # plan[1]  = meals
        # plan[2]  = calories
        # plan[3]  = protein
        # plan[4]  = carbs
        # plan[5]  = fat
        # plan[6]  = age
        # plan[7]  = gender
        # plan[8]  = height
        # plan[9]  = weight
        # plan[10] = bmi
        # plan[11] = goal
        # plan[12] = activity level
        # plan[13] = diet preference
        # =========================================================

        plan_history = []

        for row in history_rows:

            plan_history.append((
                row[0],                         # 0 - plan_date
                row[1],                         # 1 - meals
                float(row[2] or 0),             # 2 - calories
                float(row[3] or 0),             # 3 - protein
                float(row[4] or 0),             # 4 - carbs
                float(row[5] or 0),             # 5 - fat
                row[6],                         # 6 - age
                row[7],                         # 7 - gender
                row[8],                         # 8 - height
                row[9],                         # 9 - weight
                row[10],                        # 10 - bmi
                row[11],                        # 11 - goal
                row[12],                        # 12 - activity level
                row[13]                         # 13 - diet preference
            ))


        # =========================================================
        # 7. CLOSE DATABASE
        # =========================================================

        cur.close()
        conn.close()


        # =========================================================
        # 8. SHOW DIET HISTORY
        # =========================================================

        return render_template(
            "history.html",
            plan_history=plan_history,
            today_assessment=today_assessment
        )


    except Exception as e:

        cur.close()
        conn.close()

        print(
            "DIET HISTORY ERROR:",
            e
        )

        flash(
            "Unable to load Diet History.",
            "danger"
        )

        return redirect(
            url_for("dashboard")
        )

@app.route('/plan-review', methods=['GET', 'POST'])
@login_required
def plan_review():

    conn = None
    cur = None

    try:

        # -----------------------------------------
        # Database Connection
        # -----------------------------------------

        conn = get_connection()
        cur = conn.cursor()

        # -----------------------------------------
        # Get Latest Health Assessment
        # -----------------------------------------

        cur.execute("""
            SELECT
                goal,
                diet_preference,
                preferred_cuisine
            FROM health_assessment
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 1
        """, (session["user_id"],))

        assessment = cur.fetchone()

        # -----------------------------------------
        # No Assessment Found
        # -----------------------------------------

        if not assessment:

            flash(
                "Please complete your Health Assessment before submitting a plan review.",
                "warning"
            )

            return redirect(url_for("assessment"))

        # -----------------------------------------
        # Assessment Values
        # -----------------------------------------

        goal = assessment[0]
        diet = assessment[1]
        cuisine = assessment[2]

        # -----------------------------------------
        # POST - Save Review
        # -----------------------------------------

        if request.method == "POST":

            # -------------------------------------
            # Form Values
            # -------------------------------------

            rating = request.form.get("rating")

            plan_worked = request.form.get(
                "plan_worked"
            )

            plan_ease = request.form.get(
                "plan_ease"
            )

            preference_match = request.form.get(
                "preference_match"
            )

            duration_followed = request.form.get(
                "duration_followed"
            )

            plan_following_consistency = request.form.get(
                "plan_following_consistency"
            )

            verification_ease = request.form.get(
                "verification_ease"
            )

            verification_help = request.form.get(
                "verification_help"
            )

            before_weight = request.form.get(
                "before_weight"
            )

            current_weight = request.form.get(
                "current_weight"
            )

            result_experienced = request.form.get(
                "result_experienced"
            )

            review_message = request.form.get(
                "review_message",
                ""
            ).strip()

            # -------------------------------------
            # Basic Validation
            # -------------------------------------

            if not rating:

                flash(
                    "Please select a rating.",
                    "warning"
                )

                return render_template(
                    "plan_review.html",
                    goal=goal,
                    diet=diet,
                    cuisine=cuisine
                )

            if not plan_worked:

                flash(
                    "Please tell us whether the plan worked for you.",
                    "warning"
                )

                return render_template(
                    "plan_review.html",
                    goal=goal,
                    diet=diet,
                    cuisine=cuisine
                )

            if not review_message:

                flash(
                    "Please enter your review.",
                    "warning"
                )

                return render_template(
                    "plan_review.html",
                    goal=goal,
                    diet=diet,
                    cuisine=cuisine
                )

            # -------------------------------------
            # Convert Weight Values
            # -------------------------------------

            before_weight = (
                float(before_weight)
                if before_weight
                else None
            )

            current_weight = (
                float(current_weight)
                if current_weight
                else None
            )

            # -------------------------------------
            # Progress Image
            # -------------------------------------

            progress_image = None

            image = request.files.get(
                "progress_image"
            )

            if image and image.filename:

                upload_folder = os.path.join(
                    app.root_path,
                    "static",
                    "uploads",
                    "plan_reviews"
                )

                os.makedirs(
                    upload_folder,
                    exist_ok=True
                )

                filename = secure_filename(
                    image.filename
                )

                # Add user ID and timestamp
                # to reduce filename conflicts

                filename = (
                    f"user_{session['user_id']}_"
                    f"{int(time.time())}_"
                    f"{filename}"
                )

                image.save(
                    os.path.join(
                        upload_folder,
                        filename
                    )
                )

                progress_image = filename

            # -------------------------------------
            # NEW - Progress Video
            # -------------------------------------

            progress_video = None

            video = request.files.get(
                "progress_video"
            )

            if video and video.filename:

                upload_folder = os.path.join(
                    app.root_path,
                    "static",
                    "uploads",
                    "plan_reviews"
                )

                os.makedirs(
                    upload_folder,
                    exist_ok=True
                )

                video_filename = secure_filename(
                    video.filename
                )

                # Add user ID and timestamp
                # to reduce filename conflicts

                video_filename = (
                    f"user_{session['user_id']}_"
                    f"{int(time.time())}_"
                    f"{video_filename}"
                )

                video.save(
                    os.path.join(
                        upload_folder,
                        video_filename
                    )
                )

                progress_video = video_filename

            # -------------------------------------
            # Review Approval Status
            # -------------------------------------
            # Every new review starts as pending.
            # Admin must approve it before it is
            # displayed publicly.

            review_status = "pending"

            # -------------------------------------
            # Insert Review
            # -------------------------------------

            cur.execute("""
                INSERT INTO plan_reviews (
                    user_id,
                    goal,
                    diet_preference,
                    cuisine,
                    rating,
                    plan_worked,
                    duration_followed,
                    before_weight,
                    current_weight,
                    review_message,
                    progress_image,
                    progress_video,
                    plan_following_consistency,
                    verification_ease,
                    verification_help,
                    plan_ease,
                    preference_match,
                    result_experienced,
                    review_status
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s
                )
            """, (
                session["user_id"],
                goal,
                diet,
                cuisine,
                int(rating),
                plan_worked,
                duration_followed,
                before_weight,
                current_weight,
                review_message,
                progress_image,
                progress_video,
                plan_following_consistency,
                verification_ease,
                verification_help,
                plan_ease,
                preference_match,
                result_experienced,
                review_status
            ))

            # -------------------------------------
            # Commit Database Changes
            # -------------------------------------

            conn.commit()

            print(
                "PLAN REVIEW SAVED:",
                session["user_id"],
                rating,
                review_status,
                "IMAGE:",
                progress_image,
                "VIDEO:",
                progress_video
            )

            flash(
                "Your plan review has been submitted successfully and is awaiting admin approval.",
                "success"
            )

            return redirect(
                url_for("plan_review")
            )

        # -----------------------------------------
        # GET - Display Page
        # -----------------------------------------

        return render_template(
            "plan_review.html",
            goal=goal,
            diet=diet,
            cuisine=cuisine
        )

    except Exception as e:

        # -----------------------------------------
        # Rollback on Error
        # -----------------------------------------

        if conn:
            conn.rollback()

        print(
            "PLAN REVIEW ERROR:",
            e
        )

        flash(
            "Unable to submit your plan review.",
            "danger"
        )

        return redirect(
            url_for("dashboard")
        )

    finally:

        # -----------------------------------------
        # Close Cursor
        # -----------------------------------------

        if cur:
            cur.close()

        # -----------------------------------------
        # Close Connection
        # -----------------------------------------

        if conn:
            conn.close()



@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():

    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("login"))

    conn = None
    cur = None

    try:
        conn = get_connection()
        cur = conn.cursor()

        # =========================================================
        # GET CURRENT USER
        # =========================================================

        cur.execute("""
            SELECT
                name,
                email,
                password
            FROM users
            WHERE user_id = %s
        """, (user_id,))

        user = cur.fetchone()

        if not user:
            return "User not found.", 404

        name = user[0] or ""
        email = user[1] or ""
        stored_password = user[2] or ""

        # =========================================================
        # SAVE SETTINGS
        # =========================================================

        if request.method == "POST":

            new_name = request.form.get(
                "full_name",
                ""
            ).strip()

            new_email = request.form.get(
                "email",
                ""
            ).strip()

            current_password = request.form.get(
                "current_password",
                ""
            )

            new_password = request.form.get(
                "new_password",
                ""
            )

            confirm_password = request.form.get(
                "confirm_password",
                ""
            )

            # =====================================================
            # BASIC VALIDATION
            # =====================================================

            if not new_name:

                flash(
                    "Full name is required.",
                    "error"
                )

                return render_template(
                    "settings.html",
                    full_name=new_name,
                    email=new_email
                )

            if not new_email:

                flash(
                    "Email is required.",
                    "error"
                )

                return render_template(
                    "settings.html",
                    full_name=new_name,
                    email=new_email
                )

            # =====================================================
            # CHECK EMAIL
            # =====================================================

            cur.execute("""
                SELECT user_id
                FROM users
                WHERE email = %s
                  AND user_id <> %s
            """, (
                new_email,
                user_id
            ))

            existing_email = cur.fetchone()

            if existing_email:

                flash(
                    "This email is already registered.",
                    "error"
                )

                return render_template(
                    "settings.html",
                    full_name=new_name,
                    email=new_email
                )

            # =====================================================
            # PASSWORD UPDATE
            #
            # Only runs if the user entered something
            # in any password field.
            # =====================================================

            password_requested = (
                current_password != ""
                or new_password != ""
                or confirm_password != ""
            )

            if password_requested:

                # -------------------------------------------------
                # CURRENT PASSWORD REQUIRED
                # -------------------------------------------------

                if not current_password:

                    flash(
                        "Enter your current password.",
                        "error"
                    )

                    return render_template(
                        "settings.html",
                        full_name=new_name,
                        email=new_email
                    )

                # -------------------------------------------------
                # VERIFY CURRENT PASSWORD
                # -------------------------------------------------

                try:

                    password_correct = check_password_hash(
                        stored_password,
                        current_password
                    )

                except Exception:

                    password_correct = False

                if not password_correct:

                    flash(
                        "Current password is incorrect.",
                        "error"
                    )

                    return render_template(
                        "settings.html",
                        full_name=new_name,
                        email=new_email
                    )

                # -------------------------------------------------
                # NEW PASSWORD REQUIRED
                # -------------------------------------------------

                if not new_password:

                    flash(
                        "Enter a new password.",
                        "error"
                    )

                    return render_template(
                        "settings.html",
                        full_name=new_name,
                        email=new_email
                    )

                # -------------------------------------------------
                # PASSWORD LENGTH
                # -------------------------------------------------

                if len(new_password) < 6:

                    flash(
                        "New password must be at least 6 characters.",
                        "error"
                    )

                    return render_template(
                        "settings.html",
                        full_name=new_name,
                        email=new_email
                    )

                # -------------------------------------------------
                # CONFIRM PASSWORD
                # -------------------------------------------------

                if new_password != confirm_password:

                    flash(
                        "New passwords do not match.",
                        "error"
                    )

                    return render_template(
                        "settings.html",
                        full_name=new_name,
                        email=new_email
                    )

                # -------------------------------------------------
                # CREATE NEW HASH
                # -------------------------------------------------

                password_hash = generate_password_hash(
                    new_password
                )

                # -------------------------------------------------
                # UPDATE PASSWORD
                # -------------------------------------------------

                cur.execute("""
                    UPDATE users
                    SET password = %s
                    WHERE user_id = %s
                """, (
                    password_hash,
                    user_id
                ))

            # =====================================================
            # UPDATE NAME + EMAIL
            # =====================================================

            cur.execute("""
                UPDATE users
                SET
                    name = %s,
                    email = %s
                WHERE user_id = %s
            """, (
                new_name,
                new_email,
                user_id
            ))

            # =====================================================
            # SAVE DATABASE
            # =====================================================

            conn.commit()

            # Update session name
            session["name"] = new_name

            # =====================================================
            # SUCCESS
            # =====================================================

            flash(
                "Settings updated successfully.",
                "success"
            )

            return redirect(url_for("settings"))

        # =========================================================
        # DISPLAY SETTINGS PAGE
        # =========================================================

        return render_template(
            "settings.html",
            full_name=name,
            email=email
        )

    except Exception as e:

        if conn:
            conn.rollback()

        print("SETTINGS ERROR:", repr(e))

        return f"""
        <h2>Settings Error</h2>
        <pre>{e}</pre>
        """, 500

    finally:

        if cur:
            cur.close()

        if conn:
            conn.close()
@app.route('/logout')
def logout():

    session.clear()

    flash("Logged out successfully!", "success")

    return redirect(url_for('login'))
# ================= ADMIN PANEL =================
@app.route('/admin')
@admin_required
def admin_dashboard():

    conn = get_connection()
    cur = conn.cursor()

    try:
        # =========================================================
        # 1. TOTAL USERS
        # =========================================================
        cur.execute("""
            SELECT COUNT(*)
            FROM users
        """)
        total_users = cur.fetchone()[0]

        # =========================================================
        # 2. TOTAL FOODS
        # =========================================================
        cur.execute("""
            SELECT COUNT(*)
            FROM foods
        """)
        total_foods = cur.fetchone()[0]

        # =========================================================
        # 3. TOTAL NUTRITION RECORDS
        # =========================================================
        cur.execute("""
            SELECT COUNT(*)
            FROM nutrition_data
        """)
        total_nutrition = cur.fetchone()[0]

        # =========================================================
        # 4. TOTAL CATEGORIES
        # =========================================================
        # No categories table exists.
        # Count unique meal categories from foods.meal_name.
        cur.execute("""
            SELECT COUNT(DISTINCT meal_name)
            FROM foods
            WHERE meal_name IS NOT NULL
              AND TRIM(meal_name) <> ''
        """)
        total_categories = cur.fetchone()[0]

        # =========================================================
        # 5. TOTAL MEAL PLANS
        # =========================================================
        cur.execute("""
            SELECT COUNT(*)
            FROM user_meal_plan
        """)
        total_meal_plans = cur.fetchone()[0]

        # =========================================================
        # 6. TOTAL AI RECOMMENDATIONS
        # =========================================================
        cur.execute("""
            SELECT COUNT(*)
            FROM prediction_logs
        """)
        total_ai_recommendations = cur.fetchone()[0]

        # =========================================================
        # RENDER ADMIN DASHBOARD
        # =========================================================
        return render_template(
            'admin/dashboard.html',

            total_users=total_users,
            total_foods=total_foods,
            total_nutrition=total_nutrition,
            total_categories=total_categories,
            total_meal_plans=total_meal_plans,
            total_ai_recommendations=total_ai_recommendations
        )

    finally:
        cur.close()
        conn.close()

# =========================================================
# ADMIN AI ASSISTANT
# =========================================================

@app.route('/admin/chatbot', methods=['POST'])
@admin_required
def admin_chatbot():

    conn = None
    cur = None

    try:

        # =====================================================
        # GET MESSAGE
        # =====================================================

        data = request.get_json(silent=True) or {}

        message = str(
            data.get("message", "")
        ).strip()

        if not message:

            return jsonify({
                "success": False,
                "message": "Please enter an admin question."
            }), 400

        question = " ".join(
            message.lower().split()
        )

        # =====================================================
        # DATABASE
        # =====================================================

        conn = get_connection()
        cur = conn.cursor()

        # =====================================================
        # HELPER: GET TABLE COLUMNS
        # =====================================================

        def get_columns(table_name):

            cur.execute("""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = %s
                ORDER BY ordinal_position
            """, (table_name,))

            rows = cur.fetchall()

            return {
                row[0].lower(): row[0]
                for row in rows
            }

        # =====================================================
        # HELPER: PICK AVAILABLE COLUMN
        # =====================================================

        def pick_column(columns, candidates):

            for candidate in candidates:

                if candidate.lower() in columns:

                    return columns[candidate.lower()]

            return None

        # =====================================================
        # HELPER: QUOTE COLUMN
        # =====================================================

        def qcol(column_name):

            if not column_name:
                return None

            return '"' + column_name.replace(
                '"',
                '""'
            ) + '"'

        # =====================================================
        # HELPER: TIME PERIOD
        # =====================================================

        def detect_period(text):

            if "last week" in text:
                return "last_week"

            if "this week" in text:
                return "this_week"

            if "last month" in text:
                return "last_month"

            if "this month" in text:
                return "this_month"

            if "last year" in text:
                return "last_year"

            if "this year" in text:
                return "this_year"

            if "today" in text:
                return "today"

            return "this_month"

        # =====================================================
        # HELPER: DATE CONDITION
        # =====================================================

        def period_condition(column_name, period):

            col = qcol(column_name)

            if period == "today":

                return f"""
                    DATE({col}) = CURRENT_DATE
                """

            if period == "this_week":

                return f"""
                    DATE({col}) >=
                        DATE_TRUNC(
                            'week',
                            CURRENT_DATE
                        )::date
                    AND DATE({col}) <
                        (
                            DATE_TRUNC(
                                'week',
                                CURRENT_DATE
                            )
                            + INTERVAL '1 week'
                        )::date
                """

            if period == "last_week":

                return f"""
                    DATE({col}) >=
                        (
                            DATE_TRUNC(
                                'week',
                                CURRENT_DATE
                            )
                            - INTERVAL '1 week'
                        )::date
                    AND DATE({col}) <
                        DATE_TRUNC(
                            'week',
                            CURRENT_DATE
                        )::date
                """

            if period == "this_month":

                return f"""
                    DATE({col}) >=
                        DATE_TRUNC(
                            'month',
                            CURRENT_DATE
                        )::date
                    AND DATE({col}) <
                        (
                            DATE_TRUNC(
                                'month',
                                CURRENT_DATE
                            )
                            + INTERVAL '1 month'
                        )::date
                """

            if period == "last_month":

                return f"""
                    DATE({col}) >=
                        (
                            DATE_TRUNC(
                                'month',
                                CURRENT_DATE
                            )
                            - INTERVAL '1 month'
                        )::date
                    AND DATE({col}) <
                        DATE_TRUNC(
                            'month',
                            CURRENT_DATE
                        )::date
                """

            if period == "this_year":

                return f"""
                    DATE({col}) >=
                        DATE_TRUNC(
                            'year',
                            CURRENT_DATE
                        )::date
                    AND DATE({col}) <
                        (
                            DATE_TRUNC(
                                'year',
                                CURRENT_DATE
                            )
                            + INTERVAL '1 year'
                        )::date
                """

            if period == "last_year":

                return f"""
                    DATE({col}) >=
                        (
                            DATE_TRUNC(
                                'year',
                                CURRENT_DATE
                            )
                            - INTERVAL '1 year'
                        )::date
                    AND DATE({col}) <
                        DATE_TRUNC(
                            'year',
                            CURRENT_DATE
                        )::date
                """

            return f"""
                DATE({col}) >=
                    DATE_TRUNC(
                        'month',
                        CURRENT_DATE
                    )::date
                AND DATE({col}) <
                    (
                        DATE_TRUNC(
                            'month',
                            CURRENT_DATE
                        )
                        + INTERVAL '1 month'
                    )::date
            """

        # =====================================================
        # PERIOD NAME
        # =====================================================

        period = detect_period(question)

        period_names = {
            "today": "today",
            "this_week": "this week",
            "last_week": "last week",
            "this_month": "this month",
            "last_month": "last month",
            "this_year": "this year",
            "last_year": "last year"
        }

        period_name = period_names.get(
            period,
            "this month"
        )

        # =====================================================
        # TABLE COLUMNS
        # =====================================================

        user_columns = get_columns("users")

        subscription_columns = get_columns(
            "user_subscriptions"
        )

        plan_columns = get_columns("diet_plans")

        review_columns = get_columns("plan_reviews")

        food_columns = get_columns("foods")

        payment_columns = get_columns("payments")

        prediction_columns = get_columns(
            "prediction_logs"
        )

        # =====================================================
        # 1. HOW MANY USERS ARE REGISTERED?
        # =====================================================

        if (
            "how many users are registered" in question
            or question in [
                "total users",
                "how many users"
            ]
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM users
                WHERE LOWER(role) = 'user'
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Registered Users\n\n"
                    f"Total: {count} users"
                )
            })

        # =====================================================
        # 2-4. NEW USERS
        # =====================================================

        if "new users" in question or "users joined" in question:

            created_col = pick_column(
                user_columns,
                [
                    "created_at",
                    "created_date",
                    "registered_at",
                    "registration_date"
                ]
            )

            if not created_col:

                return jsonify({
                    "success": True,
                    "reply": (
                        "I could not find the user "
                        "registration date column."
                    )
                })

            condition = period_condition(
                created_col,
                period
            )

            cur.execute(f"""
                SELECT COUNT(*)
                FROM users
                WHERE LOWER(role) = 'user'
                  AND {condition}
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"New Users — {period_name}\n\n"
                    f"Total: {count} new users"
                )
            })

        # =====================================================
        # 5. LATEST REGISTERED USERS
        # =====================================================

        if (
            "latest registered users" in question
            or "latest users" in question
            or "recent users" in question
        ):

            created_col = pick_column(
                user_columns,
                [
                    "created_at",
                    "created_date",
                    "registered_at",
                    "registration_date"
                ]
            )

            if created_col:

                cur.execute(f"""
                    SELECT
                        name,
                        email,
                        {qcol(created_col)}
                    FROM users
                    WHERE LOWER(role) = 'user'
                    ORDER BY {qcol(created_col)} DESC
                    LIMIT 10
                """)

            else:

                cur.execute("""
                    SELECT
                        name,
                        email,
                        NULL
                    FROM users
                    WHERE LOWER(role) = 'user'
                    LIMIT 10
                """)

            rows = cur.fetchall()

            if not rows:

                reply = (
                    "No registered users were found."
                )

            else:

                lines = [
                    "Latest Registered Users",
                    ""
                ]

                for index, row in enumerate(
                    rows,
                    start=1
                ):

                    name = row[0] or "Unknown"
                    email = row[1] or "No email"

                    if row[2]:

                        registered = row[2].strftime(
                            "%d %b %Y"
                        )

                    else:

                        registered = "Unknown date"

                    lines.append(
                        f"{index}. {name}"
                    )

                    lines.append(
                        f"   Email: {email}"
                    )

                    lines.append(
                        f"   Registered: {registered}"
                    )

                reply = "\n".join(lines)

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # 6-8. USERS WHO PURCHASED PLANS
        # =====================================================

        if (
            "purchased plans" in question
            or "purchased a plan" in question
            or "plan purchases" in question
        ):

            subscription_created = pick_column(
                subscription_columns,
                [
                    "created_at",
                    "purchase_date",
                    "subscription_date"
                ]
            )

            if not subscription_created:

                return jsonify({
                    "success": True,
                    "reply": (
                        "I could not find the "
                        "subscription purchase date."
                    )
                })

            condition = period_condition(
                subscription_created,
                period
            )

            cur.execute(f"""
                SELECT COUNT(DISTINCT us.user_id)
                FROM user_subscriptions us
                INNER JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                WHERE dp.price > 0
                  AND {condition.replace(
                      qcol(subscription_created),
                      "us." + qcol(subscription_created)
                  )}
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Plan Purchases — {period_name}\n\n"
                    f"{count} users purchased paid plans."
                )
            })

        # =====================================================
        # 9. USERS WHO PURCHASED PLANS + PLAN NAMES
        # =====================================================

        if (
            "subscribers" in question
            and "names" in question
        ) or (
            "users who purchased" in question
            and "plan names" in question
        ):

            subscription_created = pick_column(
                subscription_columns,
                [
                    "created_at",
                    "purchase_date",
                    "subscription_date"
                ]
            )

            if not subscription_created:

                return jsonify({
                    "success": True,
                    "reply": (
                        "Subscription purchase date "
                        "could not be identified."
                    )
                })

            condition = period_condition(
                "us." + subscription_created,
                period
            )

            cur.execute(f"""
                SELECT
                    u.name,
                    dp.plan_name,
                    dp.price,
                    us."{subscription_created}"
                FROM user_subscriptions us
                INNER JOIN users u
                    ON us.user_id = u.user_id
                INNER JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                WHERE dp.price > 0
                  AND {condition}
                ORDER BY us."{subscription_created}" DESC
                LIMIT 20
            """)

            rows = cur.fetchall()

            if not rows:

                reply = (
                    f"No paid plan purchases were "
                    f"found {period_name}."
                )

            else:

                lines = [
                    f"Subscribers — {period_name}",
                    ""
                ]

                for index, row in enumerate(
                    rows,
                    start=1
                ):

                    purchase_date = (
                        row[3].strftime("%d %b %Y")
                        if row[3]
                        else "Unknown date"
                    )

                    lines.append(
                        f"{index}. {row[0]}"
                    )

                    lines.append(
                        f"   Plan: {row[1]}"
                    )

                    lines.append(
                        f"   Amount: ₹{row[2]}"
                    )

                    lines.append(
                        f"   Purchase Date: {purchase_date}"
                    )

                reply = "\n".join(lines)

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # 10. WEIGHT LOSS PURCHASES
        # =====================================================

        if "weight loss plan" in question:

            subscription_created = pick_column(
                subscription_columns,
                [
                    "created_at",
                    "purchase_date",
                    "subscription_date"
                ]
            )

            if subscription_created:

                condition = period_condition(
                    "us." + subscription_created,
                    period
                )

                cur.execute(f"""
                    SELECT COUNT(DISTINCT us.user_id)
                    FROM user_subscriptions us
                    INNER JOIN diet_plans dp
                        ON us.plan_id = dp.plan_id
                    WHERE dp.plan_name ILIKE %s
                      AND {condition}
                """, (
                    "%Weight Loss%",
                ))

                count = cur.fetchone()[0] or 0

            else:

                count = 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Weight Loss Plan — {period_name}\n\n"
                    f"{count} users purchased this plan."
                )
            })

        # =====================================================
        # 11. PREMIUM PURCHASES
        # =====================================================

        if "premium plan" in question:

            subscription_created = pick_column(
                subscription_columns,
                [
                    "created_at",
                    "purchase_date",
                    "subscription_date"
                ]
            )

            if subscription_created:

                condition = period_condition(
                    "us." + subscription_created,
                    period
                )

                cur.execute(f"""
                    SELECT COUNT(DISTINCT us.user_id)
                    FROM user_subscriptions us
                    INNER JOIN diet_plans dp
                        ON us.plan_id = dp.plan_id
                    WHERE dp.plan_name ILIKE %s
                      AND {condition}
                """, (
                    "%Premium%",
                ))

                count = cur.fetchone()[0] or 0

            else:

                count = 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Premium Plan — {period_name}\n\n"
                    f"{count} users purchased this plan."
                )
            })

        # =====================================================
        # 12. ACTIVE SUBSCRIPTIONS
        # =====================================================

        if "active subscriptions" in question:

            cur.execute("""
                SELECT COUNT(DISTINCT us.user_id)
                FROM user_subscriptions us
                INNER JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                WHERE LOWER(us.status) = 'active'
                  AND us.start_date <= CURRENT_DATE
                  AND (
                        us.end_date IS NULL
                        OR us.end_date >= CURRENT_DATE
                  )
                  AND dp.is_active = TRUE
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Active Subscriptions\n\n"
                    f"Total: {count}"
                )
            })

        # =====================================================
        # 13. EXPIRED SUBSCRIPTIONS THIS MONTH
        # =====================================================

        if (
            "expired this month" in question
            or "subscriptions expired" in question
        ):

            cur.execute("""
                SELECT COUNT(DISTINCT user_id)
                FROM user_subscriptions
                WHERE end_date IS NOT NULL
                  AND end_date >= DATE_TRUNC(
                      'month',
                      CURRENT_DATE
                  )::date
                  AND end_date < CURRENT_DATE
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    "Expired Subscriptions — "
                    "This Month\n\n"
                    f"Total: {count}"
                )
            })

        # =====================================================
        # 14. ACTIVE USERS + PLAN NAMES
        # =====================================================

        if (
            "users with active subscriptions" in question
            or "active subscribers" in question
        ):

            cur.execute("""
                SELECT
                    u.name,
                    u.email,
                    dp.plan_name,
                    us.end_date
                FROM user_subscriptions us
                INNER JOIN users u
                    ON us.user_id = u.user_id
                INNER JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                WHERE LOWER(us.status) = 'active'
                  AND us.start_date <= CURRENT_DATE
                  AND (
                        us.end_date IS NULL
                        OR us.end_date >= CURRENT_DATE
                  )
                  AND dp.is_active = TRUE
                ORDER BY us.end_date ASC NULLS LAST
                LIMIT 20
            """)

            rows = cur.fetchall()

            if not rows:

                reply = (
                    "There are currently no active "
                    "subscribers."
                )

            else:

                lines = [
                    "Active Subscribers",
                    ""
                ]

                for index, row in enumerate(
                    rows,
                    start=1
                ):

                    end_date = (
                        row[3].strftime("%d %b %Y")
                        if row[3]
                        else "Unlimited"
                    )

                    lines.append(
                        f"{index}. {row[0]}"
                    )

                    lines.append(
                        f"   Plan: {row[2]}"
                    )

                    lines.append(
                        f"   Valid Until: {end_date}"
                    )

                reply = "\n".join(lines)

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # 15. MOST PURCHASED PLAN
        # =====================================================

        if (
            "most frequently" in question
            or "most purchased plan" in question
            or "most popular plan" in question
        ):

            subscription_created = pick_column(
                subscription_columns,
                [
                    "created_at",
                    "purchase_date",
                    "subscription_date"
                ]
            )

            if not subscription_created:

                return jsonify({
                    "success": True,
                    "reply": (
                        "Subscription purchase date "
                        "could not be identified."
                    )
                })

            condition = period_condition(
                "us." + subscription_created,
                period
            )

            cur.execute(f"""
                SELECT
                    dp.plan_name,
                    COUNT(*) AS purchase_count
                FROM user_subscriptions us
                INNER JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                WHERE dp.price > 0
                  AND {condition}
                GROUP BY dp.plan_name
                ORDER BY purchase_count DESC
                LIMIT 1
            """)

            row = cur.fetchone()

            if row:

                reply = (
                    f"Most Purchased Plan — {period_name}\n\n"
                    f"Plan: {row[0]}\n"
                    f"Purchases: {row[1]}"
                )

            else:

                reply = (
                    f"No paid plan purchases were "
                    f"found {period_name}."
                )

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # PAYMENT COLUMN DETECTION
        # =====================================================

        payment_status_col = pick_column(
            payment_columns,
            [
                "status",
                "payment_status",
                "transaction_status"
            ]
        )

        payment_created_col = pick_column(
            payment_columns,
            [
                "created_at",
                "payment_date",
                "paid_at",
                "transaction_date"
            ]
        )

        payment_amount_col = pick_column(
            payment_columns,
            [
                "amount",
                "payment_amount",
                "total_amount"
            ]
        )

        payment_user_col = pick_column(
            payment_columns,
            [
                "user_id"
            ]
        )

        payment_subscription_col = pick_column(
            payment_columns,
            [
                "subscription_id"
            ]
        )

        # =====================================================
        # 16. SUCCESSFUL PAYMENTS
        # =====================================================

        if (
            "successful payments" in question
            or "successful payment" in question
        ):

            if (
                not payment_status_col
                or not payment_created_col
            ):

                return jsonify({
                    "success": True,
                    "reply": (
                        "Payment status or payment "
                        "date information is not available."
                    )
                })

            condition = period_condition(
                payment_created_col,
                period
            )

            cur.execute(f"""
                SELECT COUNT(*)
                FROM payments
                WHERE LOWER(
                    {qcol(payment_status_col)}
                ) IN (
                    'success',
                    'successful',
                    'paid',
                    'completed'
                )
                AND {condition}
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Successful Payments — "
                    f"{period_name}\n\n"
                    f"Total: {count}"
                )
            })

        # =====================================================
        # 17. FAILED PAYMENTS
        # =====================================================

        if "failed payments" in question:

            if (
                not payment_status_col
                or not payment_created_col
            ):

                return jsonify({
                    "success": True,
                    "reply": (
                        "Payment status or payment "
                        "date information is not available."
                    )
                })

            condition = period_condition(
                payment_created_col,
                period
            )

            cur.execute(f"""
                SELECT COUNT(*)
                FROM payments
                WHERE LOWER(
                    {qcol(payment_status_col)}
                ) IN (
                    'failed',
                    'failure',
                    'cancelled',
                    'canceled'
                )
                AND {condition}
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Failed Payments — "
                    f"{period_name}\n\n"
                    f"Total: {count}"
                )
            })

        # =====================================================
        # 18. TOTAL REVENUE
        # =====================================================

        if (
            "total subscription revenue" in question
            or "total revenue" in question
        ):

            if (
                not payment_amount_col
                or not payment_created_col
            ):

                return jsonify({
                    "success": True,
                    "reply": (
                        "Payment amount or payment "
                        "date information is not available."
                    )
                })

            condition = period_condition(
                payment_created_col,
                period
            )

            if payment_status_col:

                cur.execute(f"""
                    SELECT COALESCE(
                        SUM({qcol(payment_amount_col)}),
                        0
                    )
                    FROM payments
                    WHERE LOWER(
                        {qcol(payment_status_col)}
                    ) IN (
                        'success',
                        'successful',
                        'paid',
                        'completed'
                    )
                    AND {condition}
                """)

            else:

                cur.execute(f"""
                    SELECT COALESCE(
                        SUM({qcol(payment_amount_col)}),
                        0
                    )
                    FROM payments
                    WHERE {condition}
                """)

            amount = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Subscription Revenue — "
                    f"{period_name}\n\n"
                    f"Total Revenue: ₹{amount}"
                )
            })

        # =====================================================
        # 19. LATEST SUCCESSFUL PAYMENTS
        # =====================================================

        if (
            "latest successful payments" in question
            or "successful payments with user names" in question
        ):

            if (
                not payment_status_col
                or not payment_created_col
            ):

                return jsonify({
                    "success": True,
                    "reply": (
                        "Payment information required "
                        "for this report is not available."
                    )
                })

            select_parts = []

            if payment_user_col:

                select_parts.append(
                    "u.name"
                )

            else:

                select_parts.append(
                    "'Unknown User'"
                )

            select_parts.append(
                "dp.plan_name"
            )

            if payment_amount_col:

                select_parts.append(
                    f"p.{qcol(payment_amount_col)}"
                )

            else:

                select_parts.append(
                    "NULL"
                )

            select_parts.append(
                f"p.{qcol(payment_created_col)}"
            )

            join_user = ""

            if payment_user_col:

                join_user = f"""
                    LEFT JOIN users u
                        ON p.{qcol(payment_user_col)}
                        = u.user_id
                """

            join_plan = ""

            if payment_subscription_col:

                join_plan = f"""
                    LEFT JOIN user_subscriptions us
                        ON p.{qcol(payment_subscription_col)}
                        = us.subscription_id
                    LEFT JOIN diet_plans dp
                        ON us.plan_id = dp.plan_id
                """

            else:

                join_plan = """
                    LEFT JOIN diet_plans dp
                        ON 1 = 0
                """

            cur.execute(f"""
                SELECT
                    {", ".join(select_parts)}
                FROM payments p
                {join_user}
                {join_plan}
                WHERE LOWER(
                    p.{qcol(payment_status_col)}
                ) IN (
                    'success',
                    'successful',
                    'paid',
                    'completed'
                )
                ORDER BY
                    p.{qcol(payment_created_col)} DESC
                LIMIT 10
            """)

            rows = cur.fetchall()

            if not rows:

                reply = (
                    "No successful payments were found."
                )

            else:

                lines = [
                    "Latest Successful Payments",
                    ""
                ]

                for index, row in enumerate(
                    rows,
                    start=1
                ):

                    payment_date = (
                        row[3].strftime("%d %b %Y")
                        if row[3]
                        else "Unknown date"
                    )

                    amount_text = (
                        f"₹{row[2]}"
                        if row[2] is not None
                        else "Amount unavailable"
                    )

                    plan_text = (
                        row[1]
                        if row[1]
                        else "Plan unavailable"
                    )

                    lines.append(
                        f"{index}. {row[0]}"
                    )

                    lines.append(
                        f"   Plan: {plan_text}"
                    )

                    lines.append(
                        f"   Amount: {amount_text}"
                    )

                    lines.append(
                        f"   Date: {payment_date}"
                    )

                reply = "\n".join(lines)

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # PREDICTION LOG COLUMN DETECTION
        # =====================================================

        prediction_user_col = pick_column(
            prediction_columns,
            [
                "user_id"
            ]
        )

        prediction_created_col = pick_column(
            prediction_columns,
            [
                "created_at",
                "prediction_date",
                "created_date",
                "timestamp"
            ]
        )

        prediction_result_col = pick_column(
            prediction_columns,
            [
                "prediction_result",
                "result",
                "prediction",
                "recommendation",
                "output",
                "result_data"
            ]
        )

        # =====================================================
        # 20-23. AI PREDICTION COUNTS
        # =====================================================

        if (
            "ai prediction results" in question
            or "prediction results were generated" in question
            or "prediction results generated" in question
        ):

            if not prediction_created_col:

                return jsonify({
                    "success": True,
                    "reply": (
                        "AI prediction date information "
                        "is not available."
                    )
                })

            condition = period_condition(
                prediction_created_col,
                period
            )

            cur.execute(f"""
                SELECT COUNT(*)
                FROM prediction_logs
                WHERE {condition}
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"AI Prediction Results — "
                    f"{period_name}\n\n"
                    f"Total Results: {count}"
                )
            })

        # =====================================================
        # 24. USERS WHO RECEIVED AI RECOMMENDATIONS
        # =====================================================

        if (
            "users who received ai recommendations" in question
            or "users who received ai recommendation" in question
        ):

            if (
                not prediction_user_col
                or not prediction_created_col
            ):

                return jsonify({
                    "success": True,
                    "reply": (
                        "AI prediction user/date information "
                        "is not available."
                    )
                })

            condition = period_condition(
                "pl." + prediction_created_col,
                period
            )

            cur.execute(f"""
                SELECT DISTINCT
                    u.name,
                    u.email
                FROM prediction_logs pl
                INNER JOIN users u
                    ON pl.{qcol(prediction_user_col)}
                    = u.user_id
                WHERE {condition}
                ORDER BY u.name
                LIMIT 20
            """)

            rows = cur.fetchall()

            if not rows:

                reply = (
                    f"No users received AI "
                    f"recommendations {period_name}."
                )

            else:

                lines = [
                    f"Users Who Received AI "
                    f"Recommendations — {period_name}",
                    ""
                ]

                for index, row in enumerate(
                    rows,
                    start=1
                ):

                    lines.append(
                        f"{index}. {row[0]}"
                    )

                    if row[1]:

                        lines.append(
                            f"   Email: {row[1]}"
                        )

                reply = "\n".join(lines)

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # 25. LATEST AI PREDICTION RESULTS
        # =====================================================

        if (
            "latest ai prediction results" in question
            or "latest prediction results" in question
        ):

            if (
                not prediction_user_col
                or not prediction_created_col
            ):

                return jsonify({
                    "success": True,
                    "reply": (
                        "AI prediction user/date "
                        "information is not available."
                    )
                })

            if prediction_result_col:

                result_select = (
                    f"pl.{qcol(prediction_result_col)}"
                )

            else:

                result_select = (
                    "'Prediction result available'"
                )

            condition = period_condition(
                "pl." + prediction_created_col,
                period
            )

            cur.execute(f"""
                SELECT
                    u.name,
                    (
                        SELECT ha.goal
                        FROM health_assessment ha
                        WHERE ha.user_id = u.user_id
                        ORDER BY ha.created_at DESC
                        LIMIT 1
                    ) AS goal,
                    {result_select},
                    pl.{qcol(prediction_created_col)}
                FROM prediction_logs pl
                INNER JOIN users u
                    ON pl.{qcol(prediction_user_col)}
                    = u.user_id
                WHERE {condition}
                ORDER BY
                    pl.{qcol(prediction_created_col)} DESC
                LIMIT 10
            """)

            rows = cur.fetchall()

            if not rows:

                reply = (
                    f"No AI prediction results "
                    f"were found {period_name}."
                )

            else:

                lines = [
                    f"Latest AI Prediction Results — "
                    f"{period_name}",
                    ""
                ]

                for index, row in enumerate(
                    rows,
                    start=1
                ):

                    result_text = (
                        str(row[2])
                        if row[2] is not None
                        else "Not available"
                    )

                    if len(result_text) > 120:

                        result_text = (
                            result_text[:120]
                            + "..."
                        )

                    result_date = (
                        row[3].strftime("%d %b %Y")
                        if row[3]
                        else "Unknown date"
                    )

                    lines.append(
                        f"{index}. {row[0]}"
                    )

                    lines.append(
                        f"   Goal: "
                        f"{row[1] or 'Not available'}"
                    )

                    lines.append(
                        f"   Result: {result_text}"
                    )

                    lines.append(
                        f"   Date: {result_date}"
                    )

                reply = "\n".join(lines)

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # 26. PENDING REVIEWS
        # =====================================================

        if (
            "pending reviews" in question
            or "reviews pending" in question
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM plan_reviews
                WHERE LOWER(status) = 'pending'
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Pending Reviews\n\n"
                    f"Total: {count}"
                )
            })

        # =====================================================
        # 27. APPROVED REVIEWS
        # =====================================================

        if (
            "reviews were approved" in question
            or "approved reviews this month" in question
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM plan_reviews
                WHERE LOWER(status) = 'approved'
                  AND created_at >= DATE_TRUNC(
                      'month',
                      CURRENT_DATE
                  )
                  AND created_at < (
                      DATE_TRUNC(
                          'month',
                          CURRENT_DATE
                      )
                      + INTERVAL '1 month'
                  )
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    "Approved Reviews — This Month\n\n"
                    f"Total: {count}"
                )
            })

        # =====================================================
        # 28. REJECTED REVIEWS
        # =====================================================

        if (
            "reviews were rejected" in question
            or "rejected reviews this month" in question
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM plan_reviews
                WHERE LOWER(status) = 'rejected'
                  AND created_at >= DATE_TRUNC(
                      'month',
                      CURRENT_DATE
                  )
                  AND created_at < (
                      DATE_TRUNC(
                          'month',
                          CURRENT_DATE
                      )
                      + INTERVAL '1 month'
                  )
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    "Rejected Reviews — This Month\n\n"
                    f"Total: {count}"
                )
            })

        # =====================================================
        # 29. LATEST APPROVED REVIEWS
        # =====================================================

        if (
            "latest approved reviews" in question
            or "approved reviews with user names" in question
        ):

            cur.execute("""
                SELECT
                    u.name,
                    pr.rating,
                    pr.review_message,
                    pr.created_at
                FROM plan_reviews pr
                INNER JOIN users u
                    ON pr.user_id = u.user_id
                WHERE LOWER(pr.status) = 'approved'
                ORDER BY pr.created_at DESC
                LIMIT 10
            """)

            rows = cur.fetchall()

            if not rows:

                reply = (
                    "There are no approved reviews yet."
                )

            else:

                lines = [
                    "Latest Approved Reviews",
                    ""
                ]

                for index, row in enumerate(
                    rows,
                    start=1
                ):

                    review_text = row[2] or ""

                    if len(review_text) > 100:

                        review_text = (
                            review_text[:100]
                            + "..."
                        )

                    review_date = (
                        row[3].strftime("%d %b %Y")
                        if row[3]
                        else "Unknown date"
                    )

                    lines.append(
                        f"{index}. {row[0]}"
                    )

                    lines.append(
                        f"   Rating: {row[1]}/5"
                    )

                    lines.append(
                        f"   Review: {review_text}"
                    )

                    lines.append(
                        f"   Date: {review_date}"
                    )

                reply = "\n".join(lines)

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # 30. TOTAL FOOD COUNT
        # =====================================================

        if (
            "how many foods are available" in question
            or "food database" in question
            or "food records" in question
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM foods
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Food Database\n\n"
                    f"Total Foods: {count}"
                )
            })

        # =====================================================
        # 31. HEALTHY FOOD COUNT
        # =====================================================

        if "healthy foods" in question:

            cur.execute("""
                SELECT COUNT(*)
                FROM foods
                WHERE is_healthy = TRUE
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Healthy Foods\n\n"
                    f"Total: {count}"
                )
            })

        # =====================================================
        # 32. FOOD COUNT BY CUISINE
        # =====================================================

        if (
            "foods for each cuisine" in question
            or "foods by cuisine" in question
        ):

            cur.execute("""
                SELECT
                    cuisine,
                    COUNT(*)
                FROM foods
                WHERE cuisine IS NOT NULL
                  AND TRIM(cuisine) <> ''
                GROUP BY cuisine
                ORDER BY COUNT(*) DESC
            """)

            rows = cur.fetchall()

            if not rows:

                reply = (
                    "No cuisine information is "
                    "available."
                )

            else:

                lines = [
                    "Food Count by Cuisine",
                    ""
                ]

                for row in rows:

                    lines.append(
                        f"{row[0]}: {row[1]}"
                    )

                reply = "\n".join(lines)

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # 33. VEGETARIAN FOOD COUNT
        # =====================================================

        if "vegetarian foods" in question:

            cur.execute("""
                SELECT COUNT(*)
                FROM foods
                WHERE vegetarian = TRUE
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Vegetarian Foods\n\n"
                    f"Total: {count}"
                )
            })

        # =====================================================
        # 34. VEGAN FOOD COUNT
        # =====================================================

        if "vegan foods" in question:

            cur.execute("""
                SELECT COUNT(*)
                FROM foods
                WHERE vegan = TRUE
            """)

            count = cur.fetchone()[0] or 0

            return jsonify({
                "success": True,
                "reply": (
                    f"Vegan Foods\n\n"
                    f"Total: {count}"
                )
            })

        # =====================================================
        # 35. PURCHASES + AI RESULTS
        # =====================================================

        if (
            "purchased plans this month" in question
            and "received ai recommendations" in question
        ):

            subscription_created = pick_column(
                subscription_columns,
                [
                    "created_at",
                    "purchase_date",
                    "subscription_date"
                ]
            )

            if subscription_created:

                purchase_condition = period_condition(
                    "us." + subscription_created,
                    "this_month"
                )

                cur.execute(f"""
                    SELECT COUNT(
                        DISTINCT us.user_id
                    )
                    FROM user_subscriptions us
                    INNER JOIN diet_plans dp
                        ON us.plan_id = dp.plan_id
                    WHERE dp.price > 0
                      AND {purchase_condition}
                """)

                purchase_count = (
                    cur.fetchone()[0] or 0
                )

            else:

                purchase_count = 0

            if (
                prediction_user_col
                and prediction_created_col
            ):

                prediction_condition = (
                    period_condition(
                        "pl." +
                        prediction_created_col,
                        "this_month"
                    )
                )

                cur.execute(f"""
                    SELECT COUNT(
                        DISTINCT pl.
                        {qcol(prediction_user_col)}
                    )
                    FROM prediction_logs pl
                    WHERE {prediction_condition}
                """)

                prediction_count = (
                    cur.fetchone()[0] or 0
                )

            else:

                prediction_count = 0

            reply = (
                "Monthly Combined Analytics\n\n"
                f"Plan Purchases: "
                f"{purchase_count} users\n"
                f"AI Recommendations: "
                f"{prediction_count} users"
            )

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # 36. SUBSCRIBERS + AI RESULTS
        # =====================================================

        if (
            "subscribers with their names, plans and ai results"
            in question
            or "subscribers with their names plans and ai results"
            in question
        ):

            subscription_created = pick_column(
                subscription_columns,
                [
                    "created_at",
                    "purchase_date",
                    "subscription_date"
                ]
            )

            if not subscription_created:

                return jsonify({
                    "success": True,
                    "reply": (
                        "Subscription purchase information "
                        "is not available."
                    )
                })

            purchase_condition = period_condition(
                "us." + subscription_created,
                "this_month"
            )

            if (
                prediction_user_col
                and prediction_created_col
            ):

                prediction_condition = period_condition(
                    "pl." + prediction_created_col,
                    "this_month"
                )

                if prediction_result_col:

                    prediction_select = (
                        f"pl.{qcol(prediction_result_col)}"
                    )

                else:

                    prediction_select = (
                        "'AI result available'"
                    )

                prediction_join = f"""
                    LEFT JOIN LATERAL (
                        SELECT
                            {prediction_select} AS result
                        FROM prediction_logs pl
                        WHERE pl.{qcol(prediction_user_col)}
                              = us.user_id
                          AND {prediction_condition}
                        ORDER BY
                            pl.{qcol(prediction_created_col)}
                            DESC
                        LIMIT 1
                    ) ai
                        ON TRUE
                """

            else:

                prediction_join = """
                    LEFT JOIN LATERAL (
                        SELECT
                            NULL AS result
                    ) ai
                        ON TRUE
                """

            cur.execute(f"""
                SELECT
                    u.name,
                    dp.plan_name,
                    ai.result
                FROM user_subscriptions us
                INNER JOIN users u
                    ON us.user_id = u.user_id
                INNER JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                {prediction_join}
                WHERE dp.price > 0
                  AND {purchase_condition}
                ORDER BY
                    us."{subscription_created}" DESC
                LIMIT 20
            """)

            rows = cur.fetchall()

            if not rows:

                reply = (
                    "No subscribers were found "
                    "this month."
                )

            else:

                lines = [
                    "Subscribers + AI Results — "
                    "This Month",
                    ""
                ]

                for index, row in enumerate(
                    rows,
                    start=1
                ):

                    result_text = (
                        str(row[2])
                        if row[2] is not None
                        else "No AI result recorded"
                    )

                    if len(result_text) > 100:

                        result_text = (
                            result_text[:100]
                            + "..."
                        )

                    lines.append(
                        f"{index}. {row[0]}"
                    )

                    lines.append(
                        f"   Plan: {row[1]}"
                    )

                    lines.append(
                        f"   AI Result: {result_text}"
                    )

                reply = "\n".join(lines)

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # 37. SUBSCRIPTION SUMMARY
        # =====================================================

        if (
            "subscription summary" in question
            or "give me the subscription summary" in question
        ):

            subscription_created = pick_column(
                subscription_columns,
                [
                    "created_at",
                    "purchase_date",
                    "subscription_date"
                ]
            )

            if not subscription_created:

                return jsonify({
                    "success": True,
                    "reply": (
                        "Subscription purchase information "
                        "is not available."
                    )
                })

            # -------------------------------------------------
            # FIX:
            # Build condition using the real column first,
            # then add the table alias.
            # -------------------------------------------------

            purchase_condition = period_condition(
                subscription_created,
                "this_month"
            )

            purchase_condition = purchase_condition.replace(
                qcol(subscription_created),
                "us." + qcol(subscription_created)
            )

            # -------------------------------------------------
            # PAID PLAN PURCHASES
            # -------------------------------------------------

            cur.execute(f"""
                SELECT COUNT(*)
                FROM user_subscriptions us
                INNER JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                WHERE dp.price > 0
                  AND {purchase_condition}
            """)

            total_purchases = (
                cur.fetchone()[0] or 0
            )

            # -------------------------------------------------
            # ACTIVE SUBSCRIPTIONS
            # -------------------------------------------------

            cur.execute("""
                SELECT COUNT(DISTINCT us.user_id)
                FROM user_subscriptions us
                INNER JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                WHERE LOWER(us.status) = 'active'
                  AND us.start_date <= CURRENT_DATE
                  AND (
                        us.end_date IS NULL
                        OR us.end_date >= CURRENT_DATE
                  )
                  AND dp.is_active = TRUE
            """)

            active_count = (
                cur.fetchone()[0] or 0
            )

            # -------------------------------------------------
            # PURCHASES BY PLAN
            # -------------------------------------------------

            cur.execute(f"""
                SELECT
                    dp.plan_name,
                    COUNT(*)
                FROM user_subscriptions us
                INNER JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                WHERE dp.price > 0
                  AND {purchase_condition}
                GROUP BY dp.plan_name
                ORDER BY COUNT(*) DESC
            """)

            plan_rows = cur.fetchall()

            # -------------------------------------------------
            # BUILD RESPONSE
            # -------------------------------------------------

            lines = [
                "Subscription Summary — This Month",
                "",
                f"Paid Purchases: {total_purchases}",
                f"Active Subscriptions: {active_count}",
                ""
            ]

            if plan_rows:

                lines.append(
                    "Purchases by Plan:"
                )

                for row in plan_rows:

                    lines.append(
                        f"• {row[0]}: {row[1]}"
                    )

            else:

                lines.append(
                    "No paid plan purchases "
                    "were recorded this month."
                )

            reply = "\n".join(lines)

            return jsonify({
                "success": True,
                "reply": reply
            })

        # =====================================================
        # FALLBACK
        # =====================================================

        reply = (
            "Hello Admin! 👋\n\n"
            "I can help you with:\n\n"
            "• Users\n"
            "• Subscriptions\n"
            "• Payments\n"
            "• AI Predictions\n"
            "• Reviews\n"
            "• Food & Dataset Statistics\n"
            "• Weekly, Monthly and Yearly Analytics\n\n"
            "Try asking:\n"
            "\"How many users are registered?\"\n"
            "\"How many users purchased plans this month?\"\n"
            "\"How many active subscriptions are there?\"\n"
            "\"How many AI prediction results were "
            "generated this month?\"\n"
            "\"How many pending reviews are there?\""
        )

        return jsonify({
            "success": True,
            "reply": reply
        })

    except Exception as e:

        print(
            "ADMIN CHATBOT ERROR:",
            e
        )

        if conn:

            try:
                conn.rollback()
            except Exception:
                pass

        return jsonify({
            "success": False,
            "message": (
                "Sorry, I could not process "
                "that admin request."
            )
        }), 500

    finally:

        if cur:

            try:
                cur.close()
            except Exception:
                pass

        if conn:

            try:
                conn.close()
            except Exception:
                pass

@app.route('/plans')
@login_required
def plans():

    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("login"))

    conn = get_connection()
    cur = conn.cursor()

    try:

        # =========================================================
        # 1. GET ALL ACTIVE DIET PLANS
        # =========================================================

        cur.execute("""
            SELECT
                plan_id,
                plan_name,
                description,
                duration_days,
                price,
                features
            FROM diet_plans
            WHERE is_active = TRUE
            ORDER BY price ASC
        """)

        plans = cur.fetchall()


        # =========================================================
        # 2. GET CURRENT USER SUBSCRIPTION
        # =========================================================

        cur.execute("""
            SELECT
                us.subscription_id,
                us.user_id,
                us.plan_id,
                dp.plan_name,
                us.start_date,
                us.end_date,
                us.status,
                dp.price,
                dp.duration_days,
                dp.features
            FROM user_subscriptions us
            JOIN diet_plans dp
                ON us.plan_id = dp.plan_id
            WHERE us.user_id = %s
              AND LOWER(us.status) = 'active'
              AND us.start_date <= CURRENT_DATE
              AND (
                    us.end_date IS NULL
                    OR us.end_date >= CURRENT_DATE
                  )
            ORDER BY us.end_date DESC NULLS LAST
            LIMIT 1
        """, (user_id,))

        current_subscription = cur.fetchone()


        # =========================================================
        # 3. RENDER PLANS PAGE
        # =========================================================

        return render_template(
            'plans.html',
            plans=plans,
            current_subscription=current_subscription
        )


    except Exception as e:

        # Print the REAL database error in terminal
        print("=" * 60)
        print("PLANS ERROR:")
        print(repr(e))
        print("=" * 60)

        conn.rollback()

        return "Error loading plans", 500


    finally:

        cur.close()
        conn.close()
@app.route('/payment/create-order/<int:plan_id>', methods=['POST'])
@login_required
def create_payment_order(plan_id):

    user_id = session.get("user_id")

    conn = get_connection()
    cur = conn.cursor()

    try:
        # Get selected plan
        cur.execute("""
            SELECT plan_id, plan_name, price
            FROM diet_plans
            WHERE plan_id = %s
              AND is_active = TRUE
        """, (plan_id,))

        plan = cur.fetchone()

        if not plan:
            return {
                "success": False,
                "message": "Plan not found."
            }, 404

        plan_id, plan_name, price = plan

        # Free plan does not need Razorpay
        if float(price) <= 0:
            return {
                "success": False,
                "message": "This plan does not require payment."
            }, 400

        # Razorpay amount must be in paise
        amount = int(float(price) * 100)

        # Create Razorpay order
        order = razorpay_client.order.create({
            "amount": amount,
            "currency": "INR",
            "receipt": f"user_{user_id}_plan_{plan_id}",
            "notes": {
                "user_id": str(user_id),
                "plan_id": str(plan_id)
            }
        })

        # Save order in database
        cur.execute("""
            INSERT INTO payments
            (
                user_id,
                plan_id,
                razorpay_order_id,
                amount,
                currency,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING payment_id
        """, (
            user_id,
            plan_id,
            order["id"],
            price,
            "INR",
            "created"
        ))

        cur.fetchone()

        conn.commit()

        return {
            "success": True,
            "key": RAZORPAY_KEY_ID,
            "order_id": order["id"],
            "amount": amount,
            "currency": "INR",
            "plan_name": plan_name
        }

    except Exception as e:

        conn.rollback()

        print("Create Payment Order Error:", e)

        return {
            "success": False,
            "message": "Unable to create payment order."
        }, 500

    finally:
        cur.close()
        conn.close()
@app.route('/payment/verify', methods=['POST'])
@login_required
def verify_payment():

    user_id = session.get("user_id")
    data = request.get_json()

    razorpay_payment_id = data.get("razorpay_payment_id")
    razorpay_order_id = data.get("razorpay_order_id")
    razorpay_signature = data.get("razorpay_signature")

    if not razorpay_payment_id or not razorpay_order_id or not razorpay_signature:
        return {
            "success": False,
            "message": "Missing payment information."
        }, 400

    conn = get_connection()
    cur = conn.cursor()

    try:

        # Verify Razorpay signature
        razorpay_client.utility.verify_payment_signature({
            "razorpay_order_id": razorpay_order_id,
            "razorpay_payment_id": razorpay_payment_id,
            "razorpay_signature": razorpay_signature
        })

        # Find the payment
        cur.execute("""
            SELECT payment_id, plan_id, amount
            FROM payments
            WHERE razorpay_order_id = %s
              AND user_id = %s
        """, (razorpay_order_id, user_id))

        payment = cur.fetchone()

        if not payment:
            return {
                "success": False,
                "message": "Payment record not found."
            }, 404

        payment_id, plan_id, amount = payment

        # Update payment
        cur.execute("""
            UPDATE payments
            SET
                razorpay_payment_id = %s,
                razorpay_signature = %s,
                status = 'paid',
                paid_at = CURRENT_TIMESTAMP
            WHERE payment_id = %s
        """, (
            razorpay_payment_id,
            razorpay_signature,
            payment_id
        ))

        # Get plan duration
        cur.execute("""
            SELECT duration_days
            FROM diet_plans
            WHERE plan_id = %s
        """, (plan_id,))

        plan = cur.fetchone()

        if not plan:
            raise Exception("Plan not found.")

        duration_days = plan[0]

        # Deactivate previous subscriptions
        cur.execute("""
            UPDATE user_subscriptions
            SET status = 'expired'
            WHERE user_id = %s
              AND status = 'active'
        """, (user_id,))

        # Create new subscription
        cur.execute("""
            INSERT INTO user_subscriptions
            (
                user_id,
                plan_id,
                payment_id,
                start_date,
                end_date,
                status
            )
            VALUES
            (
                %s,
                %s,
                %s,
                CURRENT_DATE,
                CURRENT_DATE + (%s * INTERVAL '1 day'),
                'active'
            )
        """, (
            user_id,
            plan_id,
            payment_id,
            duration_days
        ))

        conn.commit()

        return {
            "success": True,
            "message": "Payment successful and subscription activated.",
            "redirect": url_for("plans")
        }

    except Exception as e:

        conn.rollback()

        print("Payment Verification Error:", e)

        return {
            "success": False,
            "message": "Payment verification failed."
        }, 400

    finally:
        cur.close()
        conn.close()        
@app.route('/admin/users')
@admin_required
def admin_users():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT
                user_id,
                name,
                email,
                address,
                role,
                created_at
            FROM users
            WHERE LOWER(TRIM(COALESCE(role, ''))) = 'user'
            ORDER BY user_id DESC
        """)

        users = cur.fetchall()

        print("USERS SHOWN ON ADMIN USER PAGE:")
        for u in users:
            print(u)

        return render_template(
            'admin/users.html',
            users=users
        )

    except Exception as e:
        print("ADMIN USERS ERROR:", e)
        return f"Error loading users: {e}", 500

    finally:
        cur.close()
        conn.close()
# =========================================================
# ADD USER
# =========================================================

@app.route('/admin/users/add', methods=['GET', 'POST'])
@admin_required
def admin_add_user():

    if request.method == 'POST':

        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        address = request.form.get('address', '').strip()
        role = request.form.get('role', 'user').strip().lower()

        # ---------------------------------------------
        # Validation
        # ---------------------------------------------

        if not name or not email or not password:

            flash(
                "Name, email and password are required.",
                "danger"
            )

            return redirect(url_for('admin_add_user'))

        # Only allow valid roles
        if role not in ['user', 'admin']:

            flash(
                "Invalid user role.",
                "danger"
            )

            return redirect(url_for('admin_add_user'))

        conn = get_connection()
        cur = conn.cursor()

        try:

            # ---------------------------------------------
            # Check duplicate email
            # ---------------------------------------------

            cur.execute("""
                SELECT user_id
                FROM users
                WHERE LOWER(email) = LOWER(%s)
            """, (email,))

            existing_user = cur.fetchone()

            if existing_user:

                flash(
                    "A user with this email already exists.",
                    "danger"
                )

                return redirect(url_for('admin_add_user'))

            # ---------------------------------------------
            # Hash password
            # ---------------------------------------------

            hashed_password = generate_password_hash(password)

            # ---------------------------------------------
            # Insert user
            # ---------------------------------------------

            cur.execute("""
                INSERT INTO users
                (
                    name,
                    email,
                    password,
                    address,
                    role
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
            """, (
                name,
                email,
                hashed_password,
                address,
                role
            ))

            conn.commit()

            flash(
                "User added successfully.",
                "success"
            )

            return redirect(url_for('admin_users'))

        except Exception as e:

            conn.rollback()

            flash(
                f"Error adding user: {str(e)}",
                "danger"
            )

            return redirect(url_for('admin_add_user'))

        finally:

            cur.close()
            conn.close()

    return render_template('admin/add_user.html')


# =========================================================
# EDIT USER
# =========================================================

@app.route('/admin/users/edit/<int:user_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_user(user_id):

    conn = get_connection()
    cur = conn.cursor()

    try:

        # ---------------------------------------------
        # Get existing user
        # ---------------------------------------------

        cur.execute("""
            SELECT
                user_id,
                name,
                email,
                address,
                role
            FROM users
            WHERE user_id = %s
        """, (user_id,))

        user = cur.fetchone()

        if not user:

            flash(
                "User not found.",
                "danger"
            )

            return redirect(url_for('admin_users'))

        # ---------------------------------------------
        # UPDATE
        # ---------------------------------------------

        if request.method == 'POST':

            name = request.form.get('name', '').strip()
            email = request.form.get('email', '').strip()
            address = request.form.get('address', '').strip()
            role = request.form.get('role', 'user').strip().lower()
            password = request.form.get('password', '')

            if not name or not email:

                flash(
                    "Name and email are required.",
                    "danger"
                )

                return redirect(
                    url_for(
                        'admin_edit_user',
                        user_id=user_id
                    )
                )

            if role not in ['user', 'admin']:

                flash(
                    "Invalid user role.",
                    "danger"
                )

                return redirect(
                    url_for(
                        'admin_edit_user',
                        user_id=user_id
                    )
                )

            # ---------------------------------------------
            # Check duplicate email
            # ---------------------------------------------

            cur.execute("""
                SELECT user_id
                FROM users
                WHERE LOWER(email) = LOWER(%s)
                  AND user_id != %s
            """, (email, user_id))

            duplicate = cur.fetchone()

            if duplicate:

                flash(
                    "Another user already uses this email.",
                    "danger"
                )

                return redirect(
                    url_for(
                        'admin_edit_user',
                        user_id=user_id
                    )
                )

            # ---------------------------------------------
            # Update with / without password
            # ---------------------------------------------

            if password:

                hashed_password = generate_password_hash(password)

                cur.execute("""
                    UPDATE users
                    SET
                        name = %s,
                        email = %s,
                        password = %s,
                        address = %s,
                        role = %s
                    WHERE user_id = %s
                """, (
                    name,
                    email,
                    hashed_password,
                    address,
                    role,
                    user_id
                ))

            else:

                cur.execute("""
                    UPDATE users
                    SET
                        name = %s,
                        email = %s,
                        address = %s,
                        role = %s
                    WHERE user_id = %s
                """, (
                    name,
                    email,
                    address,
                    role,
                    user_id
                ))

            conn.commit()

            flash(
                "User updated successfully.",
                "success"
            )

            return redirect(url_for('admin_users'))

        # ---------------------------------------------
        # EDIT FORM
        # ---------------------------------------------

        return render_template(
            'admin/edit_user.html',
            user=user
        )

    except Exception as e:

        conn.rollback()

        flash(
            f"Error updating user: {str(e)}",
            "danger"
        )

        return redirect(url_for('admin_users'))

    finally:

        cur.close()
        conn.close()


# =========================================================
# DELETE USER
# =========================================================

@app.route('/admin/users/delete/<int:user_id>', methods=['POST'])
@admin_required
def admin_delete_user(user_id):

    # ---------------------------------------------
    # Prevent admin from deleting own account
    # ---------------------------------------------

    if session.get('user_id') == user_id:

        flash(
            "You cannot delete your own admin account.",
            "danger"
        )

        return redirect(url_for('admin_users'))

    conn = get_connection()
    cur = conn.cursor()

    try:

        # ---------------------------------------------
        # Check user exists
        # ---------------------------------------------

        cur.execute("""
            SELECT user_id
            FROM users
            WHERE user_id = %s
        """, (user_id,))

        user = cur.fetchone()

        if not user:

            flash(
                "User not found.",
                "danger"
            )

            return redirect(url_for('admin_users'))

        # ---------------------------------------------
        # Delete user
        # ---------------------------------------------

        cur.execute("""
            DELETE FROM users
            WHERE user_id = %s
        """, (user_id,))

        conn.commit()

        flash(
            "User deleted successfully.",
            "success"
        )

        return redirect(url_for('admin_users'))

    except Exception as e:

        conn.rollback()

        flash(
            f"Unable to delete user. {str(e)}",
            "danger"
        )

        return redirect(url_for('admin_users'))

    finally:

        cur.close()
        conn.close()

@app.route('/admin/health-records')
@admin_required
def admin_health_records():

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT
                ha.assessment_id,
                ha.user_id,
                u.name,
                u.email,
                ha.age,
                ha.gender,
                ha.height,
                ha.weight,
                ha.bmi,
                ha.goal,
                ha.activity_level,
                ha.diet_preference,
                ha.created_at
            FROM health_assessment ha
            INNER JOIN users u
                ON ha.user_id = u.user_id
            ORDER BY ha.assessment_id DESC
        """)

        health_records = cur.fetchall()

        return render_template(
            'admin/health_records.html',
            health_records=health_records
        )

    finally:

        cur.close()
        conn.close()

@app.route('/admin/progress')
@admin_required
def admin_progress():

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT
                user_id,
                name,
                email
            FROM users
            WHERE role = 'user'
            ORDER BY user_id DESC
        """)

        users = cur.fetchall()

        progress_records = []

        for user in users:

            user_id = user[0]
            name = user[1]
            email = user[2]

            # =====================================================
            # HEALTH HISTORY
            # =====================================================

            cur.execute("""
                SELECT
                    weight,
                    bmi,
                    goal,
                    created_at
                FROM health_assessment
                WHERE user_id = %s
                ORDER BY created_at ASC
            """, (user_id,))

            health_history = cur.fetchall()

            if not health_history:
                continue

            first_record = health_history[0]
            latest_record = health_history[-1]

            starting_weight = first_record[0]
            starting_bmi = first_record[1]

            current_weight = latest_record[0]
            current_bmi = latest_record[1]

            goal = latest_record[2]
            last_updated = latest_record[3]

            # =====================================================
            # WEIGHT CHANGE
            # =====================================================

            if starting_weight is not None and current_weight is not None:

                weight_change = (
                    float(current_weight) -
                    float(starting_weight)
                )

            else:

                weight_change = 0

            # =====================================================
            # BMI CHANGE
            # =====================================================

            if starting_bmi is not None and current_bmi is not None:

                bmi_change = (
                    float(current_bmi) -
                    float(starting_bmi)
                )

            else:

                bmi_change = 0

            # =====================================================
            # PROGRESS PERCENTAGE
            # =====================================================

            progress_percentage = 0

            if (
                starting_weight is not None
                and current_weight is not None
                and float(starting_weight) > 0
            ):

                starting_weight = float(starting_weight)
                current_weight = float(current_weight)

                # ---------------------------------------------
                # WEIGHT LOSS
                # ---------------------------------------------

                if goal and goal.lower() == 'weight loss':

                    loss = starting_weight - current_weight

                    progress_percentage = (
                        loss / starting_weight
                    ) * 100

                # ---------------------------------------------
                # WEIGHT GAIN
                # ---------------------------------------------

                elif goal and goal.lower() == 'weight gain':

                    gain = current_weight - starting_weight

                    progress_percentage = (
                        gain / starting_weight
                    ) * 100

                # ---------------------------------------------
                # MAINTENANCE
                # ---------------------------------------------

                else:

                    difference = abs(
                        current_weight - starting_weight
                    )

                    progress_percentage = max(
                        0,
                        100 - (
                            difference /
                            starting_weight
                        ) * 100
                    )

            # =====================================================
            # LIMIT 0 - 100
            # =====================================================

            progress_percentage = max(
                0,
                min(100, progress_percentage)
            )

            progress_percentage = round(
                progress_percentage,
                1
            )

            # =====================================================
            # PROGRESS STATUS
            # =====================================================

            if goal and goal.lower() == 'weight loss':

                if weight_change < 0:
                    progress_status = "Progressing"

                elif weight_change == 0:
                    progress_status = "Maintaining"

                else:
                    progress_status = "Needs Attention"

            elif goal and goal.lower() == 'weight gain':

                if weight_change > 0:
                    progress_status = "Progressing"

                elif weight_change == 0:
                    progress_status = "Maintaining"

                else:
                    progress_status = "Needs Attention"

            else:

                if abs(weight_change) < 1:
                    progress_status = "Maintaining"

                else:
                    progress_status = "Updated"

            # =====================================================
            # MEAL VERIFICATION
            # =====================================================

            verification_count = 0

            try:

                cur.execute("""
                    SELECT COUNT(*)
                    FROM meal_verification
                    WHERE user_id = %s
                """, (user_id,))

                verification_count = cur.fetchone()[0]

            except Exception:

                # If meal_verification table is not available,
                # don't break the entire progress page.
                conn.rollback()

                verification_count = 0

            # =====================================================
            # SAVE RECORD
            # =====================================================

            progress_records.append({

                "user_id": user_id,

                "name": name,

                "email": email,

                "starting_weight":
                    starting_weight,

                "current_weight":
                    current_weight,

                "weight_change":
                    weight_change,

                "starting_bmi":
                    starting_bmi,

                "current_bmi":
                    current_bmi,

                "bmi_change":
                    bmi_change,

                "goal":
                    goal,

                "progress_percentage":
                    progress_percentage,

                "progress_status":
                    progress_status,

                "verification_count":
                    verification_count,

                "last_updated":
                    last_updated

            })

        return render_template(
            'admin/progress.html',
            progress_records=progress_records
        )

    finally:

        cur.close()
        conn.close()
@app.route('/admin/foods')
@admin_required
def manage_foods():

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            SELECT
                food_id,
                meal_name,
                num_ingredients,
                calories,
                prep_time,
                protein,
                fat,
                carbs,
                vegan,
                vegetarian,
                keto,
                paleo,
                gluten_free,
                is_healthy,
                updated_at
            FROM foods
            ORDER BY food_id DESC
        """)

        foods = cursor.fetchall()

        return render_template(
            'admin/manage_foods.html',
            foods=foods
        )

    finally:

        cursor.close()
        conn.close()
@app.route('/admin/foods/add', methods=['GET', 'POST'])
@admin_required
def admin_add_food():

    if request.method == 'POST':

        conn = None
        cursor = None

        try:

            # =====================================================
            # 1. GET FORM DATA
            # =====================================================

            meal_name = request.form.get(
                'meal_name', ''
            ).strip()

            num_ingredients = int(
                request.form.get(
                    'num_ingredients'
                ) or 0
            )

            calories = float(
                request.form.get(
                    'calories'
                ) or 0
            )

            prep_time = int(
                request.form.get(
                    'prep_time'
                ) or 0
            )

            protein = float(
                request.form.get(
                    'protein'
                ) or 0
            )

            fat = float(
                request.form.get(
                    'fat'
                ) or 0
            )

            carbs = float(
                request.form.get(
                    'carbs'
                ) or 0
            )


            # =====================================================
            # CUISINE
            # =====================================================

            cuisine = request.form.get(
                'cuisine', ''
            ).strip()

            allowed_cuisines = [
                'Indian',
                'Chinese',
                'Mexican',
                'Mediterranean'
            ]


            # =====================================================
            # FOOD CATEGORY
            # =====================================================

            food_category = request.form.get(
                'food_category',
                ''
            ).strip()

            allowed_food_categories = [
                'Breakfast',
                'Seafood',
                'Poultry'
            ]


            # =====================================================
            # IMPORTANT:
            # DATABASE USES INTEGER (0/1)
            # =====================================================

            vegan = 1 if 'vegan' in request.form else 0

            vegetarian = 1 if 'vegetarian' in request.form else 0

            keto = 1 if 'keto' in request.form else 0

            paleo = 1 if 'paleo' in request.form else 0

            gluten_free = 1 if 'gluten_free' in request.form else 0

            is_healthy = 1 if 'is_healthy' in request.form else 0


            # =====================================================
            # 2. VALIDATION
            # =====================================================

            if not meal_name:

                flash(
                    "Food name is required.",
                    "danger"
                )

                return render_template(
                    'admin/add_food.html'
                )


            if cuisine not in allowed_cuisines:

                flash(
                    "Please select a valid cuisine.",
                    "danger"
                )

                return render_template(
                    'admin/add_food.html'
                )


            if food_category and food_category not in allowed_food_categories:

                flash(
                    "Please select a valid food category.",
                    "danger"
                )

                return render_template(
                    'admin/add_food.html'
                )


            # =====================================================
            # 3. DATABASE CONNECTION
            # =====================================================

            conn = get_connection()
            cursor = conn.cursor()


            # =====================================================
            # 4. INSERT
            # =====================================================

            cursor.execute("""
                INSERT INTO foods
                (
                    meal_name,
                    num_ingredients,
                    calories,
                    prep_time,
                    protein,
                    fat,
                    carbs,
                    vegan,
                    vegetarian,
                    keto,
                    paleo,
                    gluten_free,
                    is_healthy,
                    cuisine,
                    food_category,
                    updated_at
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    CURRENT_TIMESTAMP
                )
                RETURNING food_id
            """, (
                meal_name,
                num_ingredients,
                calories,
                prep_time,
                protein,
                fat,
                carbs,
                vegan,
                vegetarian,
                keto,
                paleo,
                gluten_free,
                is_healthy,
                cuisine,
                food_category if food_category else None
            ))


            # =====================================================
            # 5. GET NEW ID
            # =====================================================

            result = cursor.fetchone()

            if not result:

                raise Exception(
                    "Food insert did not return food ID."
                )

            new_food_id = result[0]


            # =====================================================
            # 6. COMMIT
            # =====================================================

            conn.commit()


            # =====================================================
            # 7. VERIFY
            # =====================================================

            cursor.execute("""
                SELECT
                    food_id,
                    meal_name,
                    cuisine,
                    food_category
                FROM foods
                WHERE food_id = %s
            """, (new_food_id,))

            inserted_food = cursor.fetchone()


            if not inserted_food:

                raise Exception(
                    "Food was inserted but verification failed."
                )


            # =====================================================
            # 8. SUCCESS → FOOD MANAGEMENT
            # =====================================================

            flash(
                f"Food '{inserted_food[1]}' added successfully!",
                "success"
            )

            return redirect(
                url_for('manage_foods')
            )


        except Exception as e:

            if conn:

                conn.rollback()

            print(
                "ADD FOOD ERROR:",
                str(e)
            )

            flash(
                f"Food could not be added: {str(e)}",
                "danger"
            )

            return render_template(
                'admin/add_food.html'
            )


        finally:

            if cursor:

                cursor.close()

            if conn:

                conn.close()


    # =========================================================
    # GET
    # =========================================================

    return render_template(
        'admin/add_food.html'
    )


# =============================================================
# EDIT FOOD
# =============================================================

@app.route('/admin/foods/edit/<int:food_id>', methods=['GET', 'POST'])
@admin_required
def admin_edit_food(food_id):

    conn = None
    cursor = None

    try:

        conn = get_connection()
        cursor = conn.cursor()


        # =====================================================
        # GET EXISTING FOOD
        # =====================================================

        cursor.execute("""
            SELECT
                food_id,
                meal_name,
                num_ingredients,
                calories,
                prep_time,
                protein,
                fat,
                carbs,
                vegan,
                vegetarian,
                keto,
                paleo,
                gluten_free,
                is_healthy,
                cuisine,
                food_category
            FROM foods
            WHERE food_id = %s
        """, (food_id,))

        food = cursor.fetchone()


        if not food:

            flash(
                "Food not found.",
                "danger"
            )

            return redirect(
                url_for('manage_foods')
            )


        # =====================================================
        # UPDATE
        # =====================================================

        if request.method == 'POST':

            meal_name = request.form.get(
                'meal_name',
                ''
            ).strip()

            num_ingredients = int(
                request.form.get(
                    'num_ingredients'
                ) or 0
            )

            calories = float(
                request.form.get(
                    'calories'
                ) or 0
            )

            prep_time = int(
                request.form.get(
                    'prep_time'
                ) or 0
            )

            protein = float(
                request.form.get(
                    'protein'
                ) or 0
            )

            fat = float(
                request.form.get(
                    'fat'
                ) or 0
            )

            carbs = float(
                request.form.get(
                    'carbs'
                ) or 0
            )


            # =====================================================
            # CUISINE
            # =====================================================

            cuisine = request.form.get(
                'cuisine',
                ''
            ).strip()

            allowed_cuisines = [
                'Indian',
                'Chinese',
                'Mexican',
                'Mediterranean'
            ]


            # =====================================================
            # FOOD CATEGORY
            # =====================================================

            food_category = request.form.get(
                'food_category',
                ''
            ).strip()

            allowed_food_categories = [
                'Breakfast',
                'Seafood',
                'Poultry'
            ]


            # =====================================================
            # IMPORTANT:
            # foods table uses INTEGER 0/1
            # =====================================================

            vegan = 1 if 'vegan' in request.form else 0

            vegetarian = 1 if 'vegetarian' in request.form else 0

            keto = 1 if 'keto' in request.form else 0

            paleo = 1 if 'paleo' in request.form else 0

            gluten_free = 1 if 'gluten_free' in request.form else 0

            is_healthy = 1 if 'is_healthy' in request.form else 0


            # =====================================================
            # VALIDATION
            # =====================================================

            if not meal_name:

                flash(
                    "Food name is required.",
                    "danger"
                )

                return render_template(
                    'admin/edit_food.html',
                    food=food
                )


            if cuisine not in allowed_cuisines:

                flash(
                    "Please select a valid cuisine.",
                    "danger"
                )

                return render_template(
                    'admin/edit_food.html',
                    food=food
                )


            if food_category and food_category not in allowed_food_categories:

                flash(
                    "Please select a valid food category.",
                    "danger"
                )

                return render_template(
                    'admin/edit_food.html',
                    food=food
                )


            # =================================================
            # UPDATE DATABASE
            # =================================================

            cursor.execute("""
                UPDATE foods
                SET
                    meal_name = %s,
                    num_ingredients = %s,
                    calories = %s,
                    prep_time = %s,
                    protein = %s,
                    fat = %s,
                    carbs = %s,
                    vegan = %s,
                    vegetarian = %s,
                    keto = %s,
                    paleo = %s,
                    gluten_free = %s,
                    is_healthy = %s,
                    cuisine = %s,
                    food_category = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE food_id = %s
            """, (
                meal_name,
                num_ingredients,
                calories,
                prep_time,
                protein,
                fat,
                carbs,
                vegan,
                vegetarian,
                keto,
                paleo,
                gluten_free,
                is_healthy,
                cuisine,
                food_category if food_category else None,
                food_id
            ))

            conn.commit()


            # =================================================
            # SUCCESS
            # =================================================

            flash(
                f"Food '{meal_name}' updated successfully!",
                "success"
            )

            return redirect(
                url_for('manage_foods')
            )


        # =====================================================
        # GET → SHOW EDIT PAGE
        # =====================================================

        return render_template(
            'admin/edit_food.html',
            food=food
        )


    except Exception as e:

        if conn:

            conn.rollback()

        print(
            "EDIT FOOD ERROR:",
            str(e)
        )

        flash(
            f"Food could not be updated: {str(e)}",
            "danger"
        )

        return redirect(
            url_for('manage_foods')
        )


    finally:

        if cursor:

            cursor.close()

        if conn:

            conn.close()


# =============================================================
# DELETE FOOD
# =============================================================

@app.route('/admin/foods/delete/<int:food_id>', methods=['POST'])
@admin_required
def admin_delete_food(food_id):

    conn = None
    cursor = None

    try:

        conn = get_connection()
        cursor = conn.cursor()


        # Check whether food exists

        cursor.execute("""
            SELECT meal_name
            FROM foods
            WHERE food_id = %s
        """, (food_id,))

        food = cursor.fetchone()


        if not food:

            flash(
                "Food not found.",
                "danger"
            )

            return redirect(
                url_for('manage_foods')
            )


        meal_name = food[0]


        # Delete particular food

        cursor.execute("""
            DELETE FROM foods
            WHERE food_id = %s
        """, (food_id,))

        conn.commit()


        flash(
            f"Food '{meal_name}' deleted successfully!",
            "success"
        )

        return redirect(
            url_for('manage_foods')
        )


    except Exception as e:

        if conn:

            conn.rollback()

        print(
            "DELETE FOOD ERROR:",
            str(e)
        )

        flash(
            f"Food could not be deleted: {str(e)}",
            "danger"
        )

        return redirect(
            url_for('manage_foods')
        )


    finally:

        if cursor:

            cursor.close()

        if conn:

            conn.close()
@app.route('/admin/categories')
@admin_required
def admin_categories():

    category_type = request.args.get('type', 'all')

    conn = get_connection()
    cur = conn.cursor()

    # =========================
    # DIET CATEGORY COUNTS
    # =========================

    cur.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE vegan = 1
    """)
    vegan_count = cur.fetchone()[0]

    cur.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE vegetarian = 1
    """)
    vegetarian_count = cur.fetchone()[0]

    cur.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE keto = 1
    """)
    keto_count = cur.fetchone()[0]

    cur.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE paleo = 1
    """)
    paleo_count = cur.fetchone()[0]

    cur.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE gluten_free = 1
    """)
    gluten_free_count = cur.fetchone()[0]


    # =========================
    # FOOD CATEGORY COUNTS
    # =========================

    cur.execute("""
        SELECT COUNT(*)
        FROM foods
    """)
    total_foods = cur.fetchone()[0]

    # Seafood
    cur.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE food_category = 'Seafood'
    """)
    seafood_count = cur.fetchone()[0]

    # Poultry
    cur.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE food_category = 'Poultry'
    """)
    poultry_count = cur.fetchone()[0]

    # Breakfast
    cur.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE food_category = 'Breakfast'
    """)
    breakfast_count = cur.fetchone()[0]


    # =========================
    # NUTRITION CATEGORY COUNTS
    # =========================

    # High Protein
    cur.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE protein >= 20
    """)
    high_protein_count = cur.fetchone()[0]

    # Low Carb
    cur.execute("""
        SELECT COUNT(*)
        FROM foods
        WHERE carbs <= 25
    """)
    low_carb_count = cur.fetchone()[0]


    # =========================
    # CATEGORY LIST
    # =========================

    categories = [

        (
            1,
            "Vegan",
            "diet",
            "Plant-based foods",
            vegan_count
        ),

        (
            2,
            "Vegetarian",
            "diet",
            "Vegetarian foods",
            vegetarian_count
        ),

        (
            3,
            "Keto",
            "diet",
            "Keto-friendly foods",
            keto_count
        ),

        (
            4,
            "Paleo",
            "diet",
            "Paleo diet foods",
            paleo_count
        ),

        (
            5,
            "Gluten-Free",
            "diet",
            "Gluten-free foods",
            gluten_free_count
        ),

        (
            6,
            "Seafood",
            "food",
            "Fish and seafood meals",
            seafood_count
        ),

        (
            7,
            "Poultry",
            "food",
            "Chicken and turkey meals",
            poultry_count
        ),

        (
            8,
            "Breakfast",
            "food",
            "Breakfast meals",
            breakfast_count
        ),

        (
            9,
            "High Protein",
            "nutrition",
            "Protein-rich foods",
            high_protein_count
        ),

        (
            10,
            "Low Carb",
            "nutrition",
            "Low carbohydrate foods",
            low_carb_count
        )
    ]


    # =========================
    # FILTER CATEGORY
    # =========================

    if category_type != 'all':

        categories = [
            category
            for category in categories
            if category[2] == category_type
        ]


    # =========================
    # CLOSE DATABASE
    # =========================

    cur.close()
    conn.close()


    # =========================
    # RENDER PAGE
    # =========================

    return render_template(
        "admin/categories.html",
        categories=categories
    )

@app.route('/admin/meal-plans')
def admin_meal_plans():

    search = request.args.get('search')
    diet = request.args.get('diet')

    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT 
            food_id,
            meal_name,
            calories,
            protein,
            fat,
            carbs,
            vegan,
            vegetarian,
            keto,
            paleo,
            gluten_free,
            is_healthy
        FROM foods
        WHERE 1=1
    """

    values = []


    if search:
        query += " AND meal_name ILIKE %s"
        values.append("%" + search + "%")


    if diet == "healthy":
        query += " AND is_healthy = 1"

    elif diet == "vegan":
        query += " AND vegan = 1"

    elif diet == "vegetarian":
        query += " AND vegetarian = 1"

    elif diet == "keto":
        query += " AND keto = 1"


    query += " ORDER BY food_id DESC"


    cur.execute(query, values)

    meals = cur.fetchall()

    cur.close()


    return render_template(
        'admin/meal_plans.html',
        meals=meals
    )

@app.route('/admin/meals')
def meal_management():
    return render_template('admin/meal_management.html')

@app.route('/admin/weekly-plans')
def admin_weekly_plans():
    return render_template('admin/weekly_plans.html')

@app.route('/admin/nutrition-data')
def admin_nutrition_data():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM nutrition_data")

    nutrition_data = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'admin/nutrition_data.html',
        nutrition_data=nutrition_data
    )


@app.route('/admin/data-processing')
def data_processing():

    dataset = request.args.get("dataset", "foods")

    conn = get_connection()

    if dataset == "foods":

        df = pd.read_sql(
            "SELECT * FROM foods",
            conn
        )

    else:

        df = pd.read_sql(
            "SELECT * FROM nutrition_data",
            conn
        )

    conn.close()


    total_records = len(df)

    total_columns = len(df.columns)

    missing_values = int(df.isnull().sum().sum())

    duplicate_rows = int(df.duplicated().sum())


    if missing_values == 0 and duplicate_rows == 0:
        dataset_health = "Good"
        health_color = "green"
    else:
        dataset_health = "Needs Cleaning"
        health_color = "orange"


    preview_columns = df.columns.tolist()

    preview_data = df.head(10).values.tolist()


    processing_logs = [
        "Dataset Loaded Successfully",
        f"Dataset: {dataset}",
        f"Records: {total_records}",
        "Ready for preprocessing"
    ]


    return render_template(
        "admin/data_preprocessing.html",

        total_records=total_records,
        total_columns=total_columns,

        missing_values=missing_values,
        duplicate_rows=duplicate_rows,

        ready_to_train="Yes",

        health_color=health_color,
        dataset_health=dataset_health,

        preview_columns=preview_columns,
        preview_data=preview_data,

        processing_logs=processing_logs
    )
    
@app.route('/admin/users/<int:user_id>/details')
@admin_required
def admin_user_details(user_id):

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        # =========================================
        # TIME PERIOD
        # =========================================
        period = request.args.get('period', 'all').lower()

        if period not in ['all', 'weekly', 'monthly', 'yearly']:
            period = 'all'

        if period == 'weekly':
            date_condition = "CURRENT_DATE - INTERVAL '7 days'"
            period_label = "Last 7 Days"

        elif period == 'monthly':
            date_condition = "CURRENT_DATE - INTERVAL '1 month'"
            period_label = "Last 1 Month"

        elif period == 'yearly':
            date_condition = "CURRENT_DATE - INTERVAL '1 year'"
            period_label = "Last 1 Year"

        else:
            date_condition = None
            period_label = "All Time"

        # =========================================
        # GET USER
        # =========================================
        cursor.execute("""
            SELECT
                user_id,
                name,
                email,
                created_at,
                role,
                address
            FROM users
            WHERE user_id = %s
        """, (user_id,))

        user = cursor.fetchone()

        if not user:
            flash("User not found.", "danger")
            return redirect(url_for('admin_users'))

        # =========================================
        # SUBSCRIPTION & PLAN HISTORY
        # =========================================
        if date_condition:

            cursor.execute(f"""
                SELECT
                    us.subscription_id,
                    dp.plan_name,
                    us.status,
                    us.start_date,
                    us.end_date
                FROM user_subscriptions us
                LEFT JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                WHERE us.user_id = %s
                  AND us.start_date >= {date_condition}
                ORDER BY us.start_date DESC
            """, (user_id,))

        else:

            cursor.execute("""
                SELECT
                    us.subscription_id,
                    dp.plan_name,
                    us.status,
                    us.start_date,
                    us.end_date
                FROM user_subscriptions us
                LEFT JOIN diet_plans dp
                    ON us.plan_id = dp.plan_id
                WHERE us.user_id = %s
                ORDER BY us.start_date DESC
            """, (user_id,))

        subscriptions = cursor.fetchall()

        # =========================================
        # LATEST HEALTH ASSESSMENT
        # =========================================
        cursor.execute("""
            SELECT
                bmi,
                daily_calories,
                protein,
                carbs,
                water_intake,
                exercise_frequency,
                allergies,
                meals_per_day,
                preferred_cuisine
            FROM health_assessment
            WHERE user_id = %s
            ORDER BY assessment_id DESC
            LIMIT 1
        """, (user_id,))

        assessment = cursor.fetchone()

        # =========================================
        # PLAN REVIEWS
        # =========================================
        if date_condition:

            cursor.execute(f"""
                SELECT
                    review_id,
                    goal,
                    diet_preference,
                    cuisine,
                    rating,
                    plan_worked,
                    duration_followed,
                    before_weight,
                    current_weight,
                    review_message,
                    created_at,
                    plan_following_consistency,
                    verification_ease,
                    verification_help,
                    plan_ease,
                    preference_match,
                    result_experienced
                FROM plan_reviews
                WHERE user_id = %s
                  AND created_at >= {date_condition}
                ORDER BY created_at DESC
            """, (user_id,))

        else:

            cursor.execute("""
                SELECT
                    review_id,
                    goal,
                    diet_preference,
                    cuisine,
                    rating,
                    plan_worked,
                    duration_followed,
                    before_weight,
                    current_weight,
                    review_message,
                    created_at,
                    plan_following_consistency,
                    verification_ease,
                    verification_help,
                    plan_ease,
                    preference_match,
                    result_experienced
                FROM plan_reviews
                WHERE user_id = %s
                ORDER BY created_at DESC
            """, (user_id,))

        reviews = cursor.fetchall()

        # =========================================
        # MEAL VERIFICATION
        # =========================================
        if date_condition:

            cursor.execute(f"""
                SELECT
                    COUNT(*) AS total_verifications,
                    COUNT(DISTINCT verification_date) AS verification_days
                FROM meal_verification
                WHERE user_id = %s
                  AND verification_date >= {date_condition}
            """, (user_id,))

        else:

            cursor.execute("""
                SELECT
                    COUNT(*) AS total_verifications,
                    COUNT(DISTINCT verification_date) AS verification_days
                FROM meal_verification
                WHERE user_id = %s
            """, (user_id,))

        verification_summary = cursor.fetchone()

        # =========================================
        # WATER TRACKING HISTORY
        # =========================================
        if date_condition:

            cursor.execute(f"""
                SELECT
                    tracking_date,
                    water_consumed
                FROM water_tracking
                WHERE user_id = %s
                  AND tracking_date >= {date_condition}
                ORDER BY tracking_date DESC
            """, (user_id,))

        else:

            cursor.execute("""
                SELECT
                    tracking_date,
                    water_consumed
                FROM water_tracking
                WHERE user_id = %s
                ORDER BY tracking_date DESC
            """, (user_id,))

        water_history = cursor.fetchall()

        # =========================================
        # WEIGHT PROGRESS HISTORY
        # =========================================
        if date_condition:

            cursor.execute(f"""
                SELECT
                    before_weight,
                    current_weight,
                    created_at
                FROM plan_reviews
                WHERE user_id = %s
                  AND before_weight IS NOT NULL
                  AND current_weight IS NOT NULL
                  AND created_at >= {date_condition}
                ORDER BY created_at DESC
            """, (user_id,))

        else:

            cursor.execute("""
                SELECT
                    before_weight,
                    current_weight,
                    created_at
                FROM plan_reviews
                WHERE user_id = %s
                  AND before_weight IS NOT NULL
                  AND current_weight IS NOT NULL
                ORDER BY created_at DESC
            """, (user_id,))

        weight_history = cursor.fetchall()

        # =========================================
        # RENDER USER DETAILS PAGE
        # =========================================
        return render_template(
            'admin/user_details.html',
            user=user,
            subscriptions=subscriptions,
            assessment=assessment,
            reviews=reviews,
            verification_summary=verification_summary,
            water_history=water_history,
            weight_history=weight_history,
            period=period,
            period_label=period_label
        )

    except Exception as e:

        if conn:
            conn.rollback()

        print("ADMIN USER DETAILS ERROR:", str(e))

        flash(
            f"Unable to load user details: {str(e)}",
            "danger"
        )

        return redirect(url_for('admin_users'))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()
@app.route('/admin/load-dataset')
def load_dataset():

    dataset = request.args.get("dataset", "foods")

    conn = get_connection()

    if dataset == "foods":

        df = pd.read_sql(
            "SELECT * FROM foods LIMIT 10",
            conn
        )

    else:

        df = pd.read_sql(
            "SELECT * FROM nutrition_data LIMIT 10",
            conn
        )

    conn.close()

    columns = df.columns.tolist()
    data = df.values.tolist()

    return render_template(
        "admin/data_preprocessing.html",
        dataset=dataset,
        columns=columns,
        data=data
    )

@app.route('/admin/special-diets')
def admin_special_diets():
    return render_template('admin/special_diets.html')
# Nutrition
@app.route('/admin/nutrition-rules')
def admin_nutrition_rules():
    return render_template('admin/nutrition_rules.html')


@app.route('/admin/recommendations')
def admin_recommendations():
    return render_template('admin/recommendations.html')
@app.route('/admin/dataset')
def dataset_management():

    conn = get_connection()
    cur = conn.cursor()

    # ==========================
    # Total Records
    # ==========================

    cur.execute("SELECT COUNT(*) FROM foods")
    total_foods = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM nutrition_data")
    total_nutrition = cur.fetchone()[0]

    # Change this when your users table is ready
    total_users = 0

    total_datasets = 3

    # ==========================
    # Last Updated
    # ==========================

    cur.execute("SELECT MAX(updated_at) FROM foods")
    foods_last_updated = cur.fetchone()[0]

    cur.execute("SELECT MAX(updated_at) FROM nutrition_data")
    nutrition_last_updated = cur.fetchone()[0]

    # User dataset last updated (temporary)
    users_last_updated = "--"

    cur.close()
    conn.close()

    return render_template(
        "admin/dataset_management.html",
        total_foods=total_foods,
        total_nutrition=total_nutrition,
        total_users=total_users,
        total_datasets=total_datasets,
        foods_last_updated=foods_last_updated,
        nutrition_last_updated=nutrition_last_updated,
        users_last_updated=users_last_updated
    )

@app.route('/admin/normalize', methods=['POST'])
def normalize_data():

    dataset = request.form.get("dataset", "foods")

    if dataset == "foods":
        table = "foods"
        primary_key = "food_id"
    else:
        table = "nutrition_data"
        primary_key = "nutrition_id"   # Change if your PK has a different name

    conn = get_connection()

    # Read table into DataFrame
    df = pd.read_sql(f"SELECT * FROM {table}", conn)

    # Get all numeric columns
    numeric_columns = df.select_dtypes(include=['int64', 'float64']).columns.tolist()

    # Remove primary key from normalization
    if primary_key in numeric_columns:
        numeric_columns.remove(primary_key)

    # Remove updated_at if it exists
    if "updated_at" in numeric_columns:
        numeric_columns.remove("updated_at")

    # Normalize numeric columns
    scaler = MinMaxScaler()
    df[numeric_columns] = scaler.fit_transform(df[numeric_columns])

    cur = conn.cursor()

    # Update every row
    for _, row in df.iterrows():

        set_clause = ", ".join([f'"{col}"=%s' for col in numeric_columns])

        values = [row[col] for col in numeric_columns]
        values.append(row[primary_key])

        cur.execute(
            f"""
            UPDATE {table}
            SET {set_clause}
            WHERE {primary_key} = %s
            """,
            values
        )

    conn.commit()

    cur.close()
    conn.close()

    flash("✅ Dataset normalized successfully!", "success")

    return redirect(url_for(
        "data_processing",
        dataset=dataset
    ))
@app.route('/admin/standardize', methods=['POST'])
def standardize_data():

    dataset = request.form.get("dataset", "foods")

    if dataset == "foods":
        table = "foods"
        primary_key = "food_id"
    else:
        table = "nutrition_data"
        primary_key = "nutrition_id"   # Change if different

    conn = get_connection()

    df = pd.read_sql(f"SELECT * FROM {table}", conn)

    numeric_columns = df.select_dtypes(include=['int64', 'float64']).columns.tolist()

    if primary_key in numeric_columns:
        numeric_columns.remove(primary_key)

    if "updated_at" in numeric_columns:
        numeric_columns.remove("updated_at")

    scaler = StandardScaler()
    df[numeric_columns] = scaler.fit_transform(df[numeric_columns])

    cur = conn.cursor()

    for _, row in df.iterrows():

        set_clause = ", ".join([f'"{col}"=%s' for col in numeric_columns])

        values = [row[col] for col in numeric_columns]
        values.append(row[primary_key])

        cur.execute(
            f"""
            UPDATE {table}
            SET {set_clause}
            WHERE {primary_key}=%s
            """,
            values
        )

    conn.commit()

    cur.close()
    conn.close()

    flash("✅ Dataset standardized successfully!", "success")

    return redirect(url_for("data_processing", dataset=dataset))

@app.route('/admin/encode', methods=['POST'])
def encode_categories():

    dataset = request.form.get("dataset", "foods")

    if dataset == "foods":
        table = "foods"
        primary_key = "food_id"
    else:
        table = "nutrition_data"
        primary_key = "nutrition_id"   # Change if different

    conn = get_connection()

    df = pd.read_sql(f"SELECT * FROM {table}", conn)

    categorical_columns = df.select_dtypes(include=['object']).columns.tolist()

    if primary_key in categorical_columns:
        categorical_columns.remove(primary_key)

    if "updated_at" in categorical_columns:
        categorical_columns.remove("updated_at")

    encoder = LabelEncoder()

    for col in categorical_columns:
        df[col] = encoder.fit_transform(df[col].astype(str))

    cur = conn.cursor()

    for _, row in df.iterrows():

        set_clause = ", ".join([f'"{col}"=%s' for col in categorical_columns])

        values = [row[col] for col in categorical_columns]
        values.append(row[primary_key])

        cur.execute(
            f"""
            UPDATE {table}
            SET {set_clause}
            WHERE {primary_key}=%s
            """,
            values
        )

    conn.commit()

    cur.close()
    conn.close()

    flash("✅ Categories encoded successfully!", "success")

    return redirect(url_for("data_processing", dataset=dataset))

@app.route('/admin/reset', methods=['POST'])
def reset_dataset():

    dataset = request.form.get("dataset", "foods")

    conn = get_connection()
    cur = conn.cursor()

    if dataset == "foods":

        cur.execute("TRUNCATE TABLE foods RESTART IDENTITY")

        cur.execute("""
            INSERT INTO foods
            SELECT *
            FROM foods_backup
        """)

    else:

        cur.execute("TRUNCATE TABLE nutrition_data RESTART IDENTITY")

        cur.execute("""
            INSERT INTO nutrition_data
            SELECT *
            FROM nutrition_data_backup
        """)

    conn.commit()

    cur.close()
    conn.close()

    flash("✅ Dataset restored successfully!", "success")

    return redirect(url_for("data_processing", dataset=dataset))
@app.route('/admin/feature-engineering')
def feature_engineering():

    dataset = request.args.get("dataset", "foods")

    conn = get_connection()
    cur = conn.cursor()

    if dataset == "foods":

        cur.execute("""
            SELECT
                meal_name,
                calories,
                protein,
                fat,
                carbs,
                vegan,
                vegetarian,
                keto,
                paleo,
                gluten_free,
                is_healthy
            FROM foods
            LIMIT 10
        """)

        preview_data = cur.fetchall()

        preview_columns = [
            "Meal Name",
            "Calories",
            "Protein",
            "Fat",
            "Carbs",
            "Vegan",
            "Vegetarian",
            "Keto",
            "Paleo",
            "Gluten Free",
            "Healthy"
        ]

        feature_columns = [
            "calories",
            "protein",
            "fat",
            "carbs",
            "prep_time",
            "num_ingredients",
            "vegan",
            "vegetarian",
            "keto",
            "paleo",
            "gluten_free"
        ]

        target_columns = [
            "is_healthy"
        ]

    else:

        cur.execute("""
            SELECT *
            FROM nutrition_data
            LIMIT 10
        """)

        preview_data = cur.fetchall()

        preview_columns = [
            desc[0]
            for desc in cur.description
        ]

        feature_columns = preview_columns.copy()

        if "nutrition_id" in feature_columns:
            feature_columns.remove("nutrition_id")

        target_columns = [
            "Nutrition Density"
        ]

    # -------------------------
    # Reset Feature Selection
    # -------------------------

    reset = request.args.get("reset")

    if reset == "1":
        selected_feature_list = []
    else:
        selected_feature_list = feature_columns.copy()

    cur.close()
    conn.close()

    total_features = len(feature_columns)

    selected_features = len(selected_feature_list)

    target_variable = target_columns[0]

    processing_logs = [
        "Dataset Loaded Successfully",
        f"Total Features : {total_features}",
        f"Selected Features : {selected_features}",
        f"Target Variable : {target_variable}",
        "Feature Engineering Ready"
    ]

    return render_template(
        "admin/feature_engineering.html",

        dataset=dataset,

        total_features=total_features,

        selected_features=selected_features,

        selected_feature_list=selected_feature_list,

        target_variable=target_variable,

        feature_columns=feature_columns,

        target_columns=target_columns,

        preview_columns=preview_columns,

        preview_data=preview_data,

        processing_logs=processing_logs
    )
@app.route('/admin/save-features', methods=['POST'])
def save_features():

    import os
    import pandas as pd
    import numpy as np
    from datetime import datetime

    # ==========================
    # Get Form Data
    # ==========================

    dataset = request.form.get("dataset", "foods")

    selected_feature_list = request.form.getlist("features")

    target = request.form.get("target")

    if len(selected_feature_list) == 0:

        flash("Please select at least one feature.", "error")

        return redirect(
            url_for(
                "feature_engineering",
                dataset=dataset
            )
        )

    # ==========================
    # Dataset Settings
    # ==========================

    if dataset == "foods":

        table_name = "foods"

        filename = "engineered_foods.csv"

        feature_columns = [

            "calories",
            "protein",
            "fat",
            "carbs",
            "prep_time",
            "num_ingredients",
            "vegan",
            "vegetarian",
            "keto",
            "paleo",
            "gluten_free"

        ]

        target_columns = [

            "is_healthy"

        ]

    else:

        table_name = "nutrition_data"

        filename = "engineered_nutrition.csv"

        feature_columns = [

            "food",
            "caloric_value",
            "fat",
            "saturated_fats",
            "monounsaturated_fats",
            "polyunsaturated_fats",
            "carbohydrates",
            "sugars",
            "protein",
            "dietary_fiber",
            "cholesterol",
            "sodium",
            "water",
            "vitamin_a",
            "vitamin_b1",
            "vitamin_b11",
            "vitamin_b12",
            "vitamin_b2",
            "vitamin_b3",
            "vitamin_b5",
            "vitamin_b6",
            "vitamin_c",
            "vitamin_d",
            "vitamin_e",
            "vitamin_k",
            "calcium",
            "copper",
            "iron",
            "magnesium",
            "manganese",
            "phosphorus",
            "potassium",
            "selenium",
            "zinc"

        ]

        target_columns = [

            "nutrition_density"

        ]

    # ==========================
    # Database Connection
    # ==========================

    conn = get_connection()

    cur = conn.cursor()

    # ==========================
    # Get Valid Columns
    # ==========================

    cur.execute(f"""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = '{table_name}'
    """)

    valid_columns = [

        row[0]

        for row in cur.fetchall()

    ]

    # ==========================
    # Validate Selected Features
    # ==========================

    columns = []

    for col in selected_feature_list:

        if col in valid_columns:

            columns.append(col)

    if target in valid_columns:

        if target not in columns:

            columns.append(target)

    if len(columns) == 0:

        flash("No valid features selected.", "error")

        cur.close()

        conn.close()

        return redirect(
            url_for(
                "feature_engineering",
                dataset=dataset
            )
        )

    # ==========================
    # Read Data
    # ==========================

    query = f"""
        SELECT {",".join(columns)}
        FROM {table_name}
    """

    print(query)

    cur.execute(query)

    rows = cur.fetchall()

    column_names = [

        desc[0]

        for desc in cur.description

    ]

    cur.close()

    conn.close()

    df = pd.DataFrame(

        rows,

        columns=column_names

    )
        # ==========================
    # Feature Engineering
    # ==========================

    if dataset == "foods":

        # Protein Ratio
        if "protein" in df.columns and "calories" in df.columns:

            df["protein_ratio"] = np.where(
                df["calories"] != 0,
                df["protein"] / df["calories"],
                0
            )

        # Fat Ratio
        if "fat" in df.columns and "calories" in df.columns:

            df["fat_ratio"] = np.where(
                df["calories"] != 0,
                df["fat"] / df["calories"],
                0
            )

        # Carbohydrate Ratio
        if "carbs" in df.columns and "calories" in df.columns:

            df["carb_ratio"] = np.where(
                df["calories"] != 0,
                df["carbs"] / df["calories"],
                0
            )

        # Diet Score
        diet_columns = [
            "vegan",
            "vegetarian",
            "keto",
            "paleo",
            "gluten_free"
        ]

        available = [
            col
            for col in diet_columns
            if col in df.columns
        ]

        if len(available) > 0:

            df["diet_score"] = df[available].sum(axis=1)

    else:

        # Nutrition Dataset Feature Engineering

        if "protein" in df.columns and "caloric_value" in df.columns:

            df["protein_ratio"] = np.where(
                df["caloric_value"] != 0,
                df["protein"] / df["caloric_value"],
                0
            )

        if "fat" in df.columns and "caloric_value" in df.columns:

            df["fat_ratio"] = np.where(
                df["caloric_value"] != 0,
                df["fat"] / df["caloric_value"],
                0
            )

        vitamin_columns = [
            "vitamin_a",
            "vitamin_b1",
            "vitamin_b2",
            "vitamin_b3",
            "vitamin_b5",
            "vitamin_b6",
            "vitamin_b11",
            "vitamin_b12",
            "vitamin_c",
            "vitamin_d",
            "vitamin_e",
            "vitamin_k"
        ]

        available = [
            col
            for col in vitamin_columns
            if col in df.columns
        ]

        if len(available) > 0:

            df["vitamin_score"] = df[available].sum(axis=1)

    # ==========================
    # Save Engineered Dataset
    # ==========================

    dataset_folder = os.path.join(
        os.getcwd(),
        "dataset"
    )

    if not os.path.exists(dataset_folder):

        os.makedirs(dataset_folder)

    file_path = os.path.join(
        dataset_folder,
        filename
    )

    df.to_csv(
        file_path,
        index=False
    )

    last_engineered = datetime.now().strftime(
        "%d-%m-%Y %I:%M:%S %p"
    )

    preview_columns = df.columns.tolist()

    preview_data = df.head(10).values.tolist()

    processing_logs = [

        "Dataset Loaded Successfully",

        f"Dataset : {dataset.title()}",

        f"Selected Features : {len(selected_feature_list)}",

        f"Target Variable : {target}",

        "Feature Engineering Completed",

        "Engineered Dataset Saved Successfully"

    ]
        # ==========================
    # Success Message
    # ==========================

    flash(
        "✅ Engineered Dataset Created Successfully",
        "success"
    )

    # ==========================
    # Return Page
    # ==========================

    return render_template(

        "admin/feature_engineering.html",

        dataset=dataset,

        total_features=len(feature_columns),

        selected_features=len(selected_feature_list),

        selected_feature_list=selected_feature_list,

        target_variable=target,

        feature_columns=feature_columns,

        target_columns=target_columns,

        preview_columns=preview_columns,

        preview_data=preview_data,

        processing_logs=processing_logs,

        last_engineered=last_engineered

    )
@app.route('/admin/reset-features')
def reset_features():

    dataset = request.args.get("dataset", "foods")

    return redirect(
        url_for(
            "feature_engineering",
            dataset=dataset,
            reset=1
        )
    )
@app.route('/admin/train-model')
def train_model():

    return render_template(
        "admin/train_model.html",

        dataset="Foods",

        algorithm="None",

        total_records=0,

        model_status="Not Trained"
    )

@app.route('/admin/train-model/run', methods=['POST'])
def run_training():

    dataset = request.form.get("dataset")
    algorithm = request.form.get("algorithm")
    split = int(request.form.get("split", 80))

    print("===================================")
    print("MODEL TRAINING STARTED")
    print("Dataset:", dataset)
    print("Algorithm:", algorithm)
    print("Train Split:", split)
    print("===================================")

    # ==========================================================
    # SELECT DATASET
    # ==========================================================

    if dataset == "foods":
        file_path = "dataset/diat_plan.csv"
    else:
        file_path = "dataset/nutrition_plans.csv"

    # ==========================================================
    # READ DATASET
    # ==========================================================

    df = pd.read_csv(file_path)

    print("Total Records:", len(df))
    print("Columns:", list(df.columns))

    # ==========================================================
    # FOODS DATASET
    # ==========================================================

    if dataset == "foods":

        # ------------------------------------------------------
        # IMPORTANT:
        # Use the existing is_healthy column.
        #
        # DO NOT recreate it using:
        # calories <= 500
        # protein >= 15
        # fat <= 20
        #
        # because the current dataset may contain normalized
        # values between 0 and 1.
        # ------------------------------------------------------

        if "is_healthy" not in df.columns:

            return render_template(
                "admin/train_model.html",
                dataset="Foods Dataset",
                algorithm=algorithm,
                total_records=len(df),
                model_status="Training Failed",
                accuracy="-",
                error="is_healthy column is missing from the food dataset."
            )

        # ------------------------------------------------------
        # Clean target column
        # ------------------------------------------------------

        df["is_healthy"] = pd.to_numeric(
            df["is_healthy"],
            errors="coerce"
        )

        df = df.dropna(
            subset=["is_healthy"]
        )

        df["is_healthy"] = df["is_healthy"].astype(int)

        # ------------------------------------------------------
        # Show class distribution
        # ------------------------------------------------------

        print("===================================")
        print("HEALTHY CLASS DISTRIBUTION")
        print("===================================")
        print(df["is_healthy"].value_counts())
        print("===================================")

        unique_classes = sorted(
            df["is_healthy"].unique()
        )

        print("Unique Classes:", unique_classes)

        # ------------------------------------------------------
        # Check whether classification is possible
        # ------------------------------------------------------

        if len(unique_classes) < 2:

            print("===================================")
            print("MODEL TRAINING STOPPED")
            print("===================================")
            print(
                "Only one target class exists in the dataset."
            )
            print(
                "Unique classes:",
                unique_classes
            )
            print("===================================")

            return render_template(
                "admin/train_model.html",

                dataset="Foods Dataset",

                algorithm=algorithm,

                total_records=len(df),

                model_status="Training Failed",

                accuracy="-",

                error=(
                    "Food dataset contains only one "
                    "is_healthy class. Please check "
                    "the dataset before training."
                )
            )

        # ------------------------------------------------------
        # Features
        # ------------------------------------------------------

        X = df.drop(
            columns=[
                "meal_name",
                "is_healthy"
            ],
            errors="ignore"
        )

        # ------------------------------------------------------
        # Target
        # ------------------------------------------------------

        y = df["is_healthy"]

        # ------------------------------------------------------
        # Make sure all features are numeric
        # ------------------------------------------------------

        X = X.apply(
            pd.to_numeric,
            errors="coerce"
        )

        # Remove rows containing invalid values
        valid_rows = X.notna().all(axis=1)

        X = X.loc[valid_rows]
        y = y.loc[valid_rows]

        # ------------------------------------------------------
        # Train/Test Split
        # ------------------------------------------------------

        test_size = (100 - split) / 100

        X_train, X_test, y_train, y_test = train_test_split(

            X,
            y,

            test_size=test_size,

            random_state=42,

            stratify=y
        )

        # ======================================================
        # FOOD CLASSIFICATION ALGORITHMS
        # ======================================================

        if algorithm == "Random Forest":

            model = RandomForestClassifier(
                n_estimators=200,
                random_state=42,
                class_weight="balanced"
            )

        elif algorithm == "Decision Tree":

            model = DecisionTreeClassifier(
                random_state=42
            )

        elif algorithm == "Logistic Regression":

            model = LogisticRegression(
                max_iter=1000
            )

        elif algorithm == "KNN":

            model = KNeighborsClassifier()

        elif algorithm == "SVM":

            model = SVC()

        elif algorithm == "Naive Bayes":

            model = GaussianNB()

        else:

            model = RandomForestClassifier(
                n_estimators=200,
                random_state=42,
                class_weight="balanced"
            )

        # ------------------------------------------------------
        # Train Model
        # ------------------------------------------------------

        model.fit(
            X_train,
            y_train
        )

        # ------------------------------------------------------
        # Predictions
        # ------------------------------------------------------

        predictions = model.predict(
            X_test
        )

        # ------------------------------------------------------
        # Accuracy
        # ------------------------------------------------------

        accuracy = accuracy_score(
            y_test,
            predictions
        )

        # ------------------------------------------------------
        # Save Model
        # ------------------------------------------------------

        joblib.dump(
            model,
            "models/foods_model.pkl"
        )

        print("===================================")
        print("FOODS MODEL TRAINING")
        print("===================================")
        print(
            "Accuracy:",
            round(accuracy * 100, 2),
            "%"
        )
        print(
            "Model saved:",
            "models/foods_model.pkl"
        )
        print("===================================")

        # ------------------------------------------------------
        # Display Results
        # ------------------------------------------------------

        return render_template(

            "admin/train_model.html",

            dataset="Foods Dataset",

            algorithm=algorithm,

            total_records=len(df),

            model_status="Trained Successfully",

            accuracy=round(
                accuracy * 100,
                2
            ),

            error=None
        )

    # ==========================================================
    # NUTRITION DATASET - REGRESSION
    # ==========================================================

    else:

        # ------------------------------------------------------
        # Required columns
        # ------------------------------------------------------

        required_columns = [
            "Caloric Value",
            "Fat",
            "Carbohydrates",
            "Sugars",
            "Protein",
            "Dietary Fiber",
            "Nutrition Density"
        ]

        missing_columns = [
            column
            for column in required_columns
            if column not in df.columns
        ]

        if missing_columns:

            return render_template(

                "admin/train_model.html",

                dataset="Nutrition Dataset",

                algorithm=algorithm,

                total_records=len(df),

                model_status="Training Failed",

                accuracy="-",

                r2_score="-",

                mae="-",

                rmse="-",

                error=(
                    "Missing columns: "
                    + ", ".join(missing_columns)
                )
            )

        # ------------------------------------------------------
        # Features
        # ------------------------------------------------------

        X = df[
            [
                "Caloric Value",
                "Fat",
                "Carbohydrates",
                "Sugars",
                "Protein",
                "Dietary Fiber"
            ]
        ]

        # ------------------------------------------------------
        # Target
        # ------------------------------------------------------

        y = df[
            "Nutrition Density"
        ]

        # ------------------------------------------------------
        # Convert numeric values
        # ------------------------------------------------------

        X = X.apply(
            pd.to_numeric,
            errors="coerce"
        )

        y = pd.to_numeric(
            y,
            errors="coerce"
        )

        # ------------------------------------------------------
        # Remove invalid rows
        # ------------------------------------------------------

        valid_rows = (
            X.notna().all(axis=1)
            & y.notna()
        )

        X = X.loc[valid_rows]
        y = y.loc[valid_rows]

        # ------------------------------------------------------
        # Train/Test Split
        # ------------------------------------------------------

        test_size = (100 - split) / 100

        X_train, X_test, y_train, y_test = train_test_split(

            X,
            y,

            test_size=test_size,

            random_state=42
        )

        # ======================================================
        # NUTRITION REGRESSION ALGORITHMS
        # ======================================================

        if algorithm == "Random Forest Regressor":

            model = RandomForestRegressor(
                n_estimators=200,
                random_state=42
            )

        elif algorithm == "Decision Tree Regressor":

            model = DecisionTreeRegressor(
                random_state=42
            )

        elif algorithm == "Linear Regression":

            model = LinearRegression()

        elif algorithm == "KNN Regressor":

            model = KNeighborsRegressor()

        elif algorithm == "SVR":

            model = SVR()

        else:

            model = RandomForestRegressor(
                n_estimators=200,
                random_state=42
            )

        # ------------------------------------------------------
        # Train
        # ------------------------------------------------------

        model.fit(
            X_train,
            y_train
        )

        # ------------------------------------------------------
        # Prediction
        # ------------------------------------------------------

        predictions = model.predict(
            X_test
        )

        # ------------------------------------------------------
        # Evaluation
        # ------------------------------------------------------

        r2 = r2_score(
            y_test,
            predictions
        )

        mae = mean_absolute_error(
            y_test,
            predictions
        )

        mse = mean_squared_error(
            y_test,
            predictions
        )

        rmse = mse ** 0.5

        # ------------------------------------------------------
        # Save Model
        # ------------------------------------------------------

        joblib.dump(
            model,
            "models/nutrition_model.pkl"
        )

        print("===================================")
        print("NUTRITION MODEL TRAINING")
        print("===================================")
        print(
            "R2 Score:",
            round(r2, 3)
        )
        print(
            "MAE:",
            round(mae, 3)
        )
        print(
            "RMSE:",
            round(rmse, 3)
        )
        print(
            "Model saved:",
            "models/nutrition_model.pkl"
        )
        print("===================================")

        # ------------------------------------------------------
        # Display Results
        # ------------------------------------------------------

        return render_template(

            "admin/train_model.html",

            dataset="Nutrition Dataset",

            algorithm=algorithm,

            total_records=len(df),

            model_status="Trained Successfully",

            accuracy="-",

            r2_score=round(
                r2,
                3
            ),

            mae=round(
                mae,
                3
            ),

            rmse=round(
                rmse,
                3
            ),

            error=None
        )

# Model Evaluation
# ==========================================================
# MODEL EVALUATION
# ==========================================================

# ==========================================================
# MODEL EVALUATION
# ==========================================================
@app.route('/admin/model-evaluation')
def model_evaluation():

    return render_template(
        "admin/model_evaluation.html",
        dataset="Foods Dataset",
        algorithm="Random Forest",
        model_status="Not Evaluated",
        total_records=0,
        accuracy="-",
        precision="-",
        recall="-",
        f1_score="-",
        r2_score="-",
        mae="-",
        rmse="-",
        split="80% / 20%"
    )


@app.route('/admin/model-evaluation/run', methods=['POST'])
def evaluate_model():

    dataset = request.form.get("dataset")

    # ==========================================================
    # FOODS DATASET - CLASSIFICATION
    # ==========================================================

    if dataset == "foods":

        print("===================================")
        print("FOOD MODEL EVALUATION STARTED")
        print("===================================")

        # ------------------------------------------------------
        # IMPORTANT:
        # Use the ORIGINAL / REAL food dataset
        # NOT the normalized diat_plan.csv
        # ------------------------------------------------------

        df = pd.read_csv(
            "dataset/diat_plan_backup.csv"
        )

        print("Total Records:", len(df))
        print("Columns:", list(df.columns))

        # ------------------------------------------------------
        # Recreate is_healthy exactly like training
        # ------------------------------------------------------

        df["is_healthy"] = (
            (df["calories"] <= 500) &
            (df["protein"] >= 15) &
            (df["fat"] <= 20)
        ).astype(int)

        # ------------------------------------------------------
        # Display class distribution
        # ------------------------------------------------------

        print("===================================")
        print("HEALTHY CLASS DISTRIBUTION")
        print("===================================")

        print(
            df["is_healthy"].value_counts()
        )

        print("===================================")

        # ------------------------------------------------------
        # Check both classes
        # ------------------------------------------------------

        unique_classes = sorted(
            df["is_healthy"].unique().tolist()
        )

        print(
            "Unique Classes:",
            unique_classes
        )

        # ------------------------------------------------------
        # If only one class exists, evaluation cannot continue
        # ------------------------------------------------------

        if len(unique_classes) < 2:

            print("===================================")
            print("MODEL EVALUATION STOPPED")
            print("===================================")

            print(
                "Only one target class exists in the dataset."
            )

            print(
                "Unique classes:",
                unique_classes
            )

            print("===================================")

            return render_template(
                "admin/model_evaluation.html",

                dataset="Foods Dataset",

                algorithm="Random Forest",

                model_status="Evaluation Not Possible",

                total_records=len(df),

                accuracy="-",
                precision="-",
                recall="-",
                f1_score="-",

                r2_score="-",
                mae="-",
                rmse="-",

                split="80% / 20%"
            )

        # ------------------------------------------------------
        # Prepare Features
        # ------------------------------------------------------

        X = df.drop(
            columns=[
                "meal_name",
                "is_healthy"
            ]
        )

        # ------------------------------------------------------
        # Target
        # ------------------------------------------------------

        y = df["is_healthy"]

        # ------------------------------------------------------
        # Train / Test Split
        # SAME as training
        # ------------------------------------------------------

        X_train, X_test, y_train, y_test = train_test_split(

            X,
            y,

            test_size=0.20,

            random_state=42,

            stratify=y
        )

        # ------------------------------------------------------
        # Load trained Random Forest model
        # ------------------------------------------------------

        try:

            model = joblib.load(
                "models/foods_model.pkl"
            )

        except Exception as e:

            print("===================================")
            print("MODEL LOAD ERROR")
            print("===================================")

            print(e)

            print("===================================")

            return render_template(
                "admin/model_evaluation.html",

                dataset="Foods Dataset",

                algorithm="Random Forest",

                model_status="Model Not Found",

                total_records=len(df),

                accuracy="-",
                precision="-",
                recall="-",
                f1_score="-",

                r2_score="-",
                mae="-",
                rmse="-",

                split="80% / 20%"
            )

        # ------------------------------------------------------
        # Prediction
        # ------------------------------------------------------

        predictions = model.predict(
            X_test
        )

        # ------------------------------------------------------
        # Display actual / predicted distribution
        # ------------------------------------------------------

        print("===================================")
        print("ACTUAL CLASS DISTRIBUTION")
        print("===================================")

        print(
            y_test.value_counts()
        )

        print("===================================")
        print("PREDICTED CLASS DISTRIBUTION")
        print("===================================")

        print(
            pd.Series(predictions).value_counts()
        )

        # ------------------------------------------------------
        # Evaluation Metrics
        # ------------------------------------------------------

        accuracy = accuracy_score(
            y_test,
            predictions
        )

        precision = precision_score(
            y_test,
            predictions,
            zero_division=0
        )

        recall = recall_score(
            y_test,
            predictions,
            zero_division=0
        )

        f1 = f1_score(
            y_test,
            predictions,
            zero_division=0
        )

        # ------------------------------------------------------
        # Print Results
        # ------------------------------------------------------

        print("===================================")
        print("FOODS MODEL EVALUATION")
        print("===================================")

        print(
            "Accuracy :",
            round(accuracy * 100, 2),
            "%"
        )

        print(
            "Precision:",
            round(precision * 100, 2),
            "%"
        )

        print(
            "Recall   :",
            round(recall * 100, 2),
            "%"
        )

        print(
            "F1 Score :",
            round(f1 * 100, 2),
            "%"
        )

        print("===================================")

        # ------------------------------------------------------
        # Display Results
        # ------------------------------------------------------

        return render_template(
            "admin/model_evaluation.html",

            dataset="Foods Dataset",

            algorithm="Random Forest",

            model_status="Evaluated",

            total_records=len(df),

            accuracy=round(
                accuracy * 100,
                2
            ),

            precision=round(
                precision * 100,
                2
            ),

            recall=round(
                recall * 100,
                2
            ),

            f1_score=round(
                f1 * 100,
                2
            ),

            r2_score="-",

            mae="-",

            rmse="-",

            split="80% / 20%"
        )


    # ==========================================================
    # NUTRITION DATASET - REGRESSION
    # ==========================================================

    else:

        print("===================================")
        print("NUTRITION MODEL EVALUATION STARTED")
        print("===================================")

        # ------------------------------------------------------
        # Load Nutrition Dataset
        # ------------------------------------------------------

        df = pd.read_csv(
            "dataset/nutrition_plans.csv"
        )

        print(
            "Total Records:",
            len(df)
        )

        # ------------------------------------------------------
        # Features
        #
        # IMPORTANT:
        # These MUST be exactly the same features
        # used during Nutrition Model Training.
        # ------------------------------------------------------

        X = df[
            [
                "Caloric Value",
                "Fat",
                "Carbohydrates",
                "Sugars",
                "Protein",
                "Dietary Fiber"
            ]
        ]

        # ------------------------------------------------------
        # Target
        # ------------------------------------------------------

        y = df[
            "Nutrition Density"
        ]

        # ------------------------------------------------------
        # Convert numeric values
        # ------------------------------------------------------

        X = X.apply(
            pd.to_numeric,
            errors="coerce"
        )

        y = pd.to_numeric(
            y,
            errors="coerce"
        )

        # ------------------------------------------------------
        # Remove invalid rows
        # ------------------------------------------------------

        valid_rows = (
            X.notna().all(axis=1)
            & y.notna()
        )

        X = X.loc[
            valid_rows
        ]

        y = y.loc[
            valid_rows
        ]

        # ------------------------------------------------------
        # Train / Test Split
        # ------------------------------------------------------

        X_train, X_test, y_train, y_test = train_test_split(

            X,
            y,

            test_size=0.20,

            random_state=42
        )

        # ------------------------------------------------------
        # Load trained nutrition model
        # ------------------------------------------------------

        try:

            model = joblib.load(
                "models/nutrition_model.pkl"
            )

        except Exception as e:

            print("===================================")
            print("NUTRITION MODEL LOAD ERROR")
            print("===================================")

            print(e)

            print("===================================")

            return render_template(

                "admin/model_evaluation.html",

                dataset="Nutrition Dataset",

                algorithm="Random Forest Regressor",

                model_status="Model Not Found",

                total_records=len(df),

                accuracy="-",
                precision="-",
                recall="-",
                f1_score="-",

                r2_score="-",
                mae="-",
                rmse="-",

                split="80% / 20%"
            )

        # ------------------------------------------------------
        # Prediction
        # ------------------------------------------------------

        predictions = model.predict(
            X_test
        )

        # ------------------------------------------------------
        # Evaluation
        # ------------------------------------------------------

        r2 = r2_score(
            y_test,
            predictions
        )

        mae = mean_absolute_error(
            y_test,
            predictions
        )

        mse = mean_squared_error(
            y_test,
            predictions
        )

        rmse = mse ** 0.5

        # ------------------------------------------------------
        # Print Results
        # ------------------------------------------------------

        print("===================================")
        print("NUTRITION MODEL EVALUATION")
        print("===================================")

        print(
            "R2 Score:",
            round(r2, 3)
        )

        print(
            "MAE     :",
            round(mae, 3)
        )

        print(
            "RMSE    :",
            round(rmse, 3)
        )

        print("===================================")

        # ------------------------------------------------------
        # Display Results
        # ------------------------------------------------------

        return render_template(

            "admin/model_evaluation.html",

            dataset="Nutrition Dataset",

            algorithm="Random Forest Regressor",

            model_status="Evaluated",

            total_records=len(df),

            accuracy="-",

            precision="-",

            recall="-",

            f1_score="-",

            r2_score=round(
                r2,
                3
            ),

            mae=round(
                mae,
                3
            ),

            rmse=round(
                rmse,
                3
            ),

            split="80% / 20%"
        )
@app.route('/admin/ai-predictions')
def ai_predictions():

    return render_template(
        "admin/ai_predictions.html",
        dataset="Foods Dataset",
        model_name="Latest Trained Model",
        prediction_status="Waiting",
        prediction_result="-"
    )
    

@app.route('/admin/ai-predictions/run', methods=['POST'])
def predict_ai():

    # Load trained model
    model = joblib.load("models/foods_model.pkl")

    # Read input values
    num_ingredients = float(request.form["num_ingredients"])
    calories = float(request.form["calories"])
    prep_time = float(request.form["prep_time"])
    protein = float(request.form["protein"])
    fat = float(request.form["fat"])
    carbs = float(request.form["carbs"])

    vegan = int(request.form["vegan"])
    vegetarian = int(request.form["vegetarian"])
    keto = int(request.form["keto"])
    paleo = int(request.form["paleo"])
    gluten_free = int(request.form["gluten_free"])
    mediterranean = int(request.form["mediterranean"])

    # Rule-based prediction
    if calories <= 500 and protein >= 15 and fat <= 20:
        result = "Healthy Food ✅"
    else:
        result = "Not Healthy ❌"

    # Save prediction log
    try:
        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO prediction_logs
            (dataset, prediction_result, prediction_value)
            VALUES (%s, %s, %s)
        """, (
            "Foods Dataset",
            result,
            1 if result == "Healthy Food ✅" else 0
        ))

        conn.commit()

        cur.close()
        conn.close()

        print("Prediction log saved successfully!")

    except Exception as e:
        print("Database Error:", e)

    return render_template(
        "admin/ai_predictions.html",
        dataset="Foods Dataset",
        model_name="Latest Trained Model",
        prediction_status="Completed",
        prediction_result=result
    )
@app.route('/admin/prediction-logs')
def prediction_logs():

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT id,
               dataset,
               prediction_result,
               prediction_value,
               created_at
        FROM prediction_logs
        ORDER BY id DESC
    """)

    logs = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "admin/prediction_logs.html",
        logs=logs
    )
@app.route('/admin/nutrition-prediction/run', methods=['POST'])
def predict_nutrition():

    # Load trained nutrition model
    model = joblib.load("models/nutrition_model.pkl")

    # Get input values
    calories = float(request.form["calories"])
    protein = float(request.form["protein"])
    fat = float(request.form["fat"])
    carbs = float(request.form["carbs"])
    sugar = float(request.form["sugar"])
    fiber = float(request.form["fiber"])

    # Create input for prediction
    input_data = [[
        calories,
        protein,
        fat,
        carbs,
        sugar,
        fiber
    ]]

    # Predict Nutrition Density
    prediction = model.predict(input_data)[0]

    return render_template(
        "admin/ai_predictions.html",
        dataset="Nutrition Dataset",
        model_name="Latest Trained Model",
        prediction_status="Completed",
        prediction_result=round(prediction, 2)
    )




@app.route('/admin/import-dataset')
def import_dataset():
    return render_template('admin/import_dataset.html')
@app.route('/admin/upload-dataset', methods=['POST'])
@app.route('/admin/upload-dataset', methods=['POST'])
def upload_dataset():

    file = request.files['dataset']
    dataset_type = request.form['dataset_type']

    # No file selected
    if file.filename == '':
        return "❌ Please select a CSV file."

    # Only CSV allowed
    if not file.filename.endswith('.csv'):
        return "❌ Only CSV files are allowed."

    filename = secure_filename(file.filename)

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    file.save(filepath)

    return f"✅ {filename} uploaded successfully!"

@app.route('/admin/reports')
def reports():

    conn = get_connection()
    cur = conn.cursor()

    # Total Predictions
    cur.execute("SELECT COUNT(*) FROM prediction_logs")
    total_predictions = cur.fetchone()[0]

    # Healthy Predictions
    cur.execute("""
        SELECT COUNT(*)
        FROM prediction_logs
        WHERE prediction_result = 'Healthy Food ✅'
    """)
    healthy = cur.fetchone()[0]

    # Not Healthy Predictions
    cur.execute("""
        SELECT COUNT(*)
        FROM prediction_logs
        WHERE prediction_result = 'Not Healthy ❌'
    """)
    unhealthy = cur.fetchone()[0]

    # Average Prediction Value
    cur.execute("""
        SELECT AVG(prediction_value)
        FROM prediction_logs
    """)
    avg_prediction = cur.fetchone()[0]

    if avg_prediction is None:
        avg_prediction = 0

    print("Healthy =", healthy)
    print("Unhealthy =", unhealthy)

    cur.close()
    conn.close()

    return render_template(
        "admin/reports.html",
        total_predictions=total_predictions,
        healthy=healthy,
        unhealthy=unhealthy,
        avg_prediction=round(avg_prediction, 2)
    )
@app.route('/admin/recommendation', methods=['GET', 'POST'])
def recommendation():

    conn = get_connection()
    cur = conn.cursor()

    # Dashboard Statistics
    cur.execute("SELECT COUNT(*) FROM foods")
    total_foods = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM foods WHERE is_healthy = 1")
    healthy_foods = cur.fetchone()[0]

    recommendations = []
    recommended = 0
    diet_type = "All"

    if request.method == "POST":

        diet = request.form.get("diet")
        calories = request.form.get("calories")
        protein = request.form.get("protein")
        healthy = request.form.get("healthy")

        query = """
            SELECT meal_name,
                   calories,
                   protein,
                   fat,
                   carbs,
                   is_healthy
            FROM foods
            WHERE 1=1
        """

        params = []

        if diet != "all":
            query += f" AND {diet} = 1"

        if calories: 
            cal_value = float(calories) / 1000
            query += " AND calories <= %s"
            params.append(cal_value)
            
            
            if protein:
                protein_value = float(protein) / 100
                query += " AND protein >= %s"
                params.append(protein_value)

        if healthy == "1":
            query += " AND is_healthy = 1"

        cur.execute(query, params)
        recommendations = cur.fetchall()

        recommended = len(recommendations)
        diet_type = diet.capitalize()

    cur.close()
    conn.close()

    return render_template(
        "admin/recommendations.html",   # <-- Use your actual filename
        total_foods=total_foods,
        healthy_foods=healthy_foods,
        recommended=recommended,
        diet_type=diet_type,
        recommendations=recommendations,
        total_nutrition=0,
        nutrition_found=0,
        nutrition_type="-",
        max_calories="-",
        nutrition_recommendations=[]
    )
@app.route('/admin/recommend-food', methods=['POST'])
def recommend_food():

    return render_template(
        "admin/recommendations.html",
        active_tab="food",
        total_foods=0,
        healthy_foods=0,
        recommended=0,
        diet_type="All",
        recommendations=[]
    )
@app.route('/admin/recommend-nutrition', methods=['POST'])
def recommend_nutrition():

    conn = get_connection()
    cur = conn.cursor()


    calories = request.form.get("calories")
    protein = request.form.get("protein")
    fat = request.form.get("fat")
    carbs = request.form.get("carbs")
    sugar = request.form.get("sugar")
    fiber = request.form.get("fiber")


    query = """
        SELECT
            food,
            caloric_value,
            protein,
            fat,
            carbohydrates,
            sugars,
            dietary_fiber,
            nutrition_density
        FROM nutrition_data
        WHERE 1=1
    """


    params = []


    if calories:
        query += " AND caloric_value <= %s"
        params.append(float(calories))


    if protein:
        query += " AND protein >= %s"
        params.append(float(protein))


    if fat:
        query += " AND fat <= %s"
        params.append(float(fat))


    if carbs:
        query += " AND carbohydrates <= %s"
        params.append(float(carbs))


    if sugar:
        query += " AND sugars <= %s"
        params.append(float(sugar))


    if fiber:
        query += " AND dietary_fiber >= %s"
        params.append(float(fiber))


    cur.execute(query, params)

    nutrition_recommendations = cur.fetchall()


    cur.close()
    conn.close()


    return render_template(
    "admin/recommendations.html",

    active_tab="nutrition",

    total_foods=0,
    healthy_foods=0,

    recommended=0,

    diet_type="Nutrition",

    recommendations=[],

    nutrition_recommendations=nutrition_recommendations,

    nutrition_found=len(nutrition_recommendations),

    nutrition_type="Custom Nutrition",

    max_calories=calories
    
)
@app.route('/admin/settings')
def admin_settings():
    return render_template('admin/admin_settings.html')
@app.route('/edit_food/<int:food_id>')
def edit_food(food_id):
    return f"Edit Food {food_id}"


@app.route('/delete_food/<int:food_id>')
def delete_food(food_id):
    return f"Delete Food {food_id}"

# Notifications
@app.route('/admin/notifications')
def admin_notifications():
    return render_template('admin/notifications.html')
@app.route('/admin/category/<category_name>')
def view_category(category_name):

    conn = get_connection()
    cur = conn.cursor()

    if category_name == "Vegan":
        cur.execute("SELECT * FROM foods WHERE vegan = 1")

    elif category_name == "Vegetarian":
        cur.execute("SELECT * FROM foods WHERE vegetarian = 1")

    elif category_name == "Keto":
        cur.execute("SELECT * FROM foods WHERE keto = 1")

    elif category_name == "Paleo":
        cur.execute("SELECT * FROM foods WHERE paleo = 1")

    elif category_name == "Gluten-Free":
        cur.execute("SELECT * FROM foods WHERE gluten_free = 1")

    elif category_name == "High Protein":
        cur.execute("SELECT * FROM foods WHERE protein >= 20")

    elif category_name == "Low Carb":
        cur.execute("SELECT * FROM foods WHERE carbs <= 20")

    elif category_name == "Healthy Foods":
        cur.execute("SELECT * FROM foods WHERE is_healthy = 1")

    else:
        cur.execute("SELECT * FROM foods")

    foods = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        'admin/view_category.html',
        foods=foods,
        category_name=category_name
    )

@app.route('/admin/delete-category/<int:category_id>')
def delete_category(category_id):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM categories WHERE id=%s",
        (category_id,)
    )

    conn.commit()

    cur.close()
    conn.close()

    return redirect(url_for('admin_categories'))
@app.route('/admin/plan-reviews')
@admin_required
def admin_plan_reviews():

    conn = None
    cursor = None

    try:

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                pr.review_id,
                pr.user_id,
                u.name,
                u.email,
                pr.goal,
                pr.diet_preference,
                pr.cuisine,
                pr.rating,
                pr.plan_worked,
                pr.duration_followed,
                pr.before_weight,
                pr.current_weight,
                pr.review_message,
                pr.status,
                pr.created_at
            FROM plan_reviews pr
            JOIN users u
                ON pr.user_id = u.user_id
            ORDER BY pr.created_at DESC
        """)

        reviews = cursor.fetchall()

        return render_template(
            'admin/admin_plan_reviews.html',
            reviews=reviews
        )

    except Exception as e:

        print("ADMIN PLAN REVIEWS ERROR:", e)

        if conn:
            conn.rollback()

        flash('Unable to load plan reviews.', 'error')

        return redirect(url_for('admin_dashboard'))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()

@app.route('/admin/plan-reviews/update-status/<int:review_id>', methods=['POST'])
@admin_required
def admin_update_review_status(review_id):

    conn = None
    cursor = None

    try:

        status = request.form.get('status', '').strip().lower()

        # Allow only these statuses
        if status not in ['pending', 'approved', 'rejected']:
            flash('Invalid review status.', 'error')
            return redirect(url_for('admin_plan_reviews'))

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE plan_reviews
            SET status = %s
            WHERE review_id = %s
        """, (status, review_id))

        conn.commit()

        flash('Review status updated successfully.', 'success')

        return redirect(url_for('admin_plan_reviews'))

    except Exception as e:

        print("ADMIN UPDATE REVIEW STATUS ERROR:", e)

        if conn:
            conn.rollback()

        flash('Unable to update review status.', 'error')

        return redirect(url_for('admin_plan_reviews'))

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()
    
if __name__ == '__main__':
    app.run(debug=True)
