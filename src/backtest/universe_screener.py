from datetime import date, timedelta
from decimal import Decimal
from typing import Any

import numpy as np
import numpy.typing as npt


class UniverseScreener:
    """
    Ranks and filters a candidate pool of assets at periodic rebalance dates.
    Guards strictly against look-ahead bias by only evaluating data up to as_of_date.
    Includes Hysteresis Buffer to eliminate portfolio churning.
    """

    def __init__(self, data_loader: Any) -> None:
        self.data_loader = data_loader

    def _get_historical_prices(
        self, asset: str, as_of_date: date, lookback_days: int
    ) -> list[float]:
        prices: list[float] = []
        for i in range(lookback_days, -1, -1):
            d = as_of_date - timedelta(days=i)
            p = self.data_loader.get_price(asset, d)
            if p is not None and p > Decimal("0"):
                prices.append(float(p))
        return prices

    def rank_assets(
        self,
        candidate_assets: list[str],
        as_of_date: date,
        lookback_days: int = 90,
        metric: str = "momentum",  # "momentum" | "sharpe" | "inverse_vol" | "composite"
        top_k: int = 5,
        min_history_days: int = 60,
        fundamentals: dict[str, dict[str, float]] | None = None,
    ) -> list[str]:
        """Ranks candidates on historical metric up to as_of_date."""
        if metric == "composite":
            cand_data: list[tuple[str, float, float, float]] = []
            for asset in candidate_assets:
                prices = self._get_historical_prices(asset, as_of_date, lookback_days)
                if len(prices) < min_history_days:
                    continue
                arr = np.array(prices)
                returns = np.diff(arr) / arr[:-1]
                if len(returns) == 0:
                    continue

                mom = float((arr[-1] - arr[0]) / arr[0])
                vol_slice = returns[-60:] if len(returns) >= 60 else returns
                std_ret = float(np.std(vol_slice))
                low_vol = float(1.0 / (std_ret + 1e-8))

                ey = 0.0
                if fundamentals and asset in fundamentals:
                    pe = fundamentals[asset].get("pe") or fundamentals[asset].get("pe_ratio")
                    if pe and pe > 0:
                        ey = 1.0 / float(pe)
                elif hasattr(self.data_loader, "get_fundamental"):
                    ey_val = self.data_loader.get_fundamental(asset, "earnings_yield", as_of_date)
                    if ey_val is not None:
                        ey = float(ey_val)

                cand_data.append((asset, mom, low_vol, ey))

            if not cand_data:
                return []

            # Cross-sectional Z-score calculation (ADR 0024)
            moms = np.array([x[1] for x in cand_data], dtype=np.float64)
            low_vols = np.array([x[2] for x in cand_data], dtype=np.float64)
            eys = np.array([x[3] for x in cand_data], dtype=np.float64)

            def zscore(arr_x: npt.NDArray[np.float64]) -> npt.NDArray[np.float64]:
                std_val = float(np.std(arr_x))
                if std_val > 1e-8:
                    return (arr_x - float(np.mean(arr_x))) / std_val
                return np.zeros_like(arr_x)

            z_mom = zscore(moms)
            z_lv = zscore(low_vols)
            z_ey = zscore(eys)

            comp_scores: list[tuple[str, float]] = []
            for idx, item in enumerate(cand_data):
                asset = item[0]
                composite_score = float(
                    (1.0 / 3.0) * z_mom[idx]
                    + (1.0 / 3.0) * z_lv[idx]
                    + (1.0 / 3.0) * z_ey[idx]
                )
                comp_scores.append((asset, composite_score))

            comp_scores.sort(key=lambda x: x[1], reverse=True)
            return [asset for asset, _ in comp_scores[:top_k]]

        scores: list[tuple[str, float]] = []
        for asset in candidate_assets:
            prices = self._get_historical_prices(asset, as_of_date, lookback_days)
            if len(prices) < min_history_days:
                continue

            arr = np.array(prices)
            returns = np.diff(arr) / arr[:-1]
            if len(returns) == 0:
                continue

            if metric == "momentum":
                score = float((arr[-1] - arr[0]) / arr[0])
            elif metric == "sharpe":
                std_ret = float(np.std(returns))
                score = float(np.mean(returns) / (std_ret + 1e-8) * np.sqrt(252))
            elif metric == "inverse_vol":
                std_ret = float(np.std(returns))
                score = float(1.0 / (std_ret + 1e-8))
            else:
                score = float(np.mean(returns))

            scores.append((asset, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return [asset for asset, _ in scores[:top_k]]

    def select_with_hysteresis(
        self,
        candidate_assets: list[str],
        current_holdings: list[str],
        as_of_date: date,
        top_k: int = 5,
        buffer_b: int = 2,
        lookback_days: int = 90,
        metric: str = "momentum",
        min_history_days: int = 60,
        fundamentals: dict[str, dict[str, float]] | None = None,
    ) -> list[str]:
        """
        Applies Hysteresis Banding (MSCI/S&P standard):
        - Retention rank ceiling = K + B.
        - Existing holdings ranking <= K + B are retained.
        - Remaining slots filled by top-ranked new entrants.
        """
        all_ranked = self.rank_assets(
            candidate_assets=candidate_assets,
            as_of_date=as_of_date,
            lookback_days=lookback_days,
            metric=metric,
            top_k=len(candidate_assets),
            min_history_days=min_history_days,
            fundamentals=fundamentals,
        )

        if len(all_ranked) <= top_k:
            return all_ranked

        retention_cutoff = top_k + buffer_b
        selected: list[str] = []

        # 1. Retain existing holdings that are within retention_cutoff (rank <= K+B)
        for asset in current_holdings:
            if asset in all_ranked:
                rank = all_ranked.index(asset) + 1  # 1-indexed
                if rank <= retention_cutoff and asset not in selected:
                    selected.append(asset)
                    if len(selected) == top_k:
                        break

        # 2. Fill remaining slots from the top of the ranked list
        for asset in all_ranked:
            if len(selected) >= top_k:
                break
            if asset not in selected:
                selected.append(asset)

        return selected
