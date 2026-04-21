import streamlit as st
from utils.auth import sign_in, sign_up, sign_out

st.set_page_config(page_title="Nile Timetable Architect", layout="wide", page_icon="🎓")

# --- Initialize Session State ---
if "user" not in st.session_state:
    st.session_state.user = None

# --- Auth UI ---
def auth_page():
    st.markdown("<h1 style='text-align: center;'>🏛️ Nile Timetable Access</h1>", unsafe_allow_html=True)
    
    choice = st.tabs(["🔐 Sign In", "📝 Create Account"])
    
    with choice[0]:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Login", use_container_width=True):
                res, error = sign_in(email, password)
                if error:
                    st.error(f"Login Failed: {error}")
                else:
                    st.session_state.user = res.user
                    st.success("Login Successful!")
                    st.rerun()

    with choice[1]:
        with st.form("signup_form"):
            new_name = st.text_input("Full Name")
            new_email = st.text_input("Email")
            new_pass = st.text_input("Password", type="password")
            if st.form_submit_button("Sign Up", use_container_width=True):
                res, error = sign_up(new_email, new_pass, new_name)
                if error:
                    st.error(f"Signup Failed: {error}")
                else:
                    st.info("Account created! Please check your email for a verification link (if enabled) then Login.")

# --- Main App Logic ---
if st.session_state.user is None:
    auth_page()
else:
    # This is your previous app.py content
    st.sidebar.write(f"Logged in as: **{st.session_state.user.email}**")
    if st.sidebar.button("Log Out"):
        sign_out()

    st.markdown("""
        <div style="background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%); padding: 40px; border-radius: 15px; color: white;">
            <h1 style='margin:0;'>🏛️ Nile Timetable Architect</h1>
            <p style='margin:0; opacity:0.8;'>Automated M/M/c Discrete-Event Simulation System</p>
        </div>
    """, unsafe_allow_html=True)
    
    st.markdown("### System Dashboard")
    st.info("Welcome back! Use the sidebar to access management modules and run simulations.")
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Current Status")
        st.write("✅ Database Connected")
        st.write("✅ Auth Session Active")
    with col2:
        st.subheader("Quick Links")
        st.write("- Go to 'Room Management' to set up halls.")
        st.write("- Go to 'Simulation' to generate the timetable.")