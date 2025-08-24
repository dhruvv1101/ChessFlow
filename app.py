import streamlit as st
import base64
import subprocess
import database as db  # <-- your sqlite helper file

# === Background setup ===
def set_bg(png_file):
    with open(png_file, "rb") as f:
        data = f.read()
    encoded = base64.b64encode(data).decode()
    css = f"""
    <style>
    .stApp {{
        background-image: url("data:image/png;base64,{encoded}");
        background-size: cover;
        background-position: center;
    }}
    .title-text, .login-text, label, .stMarkdown p {{
        color: white !important;  
        font-weight: bold;
        -webkit-text-stroke: 1px black;
        text-shadow: 1px 1px 2px black;
    }}
    .stButton>button {{
        background-color: #5BBC2E !important;
        color: white !important;
        border-radius: 8px;
        font-weight: bold;
    }}
    label {{
        font-size: 2rem !important;
        font-weight: bold !important;
        color: white !important;
        -webkit-text-stroke: 0.5px black;
        text-shadow: 1px 1px 2px black;
    }}
    .welcome-text {{
        font-size: 2rem !important;
        font-weight: bold !important;
        color: white !important;
        -webkit-text-stroke: 1px black;
        text-shadow: 1px 1px 2px black;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


# === Apply background ===
set_bg("assets/this.jpeg")


# === Initialize DB ===
db.init_db("data/users.db")  

# === Session state init ===
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None
if "played" not in st.session_state:
    st.session_state.played = False   # track if Play button was clicked

# === Sidebar ===
st.sidebar.title("🔑 Authentication")
auth_choice = st.sidebar.selectbox("Choose an option:", ["Login", "Sign Up", "Logout"])

# === Title ===
st.markdown('<h1 class="title-text">♟ Chess Dashboard</h1>', unsafe_allow_html=True)

# === Authentication logic ===
if auth_choice == "Login" and not st.session_state.logged_in:
    st.markdown('<h3 class="login-text">Login to Your Account</h3>', unsafe_allow_html=True)
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        user = db.login_user(username, password)
        if user:
            st.success("Login Successful ✅")
            st.session_state.logged_in = True
            st.session_state.username = username
            st.rerun()  # refresh UI to show Play option
        else:
            st.error("Invalid credentials ❌")

elif auth_choice == "Sign Up" and not st.session_state.logged_in:
    st.markdown('<h3 class="login-text">Create a New Account</h3>', unsafe_allow_html=True)
    new_user = st.text_input("New Username")
    new_pass = st.text_input("New Password", type="password")
    confirm_pass = st.text_input("Confirm Password", type="password")

    if st.button("Sign Up"):
        if new_pass == confirm_pass and new_user.strip() != "":
            result = db.add_user(new_user, new_pass, profile="standard")
            if "successfully" in result:
                st.success("Account Created 🎉 You can now login!")
            else:
                st.error(result)
        else:
            st.error("Passwords do not match ❌")

elif auth_choice == "Logout":
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.played = False
    st.success("You have been logged out!")

# === If logged in → show Play option ===
if st.session_state.logged_in:
    welcome_text = f'<label class="welcome-text">Welcome, {st.session_state.username} 🎉</label>'
    st.markdown(welcome_text, unsafe_allow_html=True)

    if st.button("▶ Play"):
        st.success("Launching game...")
        subprocess.Popen(["python3", "run_b.py"])
        st.session_state.played = True   # mark that Play was clicked

    # === Show Analyze button only after Play ===
    if st.session_state.played:
       if st.button("🔍 Analyze"):
            st.success("Analyzing game...")

            # Run board.py (if it sets up something, keep it)
            subprocess.run(["python3", "board.py"])   

            # Replace analyze.py with fen_gen.py
            subprocess.run(["python3", "fen_gen.py"])  

            # === Load and show JSON file ===
            import json, os

            json_file = "chess_analysis.json"   # make sure fen_gen.py saves here
            if os.path.exists(json_file):
                with open(json_file, "r") as f:
                    data = json.load(f)

                st.subheader("Generated Analysis (FEN + Moves)")
                st.json(data)   # Streamlit pretty JSON viewer
            else:
                st.error("❌ JSON file not found. Check fen_gen.py output.")
      
