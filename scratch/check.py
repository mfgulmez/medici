import sqlite3
import sys

sys.path.insert(0, 'c:\\Users\\mfgul\\investment')

try:
    conn = sqlite3.connect('data/investment.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM holdings")
    print("HOLDINGS:")
    for row in cursor.fetchall():
        print(row)
        
    print("---")
    from src.market.adapters.ipo_adapter import IPOAdapter
    ipo = IPOAdapter()
    print("ACTIVE IPOS:")
    for x in ipo.get_active_ipos():
        print(x)

except Exception as e:
    import traceback
    traceback.print_exc()
