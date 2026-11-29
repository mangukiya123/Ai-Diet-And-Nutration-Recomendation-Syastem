import pandas as pd
import psycopg2

print("Import Started")

# Load original backup dataset
df = pd.read_csv("dataset/diat_plan_backup.csv")

print("Rows:", len(df))
print("Columns:", df.columns.tolist())

# Connect to PostgreSQL
conn = psycopg2.connect(
    host="localhost",
    database="ai_diet_system",
    user="postgres",
    password="tanisha",
    port="5432"
)

cursor = conn.cursor()

print("PostgreSQL Connected")

# Insert original dataset
for index, row in df.iterrows():

    cursor.execute(
        """
        INSERT INTO foods
        (
            meal_name,
            num_ingredients,
            calories,
            prep_time,
            protein,
            fat,
            carbs,
            vegan,
            vegetarian,
            keto,
            paleo,
            gluten_free,
            is_healthy
        )
        VALUES
        (
            %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s
        )
        """,
        (
            row['meal_name'],
            row['num_ingredients'],
            row['calories'],
            row['prep_time'],
            row['protein'],
            row['fat'],
            row['carbs'],
            row['vegan'],
            row['vegetarian'],
            row['keto'],
            row['paleo'],
            row['gluten_free'],
            row['is_healthy']
        )
    )

# Commit everything after import
conn.commit()

cursor.close()
conn.close()

print("Dataset Imported Successfully")
print("Total Records Imported:", len(df))