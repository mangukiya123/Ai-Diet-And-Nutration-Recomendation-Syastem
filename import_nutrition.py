import pandas as pd
import psycopg2


print("Nutrition Import Started")


df = pd.read_csv(
    "dataset/nutration_plans.csv"
)


# remove unwanted columns

df = df.drop(
    columns=[
        "Source.Name",
        "Column1",
        "Unnamed: 0"
    ]
)


print("Rows:", len(df))


conn = psycopg2.connect(

    host="localhost",
    database="ai_diet_system",
    user="postgres",
    password="tanisha",
    port="5432"

)


cursor = conn.cursor()

print("PostgreSQL Connected")


# get column names from dataframe

columns = list(df.columns)


# create insert query automatically

query = f"""
INSERT INTO nutrition_data
({','.join([c.lower()
.replace(' ','_')
for c in columns])})

VALUES
({','.join(['%s'] * len(columns))})
"""


print("Importing...")


for row in df.itertuples(index=False):

    cursor.execute(
        query,
        tuple(row)
    )


conn.commit()


cursor.close()

conn.close()


print("Nutrition Dataset Imported Successfully")