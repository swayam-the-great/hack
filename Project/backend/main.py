import pickle
import pandas as pd
from sklearn.preprocessing import LabelEncoder

df = pd.read_csv(r"C:\Users\Hp\Pictures\Project\backend\All in One DataSetSwayam01cleaned.csv")

def clean_percentage(val):
    if isinstance(val, str) and "%" in val:
        return float(val.replace("%", ""))  
    try:
        return float(val)
    except:
        return None

for col in df.columns:
    if df[col].dtype == object and df[col].astype(str).str.contains("%").any():
        df[col] = df[col].apply(clean_percentage)

cat_cols = ["Address", "Region", "Crop"]
num_cols = [c for c in df.columns if c not in cat_cols]

df[cat_cols] = df[cat_cols].fillna("Unknown")
df[num_cols] = df[num_cols].fillna(0)

encoders = {}
for col in ["Address", "Region"]:
    encoders[col] = LabelEncoder()
    df[col] = encoders[col].fit_transform(df[col].astype(str))

def get_soil_info(location_input: str):
    with open("soil_model.pkl", "rb") as f:
        saved = pickle.load(f)
    model = saved["model"]
    encoders = saved["encoders"]

    try:
        address_enc = encoders["Address"].transform([location_input])[0]
    except:
        return {"error": f"Location '{location_input}' not found in training data"}

    region_val = df[df["Address"] == address_enc]["Region"].iloc[0]
    input_features = [[address_enc, region_val]]
    predicted = model.predict(input_features)[0]
    crops = df[df["Address"] == address_enc]["Crop"].iloc[0]

    return {
        "Address": location_input,
        "Region": encoders["Region"].inverse_transform([region_val])[0],
        "Crops": crops,
        "Attributes": {f"{y}": round(predicted[i],2) for i,y in enumerate([
            "Nitrogen - High","Nitrogen - Medium","Nitrogen - Low",
            "Phosphorous - High","Phosphorous - Medium","Phosphorous - Low",
            "Potassium - High","Potassium - Medium","Potassium - Low",
            "pH - Acidic","pH - Neutral","pH - Alkaline"
        ])}
    }
