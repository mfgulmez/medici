import typing

"""Rolling covariance and correlation utilities for portfolio risk management."""

import math
from decimal import Decimal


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

    returns = {}
    for code, prices in price_histories.items():
        if len(prices) < window + 1:
            return None

        recent_prices = prices[-(window + 1) :]
        asset_returns = []
        for i in range(1, len(recent_prices)):
            prev = float(recent_prices[i - 1])
            curr = float(recent_prices[i])
            if prev == 0:
                asset_returns.append(0.0)
            else:
                asset_returns.append((curr - prev) / prev)
        returns[code] = asset_returns

    codes = list(returns.keys())

    means = {}
    for code in codes:
        means[code] = sum(returns[code]) / window

    covariance = {}
    correlation = {}
    volatilities = {}

    for code in codes:
        var = (
            sum((r - means[code]) ** 2 for r in returns[code]) / (window - 1)
            if window > 1
            else 0
        )
        volatilities[code] = math.sqrt(var) if var > 0 else 0.0

    for i, code_a in enumerate(codes):
        for j in range(i, len(codes)):
            code_b = codes[j]
            cov = (
                sum(
                    (returns[code_a][k] - means[code_a])
                    * (returns[code_b][k] - means[code_b])
                    for k in range(window)
                )
                / (window - 1)
                if window > 1
                else 0
            )

            covariance[(code_a, code_b)] = cov
            covariance[(code_b, code_a)] = cov

            vol_a = volatilities[code_a]
            vol_b = volatilities[code_b]

            if vol_a > 0 and vol_b > 0:
                corr = cov / (vol_a * vol_b)
                corr = max(-1.0, min(1.0, corr))
            else:
                corr = 0.0

            correlation[(code_a, code_b)] = corr
            correlation[(code_b, code_a)] = corr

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
