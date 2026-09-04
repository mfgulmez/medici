import math
import typing
from decimal import Decimal
from typing import Any

from src.core.exceptions import ValidationError


class TechnicalIndicators:
    """Pure technical indicator calculations."""

    @staticmethod
    def annualized_volatility(prices: list[Decimal], period: int = 20) -> float | None:
        """Calculates historical annualized volatility (std dev of daily returns * sqrt(252))."""
        if len(prices) <= period or period < 2:
            return None

        recent_prices = [float(p) for p in prices[-(period + 1) :]]
        daily_returns = []
        for i in range(1, len(recent_prices)):
            prev = recent_prices[i - 1]
            if prev > 0.0:
                daily_returns.append((recent_prices[i] - prev) / prev)

        if len(daily_returns) < 2:
            return None

        mean_return = sum(daily_returns) / len(daily_returns)
        variance = sum((r - mean_return) ** 2 for r in daily_returns) / (
            len(daily_returns) - 1
        )
        std_dev = math.sqrt(variance)

        return std_dev * math.sqrt(252)

    @staticmethod
    def atr(
        prices: list[Decimal],
        highs: typing.Sequence[Decimal | None] | None = None,
        lows: typing.Sequence[Decimal | None] | None = None,
        period: int = 14,
    ) -> float | None:
        """Calculates Average True Range using Wilder's smoothing. Falls back to close difference if highs/lows missing."""
        if len(prices) <= period or period < 1:
            return None

        max_bars = period * 4
        if len(prices) > max_bars:
            prices = prices[-max_bars:]
            if highs and len(highs) >= max_bars:
                highs = highs[-max_bars:]
            if lows and len(lows) >= max_bars:
                lows = lows[-max_bars:]

        p_floats = [float(p) for p in prices]
        h_floats = (
            [float(h) if h is not None else None for h in highs] if highs else None
        )
        l_floats = (
            [float(low_val) if low_val is not None else None for low_val in lows]
            if lows
            else None
        )

        true_ranges = []
        for i in range(1, len(p_floats)):
            prev_close = p_floats[i - 1]
            curr_close = p_floats[i]
            curr_high = h_floats[i] if h_floats and len(h_floats) > i else None
            curr_low = l_floats[i] if l_floats and len(l_floats) > i else None

            if curr_high is not None and curr_low is not None:
                tr1 = abs(curr_high - curr_low)
                tr2 = abs(curr_high - prev_close)
                tr3 = abs(curr_low - prev_close)
                tr = max(tr1, tr2, tr3)
            else:
                tr = abs(curr_close - prev_close)

            true_ranges.append(tr)

        if len(true_ranges) < period:
            return None

        # Initial ATR is simple moving average of first 'period' true ranges
        atr_val = sum(true_ranges[:period]) / float(period)

        # Apply Wilder's smoothing for remaining periods
        for tr_val in true_ranges[period:]:
            atr_val = (atr_val * float(period - 1) + tr_val) / float(period)

        return float(atr_val)

    @staticmethod
    def sma(prices: list[Decimal], period: int) -> Decimal | None:
        """Simple Moving Average. Returns None if insufficient data."""
        if len(prices) < period or period <= 0:
            return None
        return sum(prices[-period:]) / Decimal(period)

    @staticmethod
    def rsi(prices: list[Decimal], period: int = 14) -> float | None:
        """Relative Strength Index (0-100) using Wilder's smoothing. Returns None if insufficient data."""
        if len(prices) <= period or period <= 0:
            return None

        max_bars = period * 5
        if len(prices) > max_bars:
            prices = prices[-max_bars:]

        p_floats = [float(p) for p in prices]
        deltas = [p_floats[i] - p_floats[i - 1] for i in range(1, len(p_floats))]

        if len(deltas) < period:
            return None

        gains = [d if d > 0.0 else 0.0 for d in deltas[:period]]
        losses = [-d if d < 0.0 else 0.0 for d in deltas[:period]]

        avg_gain = sum(gains) / period
        avg_loss = sum(losses) / period

        # Apply Wilder's smoothing for remaining deltas
        for d in deltas[period:]:
            gain = d if d > 0.0 else 0.0
            loss = -d if d < 0.0 else 0.0
            avg_gain = (avg_gain * (period - 1) + gain) / period
            avg_loss = (avg_loss * (period - 1) + loss) / period

        if avg_loss == 0.0:
            return 100.0 if avg_gain > 0.0 else 50.0

        rs = avg_gain / avg_loss
        rsi_val = 100.0 - (100.0 / (1.0 + rs))
        return float(rsi_val)

    @staticmethod
    def price_change_pct(current: Decimal, reference: Decimal) -> float:
        """Percentage change from reference to current."""
        if reference == Decimal("0"):
            return 0.0
        return float((current - reference) / reference)

    @staticmethod
    def momentum(prices: list[Decimal], period: int = 30) -> float | None:
        """Rate of change over period. Returns percentage."""
        if len(prices) <= period or period <= 0:
            return None
        current = prices[-1]
        reference = prices[-(period + 1)]
        if reference == Decimal("0"):
            return 0.0
        return float((current - reference) / reference * Decimal("100"))

    @staticmethod
    def sma_crossover(
        prices: list[Decimal], short_period: int = 20, long_period: int = 50
    ) -> str | None:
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

        if (
            prev_short is None
            or prev_long is None
            or curr_short is None
            or curr_long is None
        ):
            return None

        if prev_short <= prev_long and curr_short > curr_long:
            return "GOLDEN_CROSS"

        if prev_short >= prev_long and curr_short < curr_long:
            return "DEATH_CROSS"

        return "NONE"

    @staticmethod
    def ema(prices: list[Decimal], period: int = 20) -> Decimal | None:
        if len(prices) < period or period <= 0:
            return None

        p_floats = [float(p) for p in prices]
        sma = sum(p_floats[:period]) / period
        multiplier = 2.0 / (period + 1)
        one_minus_mult = 1.0 - multiplier

        current_ema = sma
        for price in p_floats[period:]:
            current_ema = (price * multiplier) + (current_ema * one_minus_mult)

        return Decimal(str(current_ema))

    @staticmethod
    def _ema_series(prices: list[Decimal], period: int) -> list[Decimal]:
        if len(prices) < period or period <= 0:
            return []
        p_floats = [float(p) for p in prices]
        sma = sum(p_floats[:period]) / period
        multiplier = 2.0 / (period + 1)
        one_minus_mult = 1.0 - multiplier
        series = [Decimal(str(sma))]
        curr_ema = sma
        for price in p_floats[period:]:
            curr_ema = (price * multiplier) + (curr_ema * one_minus_mult)
            series.append(Decimal(str(curr_ema)))
        return series

    @staticmethod
    def macd(
        prices: list[Decimal], fast: int = 12, slow: int = 26, signal: int = 9
    ) -> dict[str, Any] | None:
        if len(prices) < slow + signal or slow <= 0 or signal <= 0 or fast <= 0:
            return None

        max_bars = slow + signal * 5
        if len(prices) > max_bars:
            prices = prices[-max_bars:]

        p_floats = [float(p) for p in prices]

        def _fast_ema(arr: list[float], per: int) -> list[float]:
            if len(arr) < per or per <= 0:
                return []
            sma_val = sum(arr[:per]) / per
            mult = 2.0 / (per + 1)
            one_m = 1.0 - mult
            res = [sma_val]
            c_val = sma_val
            for x in arr[per:]:
                c_val = (x * mult) + (c_val * one_m)
                res.append(c_val)
            return res

        fast_series = _fast_ema(p_floats, fast)
        slow_series = _fast_ema(p_floats, slow)

        if not fast_series or not slow_series:
            return None

        offset = slow - fast
        if len(fast_series) < offset + len(slow_series):
            return None

        macd_lines = [
            fast_series[i + offset] - slow_series[i] for i in range(len(slow_series))
        ]

        if len(macd_lines) < signal:
            return None

        signal_series = _fast_ema(macd_lines, signal)
        if not signal_series:
            return None

        macd_line = macd_lines[-1]
        signal_line = signal_series[-1]
        histogram = macd_line - signal_line

        crossover = "NONE"
        if len(signal_series) >= 2 and len(macd_lines) >= 2:
            prev_macd = macd_lines[-2]
            prev_signal_line = signal_series[-2]
            if prev_macd <= prev_signal_line and macd_line > signal_line:
                crossover = "BULLISH"
            elif prev_macd >= prev_signal_line and macd_line < signal_line:
                crossover = "BEARISH"

        return {
            "macd": float(macd_line),
            "signal": float(signal_line),
            "histogram": float(histogram),
            "crossover": crossover,
        }

    @staticmethod
    def bollinger_bands(
        prices: list[Decimal], period: int = 20, num_std: float = 2.0
    ) -> dict[str, Any] | None:
        if len(prices) < period or period <= 0:
            return None

        recent_prices = prices[-period:]
        middle = sum(recent_prices) / Decimal(period)

        variance = sum((p - middle) ** 2 for p in recent_prices) / Decimal(period)
        std_dev = Decimal(math.sqrt(float(variance)))

        upper = middle + Decimal(str(num_std)) * std_dev
        lower = middle - Decimal(str(num_std)) * std_dev

        if upper == lower:
            bandwidth = 0.0
            percent_b = 0.0
        else:
            bandwidth = float((upper - lower) / middle)
            percent_b = float((prices[-1] - lower) / (upper - lower))

        return {
            "upper": float(upper),
            "middle": float(middle),
            "lower": float(lower),
            "bandwidth": bandwidth,
            "percent_b": percent_b,
        }

    @staticmethod
    def stochastic(
        prices: list[Decimal], k_period: int = 14, d_period: int = 3
    ) -> dict[str, Any] | None:
        if len(prices) < k_period + d_period - 1 or k_period <= 0 or d_period <= 0:
            return None

        k_values = []
        for i in range(k_period, len(prices) + 1):
            window = prices[i - k_period : i]
            lowest_low = min(window)
            highest_high = max(window)
            current_close = window[-1]

            if highest_high == lowest_low:
                k = Decimal(50)
            else:
                k = (
                    (current_close - lowest_low)
                    / (highest_high - lowest_low)
                    * Decimal(100)
                )
            k_values.append(k)

        if len(k_values) < d_period:
            return None

        current_k = float(k_values[-1])
        d_val = float(sum(k_values[-d_period:]) / Decimal(d_period))

        signal = "NEUTRAL"
        if current_k < 20:
            signal = "OVERSOLD"
        elif current_k > 80:
            signal = "OVERBOUGHT"

        return {"k": current_k, "d": d_val, "signal": signal}

    @staticmethod
    def vwap(
        prices: list[Decimal] | list[float],
        highs: list[Decimal] | list[float],
        lows: list[Decimal] | list[float],
        volumes: list[Decimal] | list[float],
    ) -> float:
        """Computes Volume-Weighted Average Price (VWAP) for the session (ADR 0024).

        VWAP = sum(Typical_Price * Volume) / sum(Volume), where Typical_Price = (H + L + C) / 3.
        """
        if not (len(prices) == len(highs) == len(lows) == len(volumes)):
            raise ValidationError(
                "prices, highs, lows, and volumes must have identical length"
            )
        if len(prices) == 0:
            raise ValidationError("prices array cannot be empty")

        p_floats = [float(p) for p in prices]
        h_floats = [float(h) for h in highs]
        l_floats = [float(low_val) for low_val in lows]
        v_floats = [float(v) for v in volumes]

        total_vol = sum(v_floats)
        typical_prices = [
            (h_floats[i] + l_floats[i] + p_floats[i]) / 3.0 for i in range(len(p_floats))
        ]

        if total_vol <= 0.0:
            return float(sum(typical_prices) / len(typical_prices))

        cum_pv = sum(typical_prices[i] * v_floats[i] for i in range(len(p_floats)))
        return float(cum_pv / total_vol)

    @staticmethod
    def obv(
        prices: list[Decimal] | list[float],
        volumes: list[Decimal] | list[float],
    ) -> list[float]:
        """Computes On-Balance Volume (OBV) cumulative series (ADR 0024).

        OBV_t = OBV_{t-1} + V_t if C_t > C_{t-1}, - V_t if C_t < C_{t-1}, else OBV_{t-1}.
        """
        if len(prices) != len(volumes):
            raise ValidationError("prices and volumes must have identical length")
        if len(prices) == 0:
            return []

        p_floats = [float(p) for p in prices]
        v_floats = [float(v) for v in volumes]

        obv_series = [v_floats[0]]
        for i in range(1, len(p_floats)):
            prev_obv = obv_series[-1]
            if p_floats[i] > p_floats[i - 1]:
                obv_series.append(prev_obv + v_floats[i])
            elif p_floats[i] < p_floats[i - 1]:
                obv_series.append(prev_obv - v_floats[i])
            else:
                obv_series.append(prev_obv)

        return obv_series

    @staticmethod
    def mfi(
        prices: list[Decimal] | list[float],
        highs: list[Decimal] | list[float],
        lows: list[Decimal] | list[float],
        volumes: list[Decimal] | list[float],
        period: int = 14,
    ) -> float | None:
        """Computes 14-period Money Flow Index (0-100) (ADR 0024).

        Uses positive and negative raw money flow ratios based on typical price deltas.
        """
        if not (len(prices) == len(highs) == len(lows) == len(volumes)):
            raise ValidationError(
                "prices, highs, lows, and volumes must have identical length"
            )
        if len(prices) <= period or period < 1:
            return None

        p_floats = [float(p) for p in prices]
        h_floats = [float(h) for h in highs]
        l_floats = [float(low_val) for low_val in lows]
        v_floats = [float(v) for v in volumes]

        typical_prices = [
            (h_floats[i] + l_floats[i] + p_floats[i]) / 3.0 for i in range(len(p_floats))
        ]
        raw_money_flows = [
            typical_prices[i] * v_floats[i] for i in range(len(p_floats))
        ]

        pos_flow = 0.0
        neg_flow = 0.0
        for i in range(len(typical_prices) - period, len(typical_prices)):
            if typical_prices[i] > typical_prices[i - 1]:
                pos_flow += raw_money_flows[i]
            elif typical_prices[i] < typical_prices[i - 1]:
                neg_flow += raw_money_flows[i]

        if neg_flow == 0.0:
            return 100.0 if pos_flow > 0.0 else 50.0
        if pos_flow == 0.0:
            return 0.0

        mfr = pos_flow / neg_flow
        mfi_val = 100.0 - (100.0 / (1.0 + mfr))
        return float(mfi_val)

    @staticmethod
    def adx(
        prices: list[Decimal] | list[float],
        highs: list[Decimal] | list[float] | None = None,
        lows: list[Decimal] | list[float] | None = None,
        period: int = 14,
    ) -> dict[str, Any] | None:
        """Computes Welles Wilder Directional Movement Index (ADX) (ADR 0025).

        Requires explicit highs and lows arrays. Raises ValidationError if missing or mismatched.
        Returns dict with: adx, plus_di, minus_di, trend_strength.
        """
        if highs is None or lows is None:
            raise ValidationError("adx requires explicit highs and lows arrays")
        if not (len(prices) == len(highs) == len(lows)):
            raise ValidationError("prices, highs, and lows must have identical length")
        if len(prices) == 0:
            raise ValidationError("input arrays cannot be empty")
        if len(prices) <= period * 2 or period < 1:
            return None

        p_floats = [float(p) for p in prices]
        h_floats = [float(h) for h in highs]
        l_floats = [float(low_val) for low_val in lows]

        plus_dm_list: list[float] = []
        minus_dm_list: list[float] = []
        tr_list: list[float] = []

        for i in range(1, len(p_floats)):
            up_move = h_floats[i] - h_floats[i - 1]
            down_move = l_floats[i - 1] - l_floats[i]

            if up_move > down_move and up_move > 0.0:
                plus_dm = up_move
            else:
                plus_dm = 0.0

            if down_move > up_move and down_move > 0.0:
                minus_dm = down_move
            else:
                minus_dm = 0.0

            tr = max(
                h_floats[i] - l_floats[i],
                abs(h_floats[i] - p_floats[i - 1]),
                abs(l_floats[i] - p_floats[i - 1]),
            )

            plus_dm_list.append(plus_dm)
            minus_dm_list.append(minus_dm)
            tr_list.append(tr)

        def wilder_smooth(values: list[float], p: int) -> list[float]:
            if len(values) < p:
                return []
            first_val = sum(values[:p])
            smoothed = [first_val]
            for val in values[p:]:
                smoothed.append(smoothed[-1] - (smoothed[-1] / float(p)) + val)
            return smoothed

        smoothed_plus_dm = wilder_smooth(plus_dm_list, period)
        smoothed_minus_dm = wilder_smooth(minus_dm_list, period)
        smoothed_tr = wilder_smooth(tr_list, period)

        dx_list: list[float] = []
        for p, m, t in zip(
            smoothed_plus_dm, smoothed_minus_dm, smoothed_tr, strict=False
        ):
            if t <= 0.0:
                continue
            plus_di = (p / t) * 100.0
            minus_di = (m / t) * 100.0
            di_sum = plus_di + minus_di
            if di_sum == 0.0:
                dx = 0.0
            else:
                dx = (abs(plus_di - minus_di) / di_sum) * 100.0
            dx_list.append(dx)

        if len(dx_list) < period:
            return None

        adx_val = sum(dx_list[:period]) / float(period)
        for dx in dx_list[period:]:
            adx_val = (adx_val * float(period - 1) + dx) / float(period)

        current_plus_di = (
            (smoothed_plus_dm[-1] / smoothed_tr[-1]) * 100.0
            if smoothed_tr[-1] > 0.0
            else 0.0
        )
        current_minus_di = (
            (smoothed_minus_dm[-1] / smoothed_tr[-1]) * 100.0
            if smoothed_tr[-1] > 0.0
            else 0.0
        )

        trend = "MODERATE"
        if adx_val > 25.0:
            trend = "STRONG"
        elif adx_val < 20.0:
            trend = "WEAK"

        return {
            "adx": float(adx_val),
            "plus_di": float(current_plus_di),
            "minus_di": float(current_minus_di),
            "trend_strength": trend,
        }
