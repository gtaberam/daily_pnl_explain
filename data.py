import sqlite3

import pandas as pd

# Read the CSV with ; separator and parse date in MM/DD/YYYY format
df = pd.read_csv(
    "datos.csv",
    sep=";",
    parse_dates=["date"],
    dayfirst=False  # because the format is MM/DD/YYYY
)

# Rename columns so they are valid SQL names
df.columns = ["date", "m3", "m6", "y1", "y2", "y3", "y5", "y7", "y10", "y30"]

conn = sqlite3.connect("yield_curve.db")
df.to_sql("yield_curve", conn, if_exists="replace", index=False)
conn.commit()

# # Quick check
# print(pd.read_sql("SELECT * FROM yield_curve LIMIT 5", conn))

def cargar_yield_curve(fecha_iso = None):
    if fecha_iso:
        df = pd.read_sql(f"SELECT m3, m6, y1, y2, y3, y5, y7, y10 FROM yield_curve WHERE date LIKE '{fecha_iso}%'", conn)
    else:
        df = pd.read_sql("SELECT m3, m6, y1, y2, y3, y5, y7, y10 FROM yield_curve", conn)
    return df


def obtener_fechas_disponibles():
    df = pd.read_sql("SELECT DISTINCT date FROM yield_curve ORDER BY date", conn)
    return df["date"].tolist()
