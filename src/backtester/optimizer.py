import pandas as pd
from itertools import product
from src.backtester.simulator import load_data, run_simulation_shares
import time

def optimize():
    print("Loading data for grid search...")
    df = load_data()
    print(f"Loaded {len(df)} days of historical data.")
    
    # Parameter Grid
    drift_thresholds = [0.05, 0.07, 0.10, 0.15]
    volatility_thresholds = [0.25, 0.30, 0.35, 0.40]
    sma_pairs = [(10, 30), (20, 50), (50, 200)]
    
    best_sharpe = -999.0
    best_params = None
    results = []
    
    total_combinations = len(drift_thresholds) * len(volatility_thresholds) * len(sma_pairs)
    print(f"Running {total_combinations} backtest simulations...")
    
    start_time = time.time()
    
    for drift, vol, (sma_short, sma_long) in product(drift_thresholds, volatility_thresholds, sma_pairs):
        ret, max_dd, sharpe = run_simulation_shares(
            df,
            drift_threshold=drift,
            volatility_threshold=vol,
            sma_short=sma_short,
            sma_long=sma_long
        )
        
        results.append({
            'drift': drift,
            'volatility': vol,
            'sma_short': sma_short,
            'sma_long': sma_long,
            'return': ret,
            'max_dd': max_dd,
            'sharpe': sharpe
        })
        
        if sharpe > best_sharpe:
            best_sharpe = sharpe
            best_params = results[-1]
            
    end_time = time.time()
    print(f"Grid search complete in {end_time - start_time:.1f} seconds.")
    
    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values(by='sharpe', ascending=False)
    
    print("\n--- TOP 5 PARAMETER SETS (by Sharpe Ratio) ---")
    print(results_df.head(5).to_string(index=False))
    
    print("\n--- RECOMMENDED PARAMETERS ---")
    print(f"Drift Threshold: {best_params['drift']*100:.1f}%")
    print(f"Volatility Circuit Breaker: {best_params['volatility']*100:.1f}%")
    print(f"SMA Crossover: {best_params['sma_short']} / {best_params['sma_long']} days")
    print(f"Expected Annualized Sharpe: {best_params['sharpe']:.2f}")
    print(f"Total Return: {best_params['return']*100:.1f}%")
    print(f"Max Drawdown: {best_params['max_dd']*100:.1f}%")

if __name__ == '__main__':
    optimize()
