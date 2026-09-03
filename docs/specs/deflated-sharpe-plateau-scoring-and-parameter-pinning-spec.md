# Engineering Specification: Deflated Sharpe Ratio (DSR), Probabilistic Sharpe Ratio (PSR), Plateau Scoring, and Search Space Optimization

**Document Version:** 1.0.0  
**Status:** Ready for Implementation  
**Related ADRs:** 
- [ADR 0003: Optimizer Persistence & Parameter Provenance](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0003-optimizer-persistence-and-parameter-provenance.md)
- [ADR 0004: Backtest System Hardening & Industry Standards](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0004-backtest-system-hardening-industry-standards.md)
- [ADR 0012: Dynamic Universe Selection and Portfolio Weight Optimization](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/adr/0012-dynamic-universe-selection-and-portfolio-weight-optimization.md)  
**Related Specs:** 
- [walk-forward-optimization-performance-and-industry-standards-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/walk-forward-optimization-performance-and-industry-standards-spec.md)
- [quantitative-strategy-optimization-and-payoff-engine-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/quantitative-strategy-optimization-and-payoff-engine-spec.md)
- [dynamic-tcmb-rate-and-real-return-optimizer-spec.md](file:///c:/Users/mfgul/Antigravity%20Projects/investment/docs/specs/dynamic-tcmb-rate-and-real-return-optimizer-spec.md)  
**Date:** 2026-09-01  

---

## 1. Technical Problem Statement

Medici's strategy parameter and portfolio optimization engine in [`src/backtest/optimizer.py`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/optimizer.py) executes Grid, Random, Bayesian (Optuna TPE), and Walk-Forward searches over historical BIST and TEFAS data. However, the evaluation and statistical validation framework exhibits four critical deficiencies:

1. **Selection Bias & Multiple Testing Blindness (False Discovery):**
   - When evaluating $K$ parameter combinations (e.g. $K=50$ to $K=10,000$), standard point-estimate Sharpe ratios ($\hat{SR}$) are statistically biased upwards due to maximum-order selection.
   - The current validation step in [`StrategyOptimizer._validate_top_candidates()`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/optimizer.py#L508-L602) relies solely on Monte Carlo trade-shuffling permutations ($p$-value). While trade shuffling evaluates *trade sequence luck*, it fails to correct for *multiple-testing selection bias* (trying many parameter trials until one passes by random chance).
   - Consequently, optimization studies with modest sample sizes show high $p$-values ($p=0.33 \dots 0.96$), misclassifying genuine algorithmic edge as noise or failing to quantify true statistical confidence.

2. **Absence of Probabilistic Sharpe Ratio (PSR) and Deflated Sharpe Ratio (DSR):**
   - Quantitative finance industry standards (**David H. Bailey & Marcos López de Prado, 2014**, *The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality*) establish that statistical significance must incorporate:
     1. Number of trials executed ($K$) and variance of trial Sharpe ratios ($\sigma_{SR}^2$).
     2. Non-normality (skewness $\hat{\gamma}_3$ and kurtosis $\hat{\gamma}_4$) of strategy daily returns.
     3. Length of the empirical track record ($T$ daily return observations).
   - Currently, [`PerformanceMetrics`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/metrics.py) lacks native vector-accelerated formulas for PSR and DSR.

3. **Missing Quantitative Plateau Breadth & Cliff Risk Scoring:**
   - Optimization studies frequently discover isolated, sharp performance "peaks" (fragile overfit points that collapse in live trading) rather than broad, robust "plateaus" (wide regions of parameter space where neighboring settings remain profitable).
   - Although [`SensitivityAnalyzer`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/sensitivity.py) can generate 2D parameter matrices, [`OptimizationResult`](file:///c:/Users/mfgul/Antigravity%20Projects/investment/src/backtest/models.py) does not provide unified global `plateau_breadth` (fraction of parameter space retaining $\ge 50\%$ of peak score) and local `cliff_risk` (structural sensitivity of optimal parameters to neighborhood perturbations).

4. **Curse of Dimensionality in Untuned Default Search Grids:**
   - Standard 8-parameter optimization sweeps define unconstrained combinatorial spaces of $\sim 432,000$ points. Over a fixed compute budget of 50 trials, sampling covers only $0.012\%$ of the manifold.
   - Empirical analysis demonstrates that parameters such as `cooldown_days` ($=3$) and `dip_buy_atr_multiplier` ($\approx 2.5$) exhibit near-zero variance across top candidates, requiring updated default boundaries and pinning recommendations to maximize sample density.

---

## 2. Proposed Architecture Changes

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              MEDICI OPTIMIZATION PIPELINE                              │
├──────────────────────────────────┬─────────────────────────────────────────────────────┤
│ src/backtest/metrics.py          │ + probabilistic_sharpe_ratio()                      │
│                                  │ + deflated_sharpe_ratio()                           │
│                                  │ + compute_return_distribution_moments()            │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/backtest/models.py           │ Update OptimizationResult schema:                   │
│                                  │ + deflated_sharpe_ratio: float | None               │
│                                  │ + dsr_p_value: float | None                         │
│                                  │ + plateau_breadth: float | None                     │
│                                  │ + cliff_risk: float | None                          │
│                                  │ Candidate dicts: + probabilistic_sharpe_ratio       │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/backtest/optimizer.py        │ In StrategyOptimizer:                               │
│                                  │ + Calculate study-level DSR and DSR p-value         │
│                                  │ + Calculate per-candidate PSR in top_candidates     │
│                                  │ + Calculate global plateau_breadth over all_results │
│                                  │ + Compute local cliff_risk from stability score     │
│                                  │ + Graceful degradation on degenerate inputs         │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ src/backtest/result_store.py     │ In OptimizerResultStore:                            │
│                                  │ + Persist DSR, DSR p-value, plateau_breadth, and    │
│                                  │   cliff_risk in _index.json metadata and JSON file  │
├──────────────────────────────────┼─────────────────────────────────────────────────────┤
│ scripts/enrich_optimizer_history │ + Retroactive enrichment script calculating DSR/    │
│                                  │   PSR/plateau across existing data/optimizer_results│
└──────────────────────────────────┴─────────────────────────────────────────────────────┘
```

---

## 3. Mathematical Foundations & Implementation Formulations

### 3.1. Probabilistic Sharpe Ratio (PSR)

For a single candidate strategy with empirical daily returns $r_t$ over $T$ observations, annualized Sharpe ratio $\hat{SR}$, return skewness $\hat{\gamma}_3$, and kurtosis $\hat{\gamma}_4$, the Probabilistic Sharpe Ratio relative to a benchmark hurdle $SR^*$ is defined as:

\[
\text{PSR}(SR^*) = \Phi\left( \frac{(\hat{SR} - SR^*)\sqrt{T - 1}}{\sqrt{1 - \hat{\gamma}_3 \hat{SR} + \frac{\hat{\gamma}_4 - 1}{4} \hat{SR}^2}} \right)
\]

where $\Phi(\cdot)$ is the cumulative standard normal distribution function.
- $SR^*$ defaults to $0.0$ (measuring the probability that the strategy possesses genuine positive Sharpe ratio over the risk-free hurdle rate).
- When $\hat{SR} \le SR^*$, $\text{PSR} \le 0.50$. When $\hat{SR} \gg SR^*$, $\text{PSR} \to 1.00$.

### 3.2. Deflated Sharpe Ratio (DSR)

When selecting the best strategy candidate $\hat{SR}_{\max}$ out of $K$ independent/correlated trials with empirical standard deviation of trial Sharpe ratios $\sigma_{SR}$, the expected maximum Sharpe ratio under the null hypothesis ($H_0: \text{true } SR = 0$) is approximated via Euler-Mascheroni asymptotic extreme value theory:

\[
SR_0 = \sigma_{SR} \cdot \left[ (1 - \gamma) \cdot \Phi^{-1}\left(1 - \frac{1}{K}\right) + \gamma \cdot \Phi^{-1}\left(1 - \frac{1}{K \cdot e}\right) \right]
\]

where:
- $\gamma \approx 0.57721566490153286060$ (Euler-Mascheroni constant)
- $e \approx 2.718281828459045$
- $\sigma_{SR} = \text{std}(\{ \hat{SR}_k \}_{k=1}^K, \text{ddof}=1)$

The Deflated Sharpe Ratio is then computed as the Probabilistic Sharpe Ratio of the optimal candidate evaluated against the non-zero multiple-testing hurdle $SR_0$:

\[
\text{DSR} = \text{PSR}(SR_0) = \Phi\left( \frac{(\hat{SR}_{\max} - SR_0)\sqrt{T - 1}}{\sqrt{1 - \hat{\gamma}_3 \hat{SR}_{\max} + \frac{\hat{\gamma}_4 - 1}{4} \hat{SR}_{\max}^2}} \right)
\]

The two-tailed / one-tailed $p$-value for DSR is:
\[
p_{\text{DSR}} = 1.0 - \text{DSR}
\]

### 3.3. Plateau Breadth Metric

Measures the proportion of the evaluated parameter space that yields robust, non-trivial positive performance relative to the best candidate:

\[
\text{plateau\_breadth} = \begin{cases}
\frac{1}{K} \sum_{k=1}^K \mathbb{I}\left( \text{score}_k \ge \tau \cdot \text{score}_{\max} \right) & \text{if } \text{score}_{\max} > 0 \\
\frac{1}{K} \sum_{k=1}^K \mathbb{I}\left( \text{score}_k > 0 \right) & \text{if } \text{score}_{\max} \le 0
\end{cases}
\]

with default threshold fraction $\tau = 0.50$ (i.e. percentage of tested configurations capturing $\ge 50\%$ of optimal alpha/Sharpe).

### 3.4. Parameter Cliff Risk

Measures the inverse sensitivity of the optimal parameter point to neighborhood perturbations, integrating with the existing parameter stability analyzer:

\[
\text{cliff\_risk} = \text{round}(\max(0.0, \min(1.0, 1.0 - \text{stability\_score})), 2)
\]

where $\text{stability\_score} \in [0.0, 1.0]$ represents the average bounded parameter sensitivity across neighbor variations.

---

## 4. Interface Definitions & Signatures

### 4.1. `src/backtest/metrics.py`

```python
class PerformanceMetrics:
    # Existing methods ...

    @staticmethod
    def return_distribution_moments(
        returns: npt.NDArray[Any] | list[float],
    ) -> tuple[int, float, float, float, float]:
        """
        Calculates distribution moments for a daily returns array:
        Returns: (n_observations T, mean, variance, skewness gamma_3, kurtosis gamma_4)
        Kurtosis returned is standard Pearson kurtosis (normal distribution = 3.0).
        """
        ...

    @staticmethod
    def probabilistic_sharpe_ratio(
        observed_sharpe: float,
        benchmark_sharpe: float = 0.0,
        n_observations: int = 252,
        skewness: float = 0.0,
        kurtosis: float = 3.0,
    ) -> float:
        """
        Computes Bailey & López de Prado (2014) Probabilistic Sharpe Ratio (PSR).
        Returns probability in [0.0, 1.0].
        """
        ...

    @staticmethod
    def deflated_sharpe_ratio(
        observed_sharpe: float,
        all_trial_sharpes: list[float] | npt.NDArray[Any],
        n_observations: int = 252,
        skewness: float = 0.0,
        kurtosis: float = 3.0,
    ) -> tuple[float, float, float]:
        """
        Computes Deflated Sharpe Ratio (DSR), hurdle SR0, and DSR p-value.
        
        Returns:
            tuple of (dsr, sr0_hurdle, p_value)
            where dsr in [0.0, 1.0], p_value = 1.0 - dsr.
        """
        ...
```

### 4.2. `src/backtest/models.py`

```python
class OptimizationResult(BaseModel):
    best_params: dict[str, Any]
    best_score: float
    objective: str
    method: str
    total_combinations_tested: int
    execution_time_seconds: float
    all_results: list[dict[str, Any]] = Field(default_factory=list)
    walk_forward_result: WalkForwardResult | None = None
    stability_score: float | None = None
    p_value: float | None = None
    is_statistically_significant: bool | None = None
    top_candidates: list[dict[str, Any]] = Field(default_factory=list)
    optimal_weights: dict[str, float] | None = None

    # New statistical validation fields (Backward-compatible with default None)
    deflated_sharpe_ratio: float | None = None
    dsr_p_value: float | None = None
    plateau_breadth: float | None = None
    cliff_risk: float | None = None
```

Each candidate record in `top_candidates` and `all_results` dictionary schema will support:
```python
{
    "params": {...},
    "score": 7.83,
    "sharpe_ratio": -10.51,
    "p_value": 0.33,                           # Monte Carlo shuffle p-value
    "probabilistic_sharpe_ratio": 0.82,        # [NEW] Candidate PSR
    "is_statistically_significant": False,
    "stability_score": 0.86,
    ...
}
```

### 4.3. `src/backtest/optimizer.py`

In `StrategyOptimizer.optimize()` and `StrategyOptimizer._run_bayesian_optimization()`:
```python
# 1. Compute plateau_breadth over all_results
valid_scores = [
    float(r["score"])
    for r in all_results
    if r.get("score") is not None and r["score"] > -900.0
]
if valid_scores and best_score > 0:
    threshold = 0.5 * best_score
    plateau_breadth = round(
        sum(1 for s in valid_scores if s >= threshold) / len(valid_scores), 4
    )
elif valid_scores:
    plateau_breadth = round(
        sum(1 for s in valid_scores if s > 0) / len(valid_scores), 4
    )
else:
    plateau_breadth = None

# 2. Compute local cliff_risk
cliff_risk = round(1.0 - top_stab, 2) if top_stab is not None else None

# 3. Extract trial Sharpe distribution and daily returns of best result
trial_sharpes = [
    float(r["sharpe_ratio"])
    for r in all_results
    if r.get("sharpe_ratio") is not None and r["sharpe_ratio"] > -900.0
]
best_res = top_res_list[0] if top_res_list and top_res_list[0] else None

if best_res and len(trial_sharpes) >= 2:
    daily_returns = MonteCarloValidator()._extract_daily_returns(best_res)
    T, mean, var, skew, kurt = PerformanceMetrics.return_distribution_moments(
        daily_returns
    )
    best_sr = float(best_res.sharpe_ratio)
    dsr, sr0, dsr_pval = PerformanceMetrics.deflated_sharpe_ratio(
        observed_sharpe=best_sr,
        all_trial_sharpes=trial_sharpes,
        n_observations=T,
        skewness=skew,
        kurtosis=kurt,
    )
else:
    dsr, dsr_pval = None, None
```

### 4.4. `src/backtest/result_store.py`

In `OptimizerResultStore.save()` and `_index.json` metadata dictionary:
```python
meta = {
    "id": result_id,
    "saved_at": datetime.now().isoformat(),
    "label": label,
    "method": method_str,
    "objective": obj_str,
    "best_score": best_score,
    "best_params": best_params,
    "total_combinations_tested": total_evals,
    "execution_time_seconds": round(exec_time, 2),
    "p_value": p_val,
    "is_statistically_significant": is_significant,
    "stability_score": stability,
    # New Index Metadata Fields
    "deflated_sharpe_ratio": safe_float(
        getattr(result, "deflated_sharpe_ratio", None)
        or result.get("deflated_sharpe_ratio")
    ),
    "dsr_p_value": safe_float(
        getattr(result, "dsr_p_value", None) or result.get("dsr_p_value")
    ),
    "plateau_breadth": safe_float(
        getattr(result, "plateau_breadth", None) or result.get("plateau_breadth")
    ),
    "cliff_risk": safe_float(
        getattr(result, "cliff_risk", None) or result.get("cliff_risk")
    ),
    "top_candidates_count": len(top_candidates),
    "funds": funds_list,
    "file_size_kb": round(os.path.getsize(filepath) / 1024, 1),
}
```

---

## 5. Edge Case Handling & Defensive Guards

| Degenerate Condition | Impact / Risk | Defensive Handling Strategy |
| :--- | :--- | :--- |
| **$K = 1$ Trial** | $\sigma_{SR}$ is undefined ($0$ degrees of freedom), selection bias cannot occur. | Return $\text{DSR} = \text{PSR}(0.0)$, $\text{SR}_0 = 0.0$, log `DEBUG`. |
| **Identical Sharpe Values ($\sigma_{SR} = 0.0$)** | Division by zero in standard deviation of trials. | Set $SR_0 = 0.0$, evaluate standard PSR, log `DEBUG`. |
| **Zero Return Variance ($\sigma_r^2 < 10^{-12}$)** | Skewness and kurtosis denominator singular. | Default skewness $= 0.0$, kurtosis $= 3.0$ (Gaussian fallback). |
| **All Negative Sharpe Scores ($\hat{SR} < 0$)** | Standard in high inflation regimes without cash sweep. | DSR correctly evaluates whether the negative Sharpe exceeds expected minimum/maximum under $H_0$; never raises exceptions. |
| **$\text{best\_score} \le 0$ for Plateau Calculation** | $\tau \cdot \text{best\_score}$ produces inverted threshold (e.g. $0.5 \times -10 = -5$, higher than score). | Condition fallback: counts proportion of non-fatal runs ($\text{score} > 0$ or within bounded relative delta). |
| **Corrupted / Partial Result Files** | Deserialization of old JSON files lacking new keys. | Pydantic default `None` values guarantee seamless backward compatibility. |

---

## 6. Test Seams and Acceptance Criteria

### 6.1. Unit Testing (`tests/unit/test_optimizer_dsr_and_plateau.py`)

- **UT-DSR-01 (Analytical Parity with Bailey & López de Prado Paper):**
  - Verify `PerformanceMetrics.deflated_sharpe_ratio()` matches published benchmark test vectors for known $K, T, \text{SR}, \hat{\gamma}_3, \hat{\gamma}_4$.
- **UT-DSR-02 (Monotonicity with Trial Count $K$):**
  - Assert that holding observed Sharpe constant while increasing $K$ from 10 to 1,000 strictly increases hurdle $SR_0$ and decreases DSR (penalizing multiple testing).
- **UT-DSR-03 (Fat-Tailed Kurtosis Penalty):**
  - Assert that increasing return kurtosis $\hat{\gamma}_4$ reduces DSR confidence.
- **UT-PLT-01 (Plateau Breadth Calculation):**
  - Verify synthetic distribution (e.g. 30/50 scores above $0.5 \times \text{best\_score}$) outputs exact `plateau_breadth = 0.60`.
- **UT-CLF-01 (Cliff Risk Inversion):**
  - Assert `stability_score = 0.85` yields `cliff_risk = 0.15`.
- **UT-EDG-01 (Degenerate Edge Cases):**
  - Verify $K=1$, zero variance, constant price arrays, and NaN inputs return safe floats or `None` without unhandled exceptions.

### 6.2. Integration Testing (`tests/integration/test_optimizer_statistical_validation.py`)

- **IT-OPT-01 (Full Optimization Run with DSR & Plateau):**
  - Execute a 5-trial optimization study on synthetic BIST daily data.
  - Assert the returned `OptimizationResult` contains populated `deflated_sharpe_ratio`, `dsr_p_value`, `plateau_breadth`, `cliff_risk`, and per-candidate `probabilistic_sharpe_ratio`.
- **IT-STR-01 (Persistence & Index Parity):**
  - Save the study via `OptimizerResultStore.save()` and verify `_index.json` correctly stores and retrieves the new statistical fields.

### 6.3. Retroactive Validation Test (`tests/integration/test_retroactive_optimizer_enrichment.py`)

- Load the three production optimizer study files in `data/optimizer_results/`:
  - `opt_20260901_102223_3y-BIST30-grid-alpha_grid_pure_alpha_s4.00.json`
  - `opt_20260901_104123_3y-BIST30-random-alp_random_pure_alpha_s4.00.json`
  - `opt_20260901_111320_3y-BIST30-random-alp_bayesian_pure_alpha_s7.83.json`
- Verify Bayesian study exhibits superior `plateau_breadth` ($> 0.50$) compared to Grid search ($< 0.30$).

---

## 7. Migration & Provenance Plan

1. **No Database Schema Alterations Required:**
   - All optimizer studies are persisted as document JSON structures in `data/optimizer_results/`.
2. **Schema Non-Breaking Guarantee:**
   - `OptimizationResult` model fields use `Optional[float] = None`, ensuring older client code or persisted studies deserialize without validation errors.
3. **Index Migration Script (`scripts/enrich_optimizer_history.py`):**
   - Provide an idempotent standalone CLI script that iterates over all existing `opt_*.json` files in `data/optimizer_results/`, computes missing DSR / PSR / plateau metrics from existing `all_results`, rewrites the file, and rebuilds `_index.json`.

---

## 8. Dependency & Module Impact Analysis

- **Internal Impact:**
  - `src/backtest/metrics.py`: Add PSR, DSR, and moment calculation routines.
  - `src/backtest/models.py`: Update `OptimizationResult` with 4 new fields.
  - `src/backtest/optimizer.py`: Update `optimize()` and `_run_bayesian_optimization()`.
  - `src/backtest/result_store.py`: Update indexer metadata writer.
- **External Dependencies:**
  - `scipy.stats` (already a locked project dependency in `pyproject.toml`): Used for `norm.ppf`, `norm.cdf`, `skew`, and `kurtosis`.
  - `numpy`: Vectorized moment calculations.
  - Zero new third-party package dependencies required.
- **Performance Overhead:**
  - Total compute time for DSR + PSR + Plateau over 50–1,000 trials is $< 1.5\text{ ms}$ (pure NumPy vectorized linear algebra over pre-computed return vectors), introducing negligible ($<0.01\%$) overhead to optimization runs.
