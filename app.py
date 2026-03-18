import streamlit as st
import firebase_admin
from firebase_admin import credentials, auth, firestore
from datetime import datetime
import os
import json

# --- CONFIGURATION ---
# Path to your Firebase Admin SDK JSON key file
FIREBASE_KEY_PATH = "firebase_config.json"

# --- FIREBASE INITIALIZATION ---
def initialize_firebase():
    """Initializes Firebase Admin SDK if not already initialized."""
    if not firebase_admin._apps:
        if os.path.exists(FIREBASE_KEY_PATH):
            try:
                cred = credentials.Certificate(FIREBASE_KEY_PATH)
                firebase_admin.initialize_app(cred)
            except Exception as e:
                st.error(f"Error initializing Firebase: {e}")
        else:
            st.error(f"Firebase key file not found at {FIREBASE_KEY_PATH}. Please follow the setup instructions.")

# Initialize Firebase on app start
initialize_firebase()

# --- FIRESTORE CLIENT ---
def get_db():
    """Returns a Firestore client instance."""
    try:
        return firestore.client()
    except Exception:
        return None

# --- AUTHENTICATION LOGIC ---
def signup_user(email, password):
    """Creates a new user in Firebase Authentication."""
    try:
        user = auth.create_user(email=email, password=password)
        st.success(f"Successfully created account for: {user.email}")
    except Exception as e:
        st.error(f"Signup failed: {e}")

def login_user(email):
    """
    Simulated login: Checks if the user exists in Firebase Auth.
    Admin SDK cannot verify passwords directly; normally this happens on the client side.
    """
    try:
        user = auth.get_user_by_email(email)
        st.session_state["logged_in"] = True
        st.session_state["user_email"] = email
        st.success(f"Welcome back, {email}!")
    except Exception:
        st.error("Login failed: User not found. Please sign up first.")

# --- DATA OPERATIONS ---
def save_to_firestore(email, content):
    """Saves text data to the 'testData' Firestore collection."""
    db = get_db()
    if not db:
        st.error("Database connection missing.")
        return

    try:
        db.collection("testData").add({
            "user_email": email,
            "content": content,
            "timestamp": datetime.now()
        })
        st.success("Data saved successfully!")
    except Exception as e:
        st.error(f"Error saving data: {e}")

def get_all_data():
    """Retrieves all documents from 'testData' collection ordered by timestamp."""
    db = get_db()
    if not db:
        return []
    
    try:
        docs = db.collection("testData").order_by("timestamp", direction=firestore.Query.DESCENDING).get()
        return [{"id": doc.id, **doc.to_dict()} for doc in docs]
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return []

def delete_data(doc_id):
    """Deletes a specific entry from Firestore."""
    db = get_db()
    if not db: return
    try:
        db.collection("testData").document(doc_id).delete()
        st.rerun()
    except Exception as e:
        st.error(f"Error deleting entry: {e}")

# --- STREAMLIT UI ---
def main():
    st.set_page_config(page_title="Firebase + Streamlit Demo", layout="wide")
    st.title("🔥 Firebase Admin SDK + Streamlit App")
    st.markdown("---")

    # Initialize Session State
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False

    # --- SIDEBAR / AUTH SECTION ---
    with st.sidebar:
        st.header("🔐 Authentication")
        if not st.session_state["logged_in"]:
            auth_mode = st.radio("Choose Mode", ["Login", "Sign Up"])
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")

            if auth_mode == "Sign Up":
                if st.button("Create Account"):
                    if email and password:
                        signup_user(email, password)
                    else:
                        st.warning("Please enter both email and password.")
            else:
                if st.button("Simulated Login"):
                    if email:
                        login_user(email)
                    else:
                        st.warning("Please enter an email.")
        else:
            st.write(f"Logged in as: **{st.session_state['user_email']}**")
            if st.button("Logout"):
                st.session_state["logged_in"] = False
                st.session_state["user_email"] = None
                st.rerun()

    # --- MAIN CONTENT ---
    if st.session_state["logged_in"]:
        col1, col2 = st.columns([1, 1])

        # --- DATA INPUT SECTION ---
        with col1:
            st.header("📥 Submit New Data")
            with st.form("input_form", clear_on_submit=True):
                user_text = st.text_area("Enter your message to Firestore:", placeholder="Type something here...")
                submitted = st.form_submit_button("Save to Firebase")
                
                if submitted:
                    if user_text.strip():
                        save_to_firestore(st.session_state["user_email"], user_text)
                    else:
                        st.warning("Message cannot be empty!")

        # --- DATA DISPLAY SECTION ---
        with col2:
            st.header("📊 Stored Data (Real-time)")
            data_entries = get_all_data()

            if not data_entries:
                st.info("No data found in Firestore.")
            else:
                for entry in data_entries:
                    with st.expander(f"Entry from {entry.get('user_email')} - {entry.get('timestamp').strftime('%Y-%m-%d %H:%M')}"):
                        st.write(entry.get("content"))
                        # Extra bonus: Delete functionality
                        if st.button("Delete this entry", key=entry["id"]):
                            delete_data(entry["id"])
    else:
        st.info("Please login or sign up from the sidebar to interact with the database.")
        st.warning("Note: This app uses Firebase Admin SDK. 'Simulated Login' checks if the user exists in Firebase Auth (password verification is a client-side feature).")

if __name__ == "__main__":
    main()
