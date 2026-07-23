import sqlite3
import sys

try:
    conn = sqlite3.connect('data/investment.db')
    cursor = conn.cursor()
    
    # Update known IPOs to have asset_type = 'IPO'
    known_ipos = ['METEN', 'KARCL', 'MASFN', 'ALBTN']
    for ipo in known_ipos:
        cursor.execute("UPDATE holdings SET asset_type = 'IPO' WHERE asset_code = ?", (ipo,))
        cursor.execute("UPDATE trades SET asset_type = 'IPO' WHERE asset_code = ?", (ipo,))
        print(f"Updated {ipo} to AssetType.IPO")
        
    # Deactivate active IPO_ALERT signals for any holdings we already have
    cursor.execute("SELECT asset_code FROM holdings")
    held_assets = [row[0] for row in cursor.fetchall()]
    
    for asset in held_assets:
        cursor.execute("UPDATE signals SET is_active = 0 WHERE signal_type = 'IPO_ALERT' AND asset_code = ?", (asset,))
        print(f"Deactivated IPO_ALERT for {asset}")
        
    conn.commit()
    conn.close()
    print("Database fixed successfully.")
    
except Exception as e:
    print(f"Error: {e}")
