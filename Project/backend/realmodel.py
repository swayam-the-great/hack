import os
import datetime
import requests
from twilio.rest import Client
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("VISUAL_CROSSING_API_KEY")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_NUMBER = os.getenv("TWILIO_NUMBER")

client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

def send_sms(to_number: str, message: str) -> bool:
    try:
        msg = client.messages.create(
            body=message,
            from_=TWILIO_NUMBER,
            to=to_number
        )
        print(f"✅ SMS sent! SID: {msg.sid}")
        return True
    except Exception as e:
        print(f"❌ Failed to send SMS: {e}")
        return False

def check_irrigation(location: str) -> bool:
    base_url = "https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline"
    url = f"{base_url}/{location}?key={API_KEY}&include=days&unitGroup=metric&elements=datetime,precip"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        print(f"❌ Weather API error: {e}")
        return False

    days = data.get("days", [])
    today = datetime.date.today()
    last_10_days = [d for d in days if datetime.date.fromisoformat(d["datetime"]) <= today][-10:]
    if not last_10_days:
        return False

    no_rain = all(d.get("precip",0)<1 for d in last_10_days)
    return no_rain

def run_model(location: str, phone_number: str=None, send_sms_flag: bool=False):
    notifications = []
    irrigation_needed = check_irrigation(location)
    if irrigation_needed:
        message_irrigation = f"💧 Irrigation Alert: No rain in last 10 days at {location}. Consider irrigating crops."
        if send_sms_flag and phone_number:
            send_sms(phone_number, message_irrigation)
    else:
        message_irrigation = f"✅ Irrigation not required. Recent rain sufficient at {location}."

    notifications.append({
        "id": "3",
        "type": "irrigation",
        "priority": "high" if irrigation_needed else "low",
        "title": "Irrigation Alert",
        "message": message_irrigation,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "actionRequired": irrigation_needed,
        "isRead": False
    })
    return notifications
