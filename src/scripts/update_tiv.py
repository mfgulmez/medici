import sqlite3
import json
import os

# Update DB
conn = sqlite3.connect('data/investment.db')
cur = conn.cursor()
try:
    cur.execute("UPDATE trades SET asset_code='TIV' WHERE asset_code='IPB'")
except Exception as e:
    print(e)
try:
    cur.execute("UPDATE holdings SET asset_code='TIV' WHERE asset_code='IPB'")
except Exception as e:
    print(e)
conn.commit()
conn.close()

# Update settings
path = 'config/settings.json'
if os.path.exists(path):
    with open(path, 'r') as f:
        data = json.load(f)
    s = json.dumps(data)
    s = s.replace('IPB', 'TIV')
    data = json.loads(s)
    with open(path, 'w') as f:
        json.dump(data, f)
