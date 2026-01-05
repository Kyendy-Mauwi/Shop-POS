import sqlite3
import pandas as pd

def build():
    try:
        conn = sqlite3.connect("Shop.db")
        df = pd.read_csv("Shop_Pricelist.csv", encoding="latin1")
        df.columns = [c.strip() for c in df.columns]
        df['Barcode'] = df['Barcode'].astype(str).str.strip()
        df['Stock'] = 100 
        df.to_sql("inventory", conn, if_exists="replace", index=False)
        conn.close()
        print(f"✅ Success! {len(df)} items imported into 'Shop.db'.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    build()