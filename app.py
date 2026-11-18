import pandas as pd

df = pd.read_csv("spotify_cleaned.csv")

print("Rows and columns:", df.shape)
print("\nColumn names:")
print(df.columns.tolist())
print("\nFirst five rows:")
print(df.head())