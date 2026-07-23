import sqlite3
conn = sqlite3.connect('c:/Users/mfgul/investment/data/investment.db')
cur = conn.cursor()
cur.execute("DELETE FROM signals WHERE signal_type='IPO_ALERT'")
print('Deleted:', cur.rowcount)
conn.commit()
conn.close()
