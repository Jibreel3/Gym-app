import streamlit as st
import pandas as pd
import json
import os
import calendar
from datetime import datetime

# --- Configuration & Styling ---
st.set_page_config(page_title="Gym Log", page_icon="💪", layout="centered")

# Custom CSS for a more "App-like" feel
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stButton>button { width: 100%; border-radius: 12px; height: 3em; font-weight: bold; }
    .metric-card {
        background-color: white;
        padding: 20px;
        border-radius: 15px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        text-align: center;
        border: 1px solid #eee;
    }
    .exercise-block {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 12px;
        margin-bottom: 10px;
        border-left: 5px solid #007bff;
    }
    .calendar-day {
        text-align: center;
        padding: 10px;
        border-radius: 8px;
        margin: 2px;
        background-color: #f0f2f6;
        font-weight: bold;
    }
    .calendar-workout {
        background-color: #2e7d32 !important;
        color: white !important;
    }
    .calendar-header {
        text-align: center;
        font-weight: bold;
        color: #555;
        padding-bottom: 5px;
    }
    </style>
    """, unsafe_allow_html=True)

# --- Data Management ---
LOG_FILE = "gym_log.json"

def load_data():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r") as f:
            return json.load(f)
    return []

def save_data(logs):
    with open(LOG_FILE, "w") as f:
        json.dump(logs, f, indent=4)

# Initialize Session State
if 'logs' not in st.session_state:
    st.session_state.logs = load_data()

if 'temp_exercises' not in st.session_state:
    st.session_state.temp_exercises = []

# --- Constants ---
EXERCISE_OPTIONS = [
    'Bench Press', 'Squat', 'Deadlift', 'Overhead Press', 
    'Pull Ups', 'Barbell Row', 'Dumbbell Curls', 'Tricep Extension',
    'Leg Press', 'Lateral Raise', 'Plank', 'Running (KM)'
]

# --- Helper Functions ---
def get_workout_dates():
    return {log['date'] for log in st.session_state.logs}

# --- App Logic ---
st.title("💪 Gym Tracker")

tabs = st.tabs(["Dashboard", "Log Workout", "Calendar", "History"])

# --- Tab 1: Dashboard ---
with tabs[0]:
    logs = st.session_state.logs
    total_visits = len(logs)
    
    # Calculate Monthly Stats
    current_month_str = datetime.now().strftime("%Y-%m")
    this_month_visits = sum(1 for log in logs if log['date'].startswith(current_month_str))
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f'<div class="metric-card"><small>Total Visits</small><h2>{total_visits}</h2></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-card"><small>This Month</small><h2>{this_month_visits}</h2></div>', unsafe_allow_html=True)

    st.divider()
    
    # Monthly Progress Chart
    if logs:
        st.subheader("Monthly Progress")
        df_logs = pd.DataFrame(logs)
        df_logs['month'] = df_logs['date'].apply(lambda x: x[:7]) # Get YYYY-MM
        monthly_counts = df_logs.groupby('month').size().reset_index(name='Visits')
        st.bar_chart(monthly_counts.set_index('month'))
        
        st.subheader("Recent Activity")
        for log in logs[:3]:
            with st.expander(f"{log['date']} - {len(log['exercises'])} Exercises"):
                for ex in log['exercises']:
                    st.write(f"**{ex['name']}**: {len(ex['sets'])} sets")
    else:
        st.info("No workouts logged yet. Hit the 'Log Workout' tab to start!")

# --- Tab 2: Log Workout ---
with tabs[1]:
    st.subheader("New Session")
    
    workout_date = st.date_input("Workout Date", datetime.now())
    
    # Add Exercise Interface
    with st.expander("➕ Add Exercise", expanded=True):
        new_ex_name = st.selectbox("Select Exercise", EXERCISE_OPTIONS)
        num_sets = st.number_input("Number of Sets", min_value=1, max_value=10, value=3)
        
        sets_data = []
        cols = st.columns([1, 2, 2])
        cols[0].write("**Set**")
        cols[1].write("**Weight (kg)**")
        cols[2].write("**Reps**")
        
        for i in range(num_sets):
            c1, c2, c3 = st.columns([1, 2, 2])
            c1.markdown(f"<div style='padding-top:10px'>#{i+1}</div>", unsafe_allow_html=True)
            w = c2.text_input(f"W_{i}", key=f"w_{i}", label_visibility="collapsed", placeholder="0")
            r = c3.text_input(f"R_{i}", key=f"r_{i}", label_visibility="collapsed", placeholder="0")
            sets_data.append({"weight": w, "reps": r})
            
        if st.button("Add to Workout"):
            st.session_state.temp_exercises.append({
                "name": new_ex_name,
                "sets": sets_data
            })
            st.rerun()

    # Preview current workout
    if st.session_state.temp_exercises:
        st.divider()
        st.write("### Current Workout Summary")
        for idx, ex in enumerate(st.session_state.temp_exercises):
            st.markdown(f"""
            <div class="exercise-block">
                <strong>{ex['name']}</strong> - {len(ex['sets'])} Sets
            </div>
            """, unsafe_allow_html=True)
        
        if st.button("💾 Save Entire Workout", type="primary"):
            new_log = {
                "date": workout_date.strftime("%Y-%m-%d"),
                "exercises": st.session_state.temp_exercises
            }
            # Prevent duplicate logs for same day if needed, or just allow
            st.session_state.logs.insert(0, new_log)
            # Sort by date descending
            st.session_state.logs.sort(key=lambda x: x['date'], reverse=True)
            save_data(st.session_state.logs)
            st.session_state.temp_exercises = []
            st.success("Workout saved successfully!")
            st.rerun()
            
        if st.button("Clear Draft", font_weight="normal"):
            st.session_state.temp_exercises = []
            st.rerun()

# --- Tab 3: Calendar View ---
with tabs[2]:
    st.subheader("Calendar View")
    
    now = datetime.now()
    view_year = st.selectbox("Year", range(now.year-1, now.year+2), index=1)
    view_month = st.selectbox("Month", range(1, 13), index=now.month-1, format_func=lambda x: calendar.month_name[x])
    
    workout_dates = get_workout_dates()
    cal = calendar.monthcalendar(view_year, view_month)
    
    # Calendar Header
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    cols = st.columns(7)
    for i, day in enumerate(days):
        cols[i].markdown(f'<div class="calendar-header">{day}</div>', unsafe_allow_html=True)
    
    # Calendar Grid
    for week in cal:
        cols = st.columns(7)
        for i, day in enumerate(week):
            if day == 0:
                cols[i].write("")
            else:
                date_str = f"{view_year}-{view_month:02d}-{day:02d}"
                is_workout = date_str in workout_dates
                style_class = "calendar-day calendar-workout" if is_workout else "calendar-day"
                cols[i].markdown(f'<div class="{style_class}">{day}</div>', unsafe_allow_html=True)
    
    st.markdown("---")
    st.markdown("🟢 = Workout Logged")

# --- Tab 4: History ---
with tabs[3]:
    st.subheader("Workout History")
    
    if not st.session_state.logs:
        st.write("Your history is empty.")
    else:
        for idx, log in enumerate(st.session_state.logs):
            with st.container():
                cols = st.columns([4, 1])
                cols[0].markdown(f"#### {log['date']}")
                if cols[1].button("🗑️", key=f"del_{idx}"):
                    st.session_state.logs.pop(idx)
                    save_data(st.session_state.logs)
                    st.rerun()
                
                for ex in log['exercises']:
                    st.markdown(f"**{ex['name']}**")
                    df_sets = pd.DataFrame(ex['sets'])
                    df_sets.index = df_sets.index + 1
                    df_sets.index.name = "Set"
                    st.table(df_sets)
                st.divider()