import streamlit as st
import json
import bcrypt
import os
from datetime import datetime
import time

USERS_FILE = os.path.join(os.path.dirname(__file__), 'users.json')

def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    try:
        with open(USERS_FILE, 'r') as f:
            return json.load(f)
    except:
        return {}

def check_password(email, password):
    users = load_users()
    if email not in users:
        return False, "User not found"
    
    user = users[email]
    
    # Check expiration
    if user.get('expiration'):
        exp_date = datetime.strptime(user['expiration'], '%Y-%m-%d')
        if datetime.now() > exp_date:
            return False, "Account expired"
            
    if not user.get('active', True):
        return False, "Account disabled"

    stored_hash = user['password_hash'].encode('utf-8')
    if bcrypt.checkpw(password.encode('utf-8'), stored_hash):
        return True, "Success"
    
    return False, "Invalid password"

def login_form():
    """Renders the login form and handles authentication"""
    
    # Center the login form
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("""
            <div style='text-align: center; margin-bottom: 2rem;'>
                <h1 style='font-family: "Inter", sans-serif; font-weight: 800; letter-spacing: -0.04em;'>
                    ALPHANATT<br>
                    <span style='background: linear-gradient(to right, #67e8f9, #c084fc); -webkit-background-clip: text; -webkit-text-fill-color: transparent;'>TERMINAL</span>
                </h1>
                <p style='color: #94a3b8; font-size: 0.9rem; letter-spacing: 0.1em; text-transform: uppercase; font-weight: 600;'>Restricted Access</p>
            </div>
        """, unsafe_allow_html=True)
        
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Sign In", use_container_width=True)
            
            if submit:
                if not email or not password:
                    st.error("Please enter both email and password")
                    return
                    
                is_valid, msg = check_password(email, password)
                
                if is_valid:
                    st.session_state['authenticated'] = True
                    st.session_state['user_email'] = email
                    st.success("Login successful!")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error(msg)

def require_auth():
    """
    Main authentication guard.
    Call this at the top of every page.
    """
    if 'authenticated' not in st.session_state:
        st.session_state['authenticated'] = False
        
    if not st.session_state['authenticated']:
        login_form()
        st.stop()  # Stop execution of the rest of the page
