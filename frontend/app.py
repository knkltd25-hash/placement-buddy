import streamlit as st
import requests
import os
import csv
import speech_recognition as sr
from audio_recorder_streamlit import audio_recorder
import io
from pydub import AudioSegment

API_URL = os.getenv("API_URL", "http://localhost:8001")

st.set_page_config(page_title="Interview Chatbot", layout="centered")

# CSV file for user storage
USER_CSV = "users.csv"

def speech_to_text(audio_bytes):
    """Convert audio bytes to text using speech recognition"""
    try:
        # Convert audio bytes to AudioSegment
        audio = AudioSegment.from_file(io.BytesIO(audio_bytes))
        
        # Export as wav for speech recognition
        wav_io = io.BytesIO()
        audio.export(wav_io, format="wav")
        wav_io.seek(0)
        
        # Use speech recognition
        r = sr.Recognizer()
        with sr.AudioFile(wav_io) as source:
            audio_data = r.record(source)
            text = r.recognize_google(audio_data)
            return text
    except Exception as e:
        st.error(f"Speech recognition failed: {e}")
        return None

def save_user(username, password):
    with open(USER_CSV, "a", newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([username, password])

def user_exists(username):
    if not os.path.exists(USER_CSV):
        return False
    with open(USER_CSV, newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        return any(row[0] == username for row in reader)

def signup():
    st.subheader("Sign Up")
    username = st.text_input("Username", key="signup_user")
    password = st.text_input("Password", type="password", key="signup_pass")
    if st.button("Sign Up"):
        if user_exists(username):
            st.error("Username already exists.")
        else:
            save_user(username, password)
            st.success("Signup successful! Please login.")

def login():
    st.subheader("Login")
    username = st.text_input("Username", key="login_user")
    password = st.text_input("Password", type="password", key="login_pass")
    if st.button("Login"):
        # Check CSV for user
        if not user_exists(username):
            st.error("User does not exist. Please sign up.")
            return None, None
        with open(USER_CSV, newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if row[0] == username and row[1] == password:
                    # Authenticate with backend
                    resp = requests.post(f"{API_URL}/token", data={"username": username, "password": password})
                    if resp.status_code == 200:
                        token = resp.json()["access_token"]
                        st.session_state["token"] = token
                        st.session_state["username"] = username
                        st.success("Login successful!")
                        st.rerun()  # Force rerun to show the next screen
                        return token, username
                    else:
                        st.error("Backend authentication failed.")
                        return None, None
            st.error("Incorrect password.")
        return None, None
    return None, None

def main():
    st.title("Interview Chatbot")
    if "token" not in st.session_state:
        tab1, tab2 = st.tabs(["Login", "Sign Up"])
        with tab1:
            login()
        with tab2:
            signup()
        return
    token = st.session_state["token"]
    username = st.session_state["username"]
    st.write(f"Welcome, {username}!")
    if st.button("Logout"):
        requests.post(f"{API_URL}/logout", headers={"Authorization": f"Bearer {token}"})
        st.session_state.clear()
        st.rerun()
    # Get domains
    resp = requests.get(f"{API_URL}/domains", headers={"Authorization": f"Bearer {token}"})
    if resp.status_code != 200:
        st.error("Failed to fetch domains.")
        return
    domains = resp.json()["domains"]
    domain = st.selectbox("Select Domain", domains)
    if st.button("Start Interview"):
        resp = requests.post(f"{API_URL}/start", json={"domain": domain}, headers={"Authorization": f"Bearer {token}"})
        if resp.status_code == 200:
            st.session_state["session_id"] = resp.json()["session_id"]
            st.session_state["question"] = resp.json()["question"]
            st.session_state["chat"] = [("bot", resp.json()["question"])]
        else:
            st.error("Failed to start interview.")
    if "session_id" in st.session_state:
        st.subheader("Chat")
        for sender, msg in st.session_state["chat"]:
            if sender == "bot":
                st.markdown(f"**Bot:** {msg}")
            else:
                st.markdown(f"**You:** {msg}")
        
        # Voice and text input section
        answer = st.text_input("Your answer (type below)", key="answer")
        
        st.write("**Or use voice input:**")
        
        # Simple audio recorder without start/stop buttons
        audio_bytes = audio_recorder(
            text="Click to record",
            recording_color="#ff0000",
            neutral_color="#1f77b4",
            icon_name="microphone",
            icon_size="1x",
            key="voice_recorder"
        )
        
        # Process audio immediately when available
        if audio_bytes:
            st.write("🎤 Processing audio...")
            try:
                voice_text = speech_to_text(audio_bytes)
                if voice_text:
                    st.success(f"✅ Voice recognized: **{voice_text}**")
                    # Auto-fill the text input with voice text
                    st.session_state["voice_answer"] = voice_text
                else:
                    st.error("❌ Could not understand speech. Please try again.")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
        
        # Use voice text if available, otherwise use typed text
        final_answer = st.session_state.get("voice_answer", "") or answer
        
        # Show what will be sent
        if final_answer:
            st.info(f"📝 Ready to send: {final_answer}")
        
        # Clear voice answer button
        if st.session_state.get("voice_answer"):
            if st.button("🗑️ Clear voice input"):
                del st.session_state["voice_answer"]
                st.rerun()
        
        if st.button("Send") and final_answer:
            st.session_state["chat"].append(("user", final_answer))
            # Clear voice answer after sending
            if "voice_answer" in st.session_state:
                del st.session_state["voice_answer"]
            resp = requests.post(f"{API_URL}/next", json={"session_id": st.session_state["session_id"], "answer": final_answer}, headers={"Authorization": f"Bearer {token}"})
            if resp.status_code == 200:
                suggestion = resp.json()["suggestion"]
                next_q = resp.json()["next_question"]
                done = resp.json()["done"]
                st.session_state["chat"].append(("bot", f"Suggestion: {suggestion}"))
                if next_q:
                    st.session_state["chat"].append(("bot", next_q))
                    st.session_state["question"] = next_q
                else:
                    st.session_state["chat"].append(("bot", "Interview finished!"))
                    del st.session_state["session_id"]
                    del st.session_state["question"]
            else:
                st.error("Failed to get next question.")

if __name__ == "__main__":
    main()
