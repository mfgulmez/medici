import typing
from decimal import Decimal

import numpy as np


def rolling_covariance(
    price_histories: dict[str, list[Decimal]], window: int = 60
) -> dict[typing.Any, typing.Any] | None:
    """
    Computes daily returns for each asset, then pairwise correlation and covariance matrices.
    Returns dict: {'correlation': {(a,b): float}, 'covariance': {(a,b): float}, 'volatilities': {a: float}}
    Return None if insufficient data for any asset.
    """
    if not price_histories:
        return None

    returns_list = []
    codes = []
    for code, prices in price_histories.items():
        if len(prices) < window + 1:
            return None

        recent_prices = [float(p) for p in prices[-(window + 1) :]]
        p_arr = np.array(recent_prices, dtype=np.float64)
        prev = p_arr[:-1]
        curr = p_arr[1:]
        with np.errstate(divide="ignore", invalid="ignore"):
            r = np.where(prev == 0.0, 0.0, (curr - prev) / prev)
            r = np.nan_to_num(r, nan=0.0, posinf=0.0, neginf=0.0)
        returns_list.append(r)
        codes.append(code)

    if not codes:
        return None

    R = np.vstack(returns_list)  # shape: (K, window)

    # Compute sample covariance and standard deviations (ddof=1)
    if window > 1:
        cov_matrix = np.cov(R, ddof=1)
        stds = np.std(R, axis=1, ddof=1)
    else:
        cov_matrix = np.zeros((len(codes), len(codes)), dtype=np.float64)
        stds = np.zeros(len(codes), dtype=np.float64)

    if cov_matrix.ndim == 0:
        cov_matrix = cov_matrix.reshape((1, 1))

    covariance = {}
    correlation = {}
    volatilities = {}

    for i, code in enumerate(codes):
        volatilities[code] = float(stds[i])

    for i, code_a in enumerate(codes):
        for j, code_b in enumerate(codes):
            cov_val = float(cov_matrix[i, j])
            covariance[(code_a, code_b)] = cov_val
            vol_a = volatilities[code_a]
            vol_b = volatilities[code_b]
            if vol_a > 0.0 and vol_b > 0.0:
                corr_val = cov_val / (vol_a * vol_b)
                corr_val = max(-1.0, min(1.0, corr_val))
            else:
                corr_val = 0.0
            correlation[(code_a, code_b)] = float(corr_val)

    return {
        "correlation": correlation,
        "covariance": covariance,
        "volatilities": volatilities,
    }


def inverse_volatility_weights(volatilities: dict[str, float]) -> dict[str, float]:
    """
    Computes w_i = (1/sigma_i) / sum(1/sigma_j) for each asset.
    Returns normalized weights summing to 1.0.
    Handles zero-volatility assets by assigning equal weight to all assets.
    """
    if not volatilities:
        return {}

    inv_vols = {}
    for code, vol in volatilities.items():
        if vol <= 0.0:
            n = len(volatilities)
            return {c: 1.0 / n for c in volatilities}
        inv_vols[code] = 1.0 / vol

    total_inv_vol = sum(inv_vols.values())
    return {code: inv_vols[code] / total_inv_vol for code in volatilities}


def correlation_penalty(
    asset_code: str,
    existing_codes: list[str],
    correlations: dict[tuple[str, str], float],
    threshold: float = 0.7,
) -> float:
    """
    Returns a penalty factor (0.0 to 1.0) for a new asset based on its correlation with existing portfolio.
    If any pairwise correlation > threshold, returns a reduced factor.
    penalty = 1.0 - max(0, max_corr - threshold) / (1.0 - threshold)
    Returns 1.0 if no correlation data available.
    """
    if not existing_codes or not correlations:
        return 1.0

    max_corr = -1.0
    for existing in existing_codes:
        corr = correlations.get((asset_code, existing), None)
        if corr is not None:
            max_corr = max(max_corr, corr)

    if max_corr <= threshold:
        return 1.0

    if threshold >= 1.0:
        return 1.0

    penalty = 1.0 - max(0.0, max_corr - threshold) / (1.0 - threshold)
    return max(0.0, min(1.0, penalty))
