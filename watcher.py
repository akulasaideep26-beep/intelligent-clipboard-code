import pyperclip
import time
import requests

API_URL = "http://127.0.0.1:5000"

# 🔹 enter your credentials
USERNAME = input("Enter username: ")
PASSWORD = input("Enter password: ")


def login():
    try:
        r = requests.post(f"{API_URL}/api/login", data={"username": USERNAME, "password": PASSWORD})
        if r.status_code == 200 and r.json().get("success"):
            print(f"✅ Logged in as {USERNAME}")
            return r.json().get("user_id")
        else:
            print("❌ Login failed! Check username/password.")
            return None
    except Exception as e:
        print("Error connecting to server:", e)
        return None

def clipboard_watcher(user_id):
    last_clip = ""
    while True:
        clip = pyperclip.paste()
        if clip != last_clip and clip.strip() != "":
            try:
                requests.post(f"{API_URL}/add", data={"content": clip, "user_id": user_id})
                print(f"💾 Saved for user {user_id}: {clip}")
                last_clip = clip
            except Exception as e:
                print("⚠️ Flask not running:", e)
        time.sleep(2)

if __name__ == "__main__":
    user_id = login()
    if user_id:
        clipboard_watcher(user_id)
