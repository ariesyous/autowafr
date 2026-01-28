"""
Login Page - User authentication and registration
"""

import streamlit as st
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))
# Add web to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from auth import login, register, is_authenticated, logout, is_registration_enabled

st.set_page_config(
    page_title="Login - autowafr",
    page_icon="🔐",
    layout="centered",
)

# If already authenticated, show option to go to main app
if is_authenticated():
    st.title("Welcome Back!")
    st.success(f"You are logged in as **{st.session_state.user_name}**")

    col1, col2 = st.columns(2)
    with col1:
        st.page_link("app.py", label="Go to Dashboard", icon="🏠")
    with col2:
        if st.button("Logout"):
            logout()
            st.rerun()
    st.stop()

# Login/Registration page
st.title("🔐 autowafr Login")

tab1, tab2 = st.tabs(["Login", "Register"])

with tab1:
    st.subheader("Login to your account")

    with st.form("login_form"):
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        submit = st.form_submit_button("Login", type="primary")

        if submit:
            if not email or not password:
                st.error("Please enter both email and password")
            else:
                user = login(email, password)
                if user:
                    st.success("Login successful!")
                    st.rerun()
                else:
                    st.error("Invalid email or password")

with tab2:
    st.subheader("Create a new account")

    if not is_registration_enabled():
        st.warning("Registration is disabled. Contact an administrator for access.")
    else:
        with st.form("register_form"):
            reg_code = st.text_input("Registration Code", type="password", key="reg_code",
                                      help="Required code to register")
            reg_name = st.text_input("Full Name (optional)", key="reg_name")
            reg_email = st.text_input("Email", key="reg_email")
            reg_password = st.text_input("Password", type="password", key="reg_password",
                                          help="Minimum 8 characters")
            reg_confirm = st.text_input("Confirm Password", type="password", key="reg_confirm")
            reg_submit = st.form_submit_button("Create Account", type="primary")

            if reg_submit:
                if not reg_code:
                    st.error("Registration code is required")
                elif not reg_email or not reg_password:
                    st.error("Please enter email and password")
                elif reg_password != reg_confirm:
                    st.error("Passwords do not match")
                elif len(reg_password) < 8:
                    st.error("Password must be at least 8 characters")
                else:
                    user, error = register(reg_email, reg_password, reg_name or None, reg_code)
                    if user:
                        st.success("Account created! Please log in.")
                    else:
                        st.error(error or "Registration failed")

# Info box
st.divider()
st.info("""
**autowafr** automates AWS Well-Architected Reviews by analyzing meeting transcripts.

Create an account to:
- Upload and store transcripts
- Run Well-Architected Framework analyses
- View analysis history
- Download professional reports
""")
