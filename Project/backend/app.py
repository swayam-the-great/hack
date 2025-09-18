import os
import pandas as pd
import pickle
import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestRegressor
from dotenv import load_dotenv

from Live_Alerts import rain_alert_for_pesticide, send_sms
from realmodel import run_model

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# =========================
# Soil Prediction Setup
# =========================
df = pd.read_csv(r"C:\Users\Hp\Pictures\Project\backend\All in One DataSetSwayam01cleaned.csv")

def clean_percentage(val):
    if isinstance(val, str) and "%" in val:
        return float(val.replace("%", ""))  
    try:
        return float(val)
    except:
        return None

# Clean percentage values
for col in df.columns:
    if df[col].dtype == object and df[col].astype(str).str.contains("%").any():
        df[col] = df[col].apply(clean_percentage)

cat_cols = ["Address", "Region", "Crop"]
num_cols = [c for c in df.columns if c not in cat_cols]

df[cat_cols] = df[cat_cols].fillna("Unknown")
df[num_cols] = df[num_cols].fillna(0)

# Encode categorical values
encoders = {}
for col in ["Address", "Region"]:
    encoders[col] = LabelEncoder()
    df[col] = encoders[col].fit_transform(df[col].astype(str))

# Features and target
X = df[["Address", "Region"]]
y = df[[ "Nitrogen - High", "Nitrogen - Medium", "Nitrogen - Low",
        "Phosphorous - High", "Phosphorous - Medium", "Phosphorous - Low",
        "Potassium - High", "Potassium - Medium", "Potassium - Low",
        "pH - Acidic", "pH - Neutral", "pH - Alkaline"]]

# Train/test split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train model
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)
print("✅ Soil Model trained. R² Score:", model.score(X_test, y_test))

# Save model
with open("soil_model.pkl", "wb") as f:
    pickle.dump({"model": model, "encoders": encoders}, f)

# =========================
# Routes
# =========================
@app.route("/location-info", methods=["POST"])
def location_info():
    from soil_model_helper import get_soil_info
    data_input = request.get_json()
    location_input = data_input.get("location", "").strip()
    if not location_input:
        return jsonify({"error": "No location provided"}), 400
    result = get_soil_info(location_input)
    return jsonify(result)

@app.route("/api/alerts", methods=["POST"])
def get_alerts():
    data = request.json
    location = data.get("location")
    send_sms_flag = data.get("sms", False)
    phone_number = data.get("phone_number", None)
    if not location:
        return jsonify({"error": "Location not provided"}), 400

    notifications = []

    # Weather Alert
    alert_weather, message_weather = rain_alert_for_pesticide(location)
    notifications.append({
        "id": "1",
        "type": "weather",
        "priority": "high" if alert_weather else "low",
        "title": "Pesticide Rain Alert",
        "message": message_weather,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "actionRequired": alert_weather,
        "isRead": False
    })
    if alert_weather and send_sms_flag and phone_number:
        send_sms(phone_number, message_weather)

    # Irrigation Alert
    notifications.extend(run_model(location, phone_number, send_sms_flag))

    return jsonify(notifications)

@app.route("/api/test", methods=["GET"])
def test():
    return "✅ Backend is running with Soil & Alerts APIs!"

if __name__ == "__main__":
    app.run(debug=True, port=5000)
