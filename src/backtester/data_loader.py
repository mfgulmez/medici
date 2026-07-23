import sqlite3
import pandas as pd
from datetime import date
from src.market.adapters.tefas_adapter import Crawler
import time
import os

FUNDS = ['IPB', 'TIE', 'TTE', 'YAY', 'AFA', 'AYA', 'IPV', 'TCA']  # Using TCA as Gold proxy
START_DATE = '2023-01-01'
END_DATE = date.today().strftime('%Y-%m-%d')
DB_PATH = 'data/backtest_data.db'

def init_db():
    os.makedirs('data', exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS historical_prices (
            date TEXT,
            fund_code TEXT,
            price REAL,
            PRIMARY KEY (date, fund_code)
        )
    ''')
    conn.commit()
    return conn

def download_data():
    conn = init_db()
    c = Crawler()
    
    for fund in FUNDS:
        print(f"Downloading historical data for {fund}...")
        try:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM historical_prices WHERE fund_code = ?", (fund,))
            count = cur.fetchone()[0]
            if count > 100:
                print(f"Data for {fund} already exists in DB. Skipping.")
                continue
                
            data = c.fetch(start=START_DATE, end=END_DATE, fund_code=fund)
            if data is not None and not data.empty:
                for _, row in data.iterrows():
                    d = row['date']
                    if hasattr(d, 'date'):
                        d_str = d.date().isoformat()
                    elif isinstance(d, str):
                        d_str = d[:10]
                    else:
                        d_str = str(d)[:10]
                        
                    cur.execute('''
                        INSERT OR REPLACE INTO historical_prices (date, fund_code, price)
                        VALUES (?, ?, ?)
                    ''', (d_str, fund, float(row['price'])))
                conn.commit()
                print(f"Saved {len(data)} rows for {fund}")
            else:
                print(f"No data found for {fund}")
            
            time.sleep(2) # Respect TEFAS limits
        except Exception as e:
            print(f"Failed to fetch {fund}: {e}")

    conn.close()
    print("Download complete.")

if __name__ == '__main__':
    download_data()
