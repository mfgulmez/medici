import sqlite3

conn = sqlite3.connect('data/investment.db')
cur = conn.cursor()
cur.execute("UPDATE holdings SET asset_type='GOLD' WHERE asset_code='GLD'")
cur.execute("UPDATE trades SET asset_type='GOLD' WHERE asset_code='GLD'")
conn.commit()
conn.close()
