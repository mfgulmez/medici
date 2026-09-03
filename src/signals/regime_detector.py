"""Multi-factor market regime detection with transition smoothing."""

from decimal import Decimal
from typing import Any

from src.core.models import MarketRegime
from src.signals.indicators import TechnicalIndicators


class CompositeRegimeDetector:
    def __init__(
        self,
        smoothing_alpha: float = 0.3,
        volatility_threshold: float = 0.35,
        trend_proxy_code: str = "TIE",
    ):
        self.smoothing_alpha = smoothing_alpha
        self.volatility_threshold = volatility_threshold
        self.trend_proxy_code = trend_proxy_code
        self._regime_score: float = 0.0
        self._previous_regime: MarketRegime = MarketRegime.NEUTRAL
        self._factor_scores: dict[str, float] = {}

    def detect_regime(self, market_data: dict[str, Any]) -> MarketRegime:
        price_histories = market_data.get("price_histories", {})
        policy_rate = float(market_data.get("policy_rate", 0.0))
        usd_try_rate = market_data.get("usd_try_rate")
        inflation = float(
            market_data.get("inflation", 0.32)
        )  # default to 0.32 if not provided

        proxy_history = price_histories.get(self.trend_proxy_code, [])
        prices = (
            [
                p.price if isinstance(p.price, Decimal) else Decimal(str(p.price))
                for p in proxy_history
            ]
            if proxy_history
            else []
        )

        # 1. Trend Score
        trend_score = 0.0
        if len(prices) >= 50:
            crossover = TechnicalIndicators.sma_crossover(prices, 20, 50)
            if crossover == "GOLDEN_CROSS":
                trend_score = 1.0
            elif crossover == "DEATH_CROSS":
                trend_score = -1.0

        # 2. Volatility Score
        vol_score = 0.0
        if len(prices) >= 20:
            vol = TechnicalIndicators.annualized_volatility(prices, period=20)
            if vol is not None:
                vol_f = float(vol)
                if vol_f > self.volatility_threshold:
                    vol_score = -1.0
                elif vol_f < 0.15:
                    vol_score = 1.0
                else:
                    # Interpolate between -1 and 1
                    vol_score = 1.0 - 2.0 * (vol_f - 0.15) / (
                        self.volatility_threshold - 0.15
                    )
                    vol_score = max(-1.0, min(1.0, vol_score))

        # 3. Breadth Score
        breadth_score = 0.0
        above_count = 0
        total_count = 0
        for _code, hist in price_histories.items():
            h_prices = [
                p.price if isinstance(p.price, Decimal) else Decimal(str(p.price))
                for p in hist
            ]
            if len(h_prices) >= 20:
                sma20 = TechnicalIndicators.sma(h_prices, 20)
                if sma20 is not None:
                    if h_prices[-1] > sma20:
                        above_count += 1
                total_count += 1

        if total_count > 0:
            breadth_ratio = above_count / total_count
            if breadth_ratio > 0.7:
                breadth_score = 1.0
            elif breadth_ratio < 0.3:
                breadth_score = -1.0
            else:
                # Interpolate: 0.3 -> -1, 0.7 -> 1
                breadth_score = -1.0 + 2.0 * (breadth_ratio - 0.3) / 0.4
                breadth_score = max(-1.0, min(1.0, breadth_score))

        # 4. Macro Score
        macro_score = 0.0
        real_rate = policy_rate - inflation
        if real_rate > 0:
            macro_score = 0.5
        else:
            macro_score = -0.5

        if usd_try_rate is not None and len(usd_try_rate) >= 30:
            # check if changed > 5% in 30 days
            past_rate = float(usd_try_rate[-30].price)
            current_rate = float(usd_try_rate[-1].price)
            if past_rate > 0 and (current_rate - past_rate) / past_rate > 0.05:
                macro_score -= 0.5
                macro_score = max(-1.0, macro_score)

        self._factor_scores = {
            "trend": trend_score,
            "volatility": vol_score,
            "breadth": breadth_score,
            "macro": macro_score,
        }

        # Combine
        raw_score = (
            0.35 * trend_score
            + 0.25 * vol_score
            + 0.25 * breadth_score
            + 0.15 * macro_score
        )

        # Apply exponential smoothing
        new_score = (
            self.smoothing_alpha * raw_score
            + (1 - self.smoothing_alpha) * self._regime_score
        )
        self._regime_score = new_score

        # Classify
        if self._regime_score > 0.3:
            regime = MarketRegime.BULL
        elif self._regime_score < -0.3:
            regime = MarketRegime.BEAR
        else:
            regime = MarketRegime.NEUTRAL

        self._previous_regime = regime
        return regime

    def get_regime_details(self) -> dict[str, Any]:
        return {
            "regime_score": self._regime_score,
            "factor_scores": self._factor_scores,
            "confidence_level": abs(self._regime_score),
            "current_regime": self._previous_regime,
        }

    def reset(self) -> None:
        self._regime_score = 0.0
        self._previous_regime = MarketRegime.NEUTRAL
        self._factor_scores = {}
