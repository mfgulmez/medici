import sys
import logging
logging.basicConfig(level=logging.DEBUG)

from src.market.adapters.ipo_adapter import IPOAdapter

adapter = IPOAdapter()
price = adapter.get_ipo_price('METEN')
print(f"Price for METEN is: {price}")
