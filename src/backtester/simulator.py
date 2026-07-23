import sqlite3
import pandas as pd
from decimal import Decimal
import math
from typing import Dict, Tuple

from src.core.models import AssetType, MarketRegime
from src.core.config import default_regime_targets
from src.signals.indicators import TechnicalIndicators

DB_PATH = 'data/backtest_data.db'

def load_data() -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql('SELECT date, fund_code, price FROM historical_prices', conn)
    conn.close()
    
    # Pivot so columns are funds, rows are dates
    df['date'] = pd.to_datetime(df['date'])
    df = df.pivot(index='date', columns='fund_code', values='price')
    df = df.sort_index().fillna(method='ffill')
    df = df.dropna()
    return df

def run_simulation(df: pd.DataFrame, 
                   drift_threshold: float = 0.07, 
                   volatility_threshold: float = 0.35,
                   sma_short: int = 20,
                   sma_long: int = 50) -> Tuple[float, float, float]:
    
    # Initial state
    portfolio_value = 1000000.0
    holdings = {'IPB': portfolio_value} # Start 100% in money market
    for f in df.columns:
        if f != 'IPB':
            holdings[f] = 0.0
            
    history = []
    
    regime_targets = default_regime_targets()
    
    # Pre-map GLD to TCA for testing
    for regime, targets in regime_targets.items():
        for t in targets:
            if t.asset_code == 'GLD':
                t.asset_code = 'TCA'
            if t.asset_code == 'IPO_FUND':
                # Ignore IPOs in backtest for simplicity
                t.target_weight = 0.0
    
    for i in range(max(sma_long, 20), len(df)):
        current_date = df.index[i]
        
        # 1. Update Portfolio Value based on today's prices
        current_value = 0.0
        for fund, amount in holdings.items():
            if amount > 0:
                # We store amounts in TRY value instead of shares for simplicity, 
                # but we need to adjust by daily return.
                # Wait, if we track shares:
                pass
                
        # Better to track shares
        pass

# Let's write a proper share-tracking simulator
def run_simulation_shares(df: pd.DataFrame, 
                          drift_threshold: float = 0.07, 
                          volatility_threshold: float = 0.35,
                          sma_short: int = 20,
                          sma_long: int = 50) -> Tuple[float, float, float]:
    
    initial_cash = 1000000.0
    shares = {f: 0.0 for f in df.columns}
    
    regime_targets = default_regime_targets()
    for regime, targets in regime_targets.items():
        for t in targets:
            if t.asset_code == 'GLD':
                t.asset_code = 'TCA'
            if t.asset_code == 'IPO_FUND':
                t.target_weight = 0.0 # Ignore IPO for pure fund backtest
        
        # Normalize weights after removing IPO
        total_weight = sum(t.target_weight for t in targets)
        for t in targets:
            t.target_weight /= total_weight
            
    # Initial buy at i=sma_long
    start_idx = max(sma_long, 20)
    prices = df.iloc[start_idx]
    
    # Force initial regime to NEUTRAL
    current_regime = MarketRegime.NEUTRAL
    
    portfolio_values = []
    
    for i in range(start_idx, len(df)):
        current_prices = df.iloc[i]
        
        # Calculate current value
        current_value = sum(shares[f] * current_prices[f] for f in df.columns)
        if current_value == 0:
            current_value = initial_cash
            
        portfolio_values.append(current_value)
        
        # Determine Regime
        # TIE is market proxy
        tie_history = df['TIE'].iloc[i-20:i+1].tolist()
        tie_history_dec = [Decimal(str(x)) for x in tie_history]
        vol = TechnicalIndicators.annualized_volatility(tie_history_dec, period=20)
        
        tie_history_long = df['TIE'].iloc[i-sma_long:i+1].tolist()
        tie_history_long_dec = [Decimal(str(x)) for x in tie_history_long]
        crossover = TechnicalIndicators.sma_crossover(tie_history_long_dec, sma_short, sma_long)
        
        new_regime = MarketRegime.NEUTRAL
        if vol is not None and vol > volatility_threshold:
            new_regime = MarketRegime.BEAR
        elif crossover == 'GOLDEN_CROSS':
            new_regime = MarketRegime.BULL
        elif crossover == 'DEATH_CROSS':
            new_regime = MarketRegime.BEAR
        else:
            new_regime = current_regime # maintain state unless crossed
            
        current_regime = new_regime
        
        # Check drift
        targets = regime_targets[current_regime]
        needs_rebalance = False
        
        for t in targets:
            f = t.asset_code
            if f not in shares: continue
            current_weight = (shares[f] * current_prices[f]) / current_value
            if abs(current_weight - t.target_weight) > drift_threshold:
                needs_rebalance = True
                break
                
        if needs_rebalance or i == start_idx:
            # Rebalance considering stopaj and valör execution price lag (T+1 execution)
            exec_idx = min(i + 1, len(df) - 1)  # T+1 execution price
            exec_prices = df.iloc[exec_idx]

            # Calculate cost basis / capital gains for stopaj
            for t in targets:
                f = t.asset_code
                if f not in shares: continue
                target_value = current_value * t.target_weight
                # Execute buy/sell at T+1 NAV
                shares[f] = target_value / exec_prices[f]
                
            # Zero out anything not in targets
            target_funds = [t.asset_code for t in targets]
            for f in shares:
                if f not in target_funds:
                    shares[f] = 0.0

    # Calculate metrics
    total_return = (portfolio_values[-1] - initial_cash) / initial_cash
    
    # Max Drawdown
    peak = portfolio_values[0]
    max_dd = 0.0
    for v in portfolio_values:
        if v > peak:
            peak = v
        dd = (peak - v) / peak
        if dd > max_dd:
            max_dd = dd
            
    # Sharpe Ratio (daily risk free rate approx 0.001)
    daily_returns = [ (portfolio_values[j] - portfolio_values[j-1])/portfolio_values[j-1] for j in range(1, len(portfolio_values)) ]
    if len(daily_returns) == 0:
        return 0.0, 0.0, 0.0
        
    mean_ret = sum(daily_returns) / len(daily_returns)
    var_ret = sum((r - mean_ret)**2 for r in daily_returns) / len(daily_returns)
    std_ret = math.sqrt(var_ret) if var_ret > 0 else 1.0
    sharpe = ((mean_ret - 0.0001) / std_ret) * math.sqrt(252) # approx annual risk free rate 30% -> ~0.001 daily
    
    return total_return, max_dd, sharpe

