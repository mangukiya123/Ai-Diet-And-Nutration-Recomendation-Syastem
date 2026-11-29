import joblib
import pandas as pd

model = joblib.load("models/foods_model.pkl")

test = pd.DataFrame([{
    "num_ingredients": 5,
    "calories": 220,
    "prep_time": 15,
    "protein": 30,
    "fat": 6,
    "carbs": 22,
    "vegan": 1,
    "vegetarian": 1,
    "keto": 0,
    "paleo": 1,
    "gluten_free": 1,
    "mediterranean": 1
}])

print("Prediction:", model.predict(test))
print("Probability:", model.predict_proba(test))