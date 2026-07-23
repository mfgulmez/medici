from decimal import Decimal
from typing import List, Optional
import math

class TechnicalIndicators:
    """Pure technical indicator calculations."""
    
    @staticmethod
    def annualized_volatility(prices: List[Decimal], period: int = 20) -> Optional[float]:
        """Calculates historical annualized volatility (std dev of daily returns * sqrt(252))."""
        if len(prices) <= period or period < 2:
            return None
            
        recent_prices = prices[-(period + 1):]
        daily_returns = []
        for i in range(1, len(recent_prices)):
            prev = recent_prices[i-1]
            if prev > Decimal('0'):
                daily_returns.append(float((recent_prices[i] - prev) / prev))
                
        if len(daily_returns) < 2:
            return None
            
        mean_return = sum(daily_returns) / len(daily_returns)
        variance = sum((r - mean_return) ** 2 for r in daily_returns) / (len(daily_returns) - 1)
        std_dev = math.sqrt(variance)
        
        return std_dev * math.sqrt(252)

    @staticmethod
    def sma(prices: List[Decimal], period: int) -> Optional[Decimal]:
        """Simple Moving Average. Returns None if insufficient data."""
        if len(prices) < period or period <= 0:
            return None
        return sum(prices[-period:]) / Decimal(period)
    
    @staticmethod
    def rsi(prices: List[Decimal], period: int = 14) -> Optional[float]:
        """Relative Strength Index (0-100). Returns None if insufficient data."""
        if len(prices) <= period or period <= 0:
            return None
            
        gains = Decimal('0')
        losses = Decimal('0')
        
        recent_prices = prices[-(period + 1):]
        
        for i in range(1, len(recent_prices)):
            delta = recent_prices[i] - recent_prices[i-1]
            if delta > 0:
                gains += delta
            else:
                losses += abs(delta)
                
        avg_gain = gains / Decimal(period)
        avg_loss = losses / Decimal(period)
        
        if avg_loss == Decimal('0'):
            return 100.0 if avg_gain > Decimal('0') else 50.0
            
        rs = float(avg_gain / avg_loss)
        rsi_val = 100.0 - (100.0 / (1.0 + rs))
        return rsi_val
    
    @staticmethod
    def price_change_pct(current: Decimal, reference: Decimal) -> float:
        """Percentage change from reference to current."""
        if reference == Decimal('0'):
            return 0.0
        return float((current - reference) / reference)
    
    @staticmethod
    def momentum(prices: List[Decimal], period: int = 30) -> Optional[float]:
        """Rate of change over period. Returns percentage."""
        if len(prices) <= period or period <= 0:
            return None
        current = prices[-1]
        reference = prices[-(period + 1)]
        if reference == Decimal('0'):
            return 0.0
        return float((current - reference) / reference * Decimal('100'))
    
    @staticmethod
    def sma_crossover(prices: List[Decimal], short_period: int = 20, 
                      long_period: int = 50) -> Optional[str]:
        """Detect SMA crossover.
        Returns: 'GOLDEN_CROSS' (bullish), 'DEATH_CROSS' (bearish), 'NONE', or None if insufficient data.
        """
        if len(prices) < long_period + 1:
            return None
            
        prev_prices = prices[:-1]
        prev_short = TechnicalIndicators.sma(prev_prices, short_period)
        prev_long = TechnicalIndicators.sma(prev_prices, long_period)
        
        curr_short = TechnicalIndicators.sma(prices, short_period)
        curr_long = TechnicalIndicators.sma(prices, long_period)
        
        if None in (prev_short, prev_long, curr_short, curr_long):
            return None
            
        if prev_short <= prev_long and curr_short > curr_long:
            return 'GOLDEN_CROSS'
            
        if prev_short >= prev_long and curr_short < curr_long:
            return 'DEATH_CROSS'
            
        return 'NONE'
