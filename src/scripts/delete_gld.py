import sqlite3

conn = sqlite3.connect('data/investment.db')
cur = conn.cursor()
cur.execute("DELETE FROM trades WHERE asset_code='GLD'")
cur.execute("DELETE FROM holdings WHERE asset_code='GLD'")
conn.commit()
conn.close()
