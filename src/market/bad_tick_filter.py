import logging
import math
import statistics
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from src.core.models import (
    AnomalyResolution,
    AnomalyType,
    AssetType,
    PriceAnomalyRecord,
    PricePoint,
)

logger = logging.getLogger(__name__)

# Standard round split multiplier ratios for corporate action recognition
KNOWN_SPLIT_RATIOS = (2.0, 5.0, 10.0, 20.0, 50.0, 100.0, 500.0, 1000.0, 10000.0)

# Empirical daily log-return variance priors (MAD) when rolling sample size N < 30
TAXONOMY_MAD_PRIORS: dict[AssetType, float] = {
    AssetType.MONEY_MARKET: 0.0005,
    AssetType.FIXED_INCOME: 0.0020,
    AssetType.TEFAS_FUND: 0.0120,
    AssetType.BES_FUND: 0.0120,
    AssetType.EQUITY: 0.0150,
    AssetType.FOREIGN_EQUITY: 0.0180,
    AssetType.GOLD: 0.0150,
    AssetType.CURRENCY: 0.0080,
    AssetType.DEPOSIT: 0.0002,
    AssetType.CASH: 0.0001,
    AssetType.IPO: 0.0300,
}

# Outlier trigger sensitivity multipliers per asset taxonomy
TAXONOMY_Z_THRESHOLDS: dict[AssetType, float] = {
    AssetType.MONEY_MARKET: 3.5,
    AssetType.FIXED_INCOME: 4.0,
    AssetType.TEFAS_FUND: 5.0,
    AssetType.BES_FUND: 5.0,
    AssetType.EQUITY: 5.0,
    AssetType.FOREIGN_EQUITY: 5.5,
    AssetType.GOLD: 5.5,
    AssetType.CURRENCY: 5.0,
    AssetType.DEPOSIT: 3.0,
    AssetType.CASH: 3.0,
    AssetType.IPO: 6.5,
}

# Maximum daily statutory price band for BIST spot equities (+-10.0% + 0.5% margin)
BIST_STATUTORY_MAX_RETURN = math.log(1.0 + 0.105)


class ModifiedZScoreCalculator:
    """Computes non-parametric outlier Modified Z-Scores using Rolling Median Absolute Deviation (MAD)."""

    def __init__(self, window_size: int = 30) -> None:
        self.window_size = window_size

    def compute_z_score(
        self,
        current_return: float,
        recent_returns: list[float],
        asset_type: AssetType,
    ) -> float:
        """Calculates Modified Z-Score: 0.6745 * |r_t - median(r)| / max(MAD, MAD_prior)."""
        prior_mad = TAXONOMY_MAD_PRIORS.get(asset_type, 0.0100)

        if not recent_returns or len(recent_returns) < 5:
            median_ret = 0.0
            mad = prior_mad
        else:
            window = recent_returns[-self.window_size :]
            median_ret = statistics.median(window)
            deviations = [abs(r - median_ret) for r in window]
            mad = statistics.median(deviations)
            if mad <= 0.0:
                mad = prior_mad

        effective_mad = max(mad, prior_mad)
        return float((0.6745 * abs(current_return - median_ret)) / effective_mad)


class TemporalReversionAnalyzer:
    """Analyzes multi-point temporal price paths to disambiguate spikes, splits, and multi-day errors."""

    def __init__(self, split_tolerance: float = 0.10) -> None:
        self.split_tolerance = split_tolerance

    def is_round_split_candidate(
        self, p_prev: Decimal, p_curr: Decimal
    ) -> tuple[bool, float]:
        """Checks if price drop p_prev / p_curr approximates a standard round corporate action split."""
        if p_curr <= Decimal("0") or p_prev <= Decimal("0"):
            return False, 1.0

        ratio = float(p_prev / p_curr)
        for standard_ratio in KNOWN_SPLIT_RATIOS:
            if abs(ratio - standard_ratio) / standard_ratio <= self.split_tolerance:
                return True, standard_ratio
            # Also check reverse split (e.g. 1:10)
            inv_ratio = 1.0 / standard_ratio
            if abs(ratio - inv_ratio) / inv_ratio <= self.split_tolerance:
                return True, inv_ratio

        return False, 1.0

    def is_single_day_reversion(
        self,
        p_prev: Decimal,
        p_curr: Decimal,
        p_next: Decimal,
        asset_type: AssetType,
    ) -> bool:
        """Checks if price returns to pre-anomaly baseline on the subsequent tick (3-point test)."""
        if p_prev <= Decimal("0") or p_next <= Decimal("0") or p_curr <= Decimal("0"):
            return True

        prior_mad = TAXONOMY_MAD_PRIORS.get(asset_type, 0.0100)
        # Log drift between t-1 and t+1
        drift = abs(math.log(float(p_next / p_prev)))
        # Log displacement of current tick
        spike_magnitude = abs(math.log(float(p_curr / p_prev)))

        # If t-1 to t+1 drift is small (< 3 * prior MAD) while current displacement is large
        return drift <= (prior_mad * 3.5) and spike_magnitude > drift


class BadTickFilter:
    """Institutional 3-Tier Dynamic and Statistical Bad-Tick Filtering Service."""

    def __init__(
        self,
        window_size: int = 30,
        max_consecutive_errors: int = 5,
        split_tolerance_pct: float = 0.10,
    ) -> None:
        self.window_size = window_size
        self.max_consecutive_errors = max_consecutive_errors
        self.z_calculator = ModifiedZScoreCalculator(window_size=window_size)
        self.reversion_analyzer = TemporalReversionAnalyzer(
            split_tolerance=split_tolerance_pct
        )

    def clean_series(
        self,
        asset_code: str,
        asset_type: AssetType,
        series: list[PricePoint],
    ) -> tuple[list[PricePoint], list[PriceAnomalyRecord]]:
        """Sanitizes a historical PricePoint series and produces an audit record of all detected anomalies."""
        if not series:
            return [], []

        sanitized: list[PricePoint] = []
        anomalies: list[PriceAnomalyRecord] = []
        recent_returns: list[float] = []

        last_valid_price: Decimal | None = None
        consecutive_error_count = 0
        z_threshold = TAXONOMY_Z_THRESHOLDS.get(asset_type, 5.0)

        for i, point in enumerate(series):
            raw_p = point.price
            point_date = point.date
            now_dt = datetime.now(UTC)

            # --- Tier 1: Physical Invariance Bounds ---
            if raw_p <= Decimal("0"):
                consecutive_error_count += 1
                is_halted = consecutive_error_count > self.max_consecutive_errors
                res = (
                    AnomalyResolution.FEED_HALTED
                    if is_halted
                    else AnomalyResolution.AUTO_CORRECTED
                )
                imputed = (
                    last_valid_price
                    if (last_valid_price and not is_halted)
                    else Decimal("0.0")
                )

                anom = PriceAnomalyRecord(
                    id=str(uuid.uuid4()),
                    asset_code=asset_code,
                    asset_type=asset_type,
                    anomaly_date=point_date,
                    raw_price=raw_p,
                    imputed_price=imputed,
                    z_score=999.0,
                    anomaly_type=AnomalyType.STATUTORY_VIOLATION,
                    resolution=res,
                    details=f"Non-positive price ({raw_p}) violation.",
                    created_at=now_dt,
                )
                anomalies.append(anom)
                sanitized.append(
                    PricePoint(
                        date=point_date, price=imputed, high=imputed, low=imputed
                    )
                )
                continue

            # First tick baseline initialization
            if last_valid_price is None:
                last_valid_price = raw_p
                consecutive_error_count = 0
                sanitized.append(point)
                continue

            # Calculate daily log-return
            ret = math.log(float(raw_p / last_valid_price))

            # --- Tier 1: BIST Statutory Bound ---
            bist_violation = (
                asset_type == AssetType.EQUITY and abs(ret) > BIST_STATUTORY_MAX_RETURN
            )

            # --- Tier 2: Statistical Modified Z-Score ---
            z_score = self.z_calculator.compute_z_score(ret, recent_returns, asset_type)
            is_statistical_anomaly = z_score > z_threshold or bist_violation

            if not is_statistical_anomaly:
                # Valid clean price point
                last_valid_price = raw_p
                consecutive_error_count = 0
                recent_returns.append(ret)
                sanitized.append(point)
                continue

            # --- Tier 3: Temporal Disambiguation ---
            consecutive_error_count += 1
            has_next = i + 1 < len(series)
            p_next = series[i + 1].price if has_next else None

            # Check for Corporate Action Fund Split candidate
            is_split, split_ratio = self.reversion_analyzer.is_round_split_candidate(
                last_valid_price, raw_p
            )
            # If non-reverting step-function matching round split ratio
            if is_split and p_next and abs(math.log(float(p_next / raw_p))) < 0.05:
                anom = PriceAnomalyRecord(
                    id=str(uuid.uuid4()),
                    asset_code=asset_code,
                    asset_type=asset_type,
                    anomaly_date=point_date,
                    raw_price=raw_p,
                    imputed_price=raw_p,
                    z_score=z_score,
                    anomaly_type=AnomalyType.UNRECORDED_SPLIT,
                    resolution=AnomalyResolution.CONFIRMED_SPLIT,
                    details=f"Unrecorded split candidate detected ({split_ratio:.1f}:1 ratio).",
                    created_at=now_dt,
                )
                anomalies.append(anom)
                last_valid_price = raw_p
                consecutive_error_count = 0
                recent_returns.append(0.0)
                sanitized.append(point)
                continue

            # Check if isolated single-day spike reverting on next day
            is_spike = False
            if p_next:
                is_spike = self.reversion_analyzer.is_single_day_reversion(
                    last_valid_price, raw_p, p_next, asset_type
                )
            elif not has_next:
                # Terminal tick in batch -> treat as single-day spike
                is_spike = True

            if is_spike and consecutive_error_count <= self.max_consecutive_errors:
                imputed = last_valid_price
                anom = PriceAnomalyRecord(
                    id=str(uuid.uuid4()),
                    asset_code=asset_code,
                    asset_type=asset_type,
                    anomaly_date=point_date,
                    raw_price=raw_p,
                    imputed_price=imputed,
                    z_score=z_score,
                    anomaly_type=AnomalyType.SINGLE_DAY_SPIKE,
                    resolution=AnomalyResolution.AUTO_CORRECTED,
                    details=f"Single-day spike ({ret * 100:.1f}%, Z={z_score:.1f}) forward-filled.",
                    created_at=now_dt,
                )
                anomalies.append(anom)
                sanitized.append(
                    PricePoint(
                        date=point_date, price=imputed, high=imputed, low=imputed
                    )
                )
                continue

            # Multi-day error or feed halt
            is_halted = consecutive_error_count > self.max_consecutive_errors
            res = (
                AnomalyResolution.FEED_HALTED
                if is_halted
                else AnomalyResolution.AUTO_CORRECTED
            )
            imputed = last_valid_price if not is_halted else raw_p

            anom = PriceAnomalyRecord(
                id=str(uuid.uuid4()),
                asset_code=asset_code,
                asset_type=asset_type,
                anomaly_date=point_date,
                raw_price=raw_p,
                imputed_price=imputed,
                z_score=z_score,
                anomaly_type=AnomalyType.MULTI_DAY_ANOMALY
                if not bist_violation
                else AnomalyType.STATUTORY_VIOLATION,
                resolution=res,
                details=f"Consecutive anomaly run ({consecutive_error_count} days).",
                created_at=now_dt,
            )
            anomalies.append(anom)
            sanitized.append(
                PricePoint(date=point_date, price=imputed, high=imputed, low=imputed)
            )

        return sanitized, anomalies

    def validate_streaming_tick(
        self,
        asset_code: str,
        asset_type: AssetType,
        tick_date: date,
        raw_price: Decimal,
        recent_history: list[PricePoint],
    ) -> tuple[Decimal, PriceAnomalyRecord | None]:
        """Validates an incoming single-day streaming tick without lookahead."""
        now_dt = datetime.now(UTC)

        if raw_price <= Decimal("0"):
            last_p = recent_history[-1].price if recent_history else Decimal("0.0")
            anom = PriceAnomalyRecord(
                id=str(uuid.uuid4()),
                asset_code=asset_code,
                asset_type=asset_type,
                anomaly_date=tick_date,
                raw_price=raw_price,
                imputed_price=last_p,
                z_score=999.0,
                anomaly_type=AnomalyType.STATUTORY_VIOLATION,
                resolution=AnomalyResolution.QUARANTINED,
                details=f"Non-positive streaming tick ({raw_price}).",
                created_at=now_dt,
            )
            return last_p, anom

        if not recent_history:
            return raw_price, None

        last_p = recent_history[-1].price
        ret = math.log(float(raw_price / last_p))

        # Tier 1: BIST statutory check
        bist_violation = (
            asset_type == AssetType.EQUITY and abs(ret) > BIST_STATUTORY_MAX_RETURN
        )

        # Tier 2: Modified Z-Score
        recent_returns: list[float] = []
        for i in range(1, len(recent_history)):
            p0 = recent_history[i - 1].price
            p1 = recent_history[i].price
            if p0 > Decimal("0") and p1 > Decimal("0"):
                recent_returns.append(math.log(float(p1 / p0)))

        z_score = self.z_calculator.compute_z_score(ret, recent_returns, asset_type)
        z_threshold = TAXONOMY_Z_THRESHOLDS.get(asset_type, 5.0)

        if z_score > z_threshold or bist_violation:
            anom = PriceAnomalyRecord(
                id=str(uuid.uuid4()),
                asset_code=asset_code,
                asset_type=asset_type,
                anomaly_date=tick_date,
                raw_price=raw_price,
                imputed_price=last_p,
                z_score=z_score,
                anomaly_type=AnomalyType.SINGLE_DAY_SPIKE
                if not bist_violation
                else AnomalyType.STATUTORY_VIOLATION,
                resolution=AnomalyResolution.QUARANTINED,
                details=f"Streaming tick outlier (Z={z_score:.1f}) quarantined; provisionally forward-filled.",
                created_at=now_dt,
            )
            return last_p, anom

        return raw_price, None
