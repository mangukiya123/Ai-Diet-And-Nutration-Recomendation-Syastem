import pandas as pd

df = pd.read_csv("dataset/diat_plan.csv")

print(df.head())

print("\nHealthy Distribution:")
print(df["is_healthy"].value_counts())