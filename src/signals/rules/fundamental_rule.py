import logging
import uuid
from datetime import UTC, datetime

import numpy as np

from src.core.models import Signal, SignalType, TradeAction
from src.signals.models import SignalContext
from src.signals.protocols import IRule

logger = logging.getLogger(__name__)


def compute_sector_neutral_modified_z_score(
    value: float, peer_values: list[float]
) -> float:
    """Computes robust sector-relative Modified Z-Score (ADR 0024 / Ticket #30).

    Z_{i, S} = 0.6745 * (X_i - median_S(X)) / MAD_S(X)
    Winsorized strictly to [-3.0, +3.0].
    """
    valid_peers = [float(x) for x in peer_values if not np.isnan(x)]
    if value not in valid_peers:
        valid_peers.append(value)

    if len(valid_peers) < 2:
        return 0.0

    arr = np.array(valid_peers, dtype=np.float64)
    med = float(np.median(arr))
    abs_deviations = np.abs(arr - med)
    mad = float(np.median(abs_deviations))

    if mad > 1e-8:
        z = 0.6745 * (value - med) / mad
    else:
        diff = value - med
        z = 1.0 if diff > 0.0 else (-1.0 if diff < 0.0 else 0.0)

    # Winsorize to [-3.0, +3.0]
    return float(np.clip(z, -3.0, 3.0))


class FundamentalValueRule(IRule):
    """Evaluates sector-neutral fundamental value alpha using Modified Z-Scores (ADR 0024).

    Inverts P/E -> Earnings Yield (E/P) and P/B -> Book-to-Market (B/P) to prevent
    division-by-zero on negative earnings, then evaluates relative cheapness against
    sector peers.
    """

    suppress_on_high_volatility: bool = False
    priority: int = 30

    def __init__(self, min_composite_z: float = 0.0):
        self.min_composite_z = min_composite_z

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        if ctx.pe_ratio is None and ctx.pb_ratio is None:
            return None

        z_ep: float | None = None
        z_bp: float | None = None

        # 1. Earnings Yield (E/P)
        if ctx.pe_ratio is not None and ctx.sector_pe_peers:
            ep_val = 1.0 / ctx.pe_ratio if ctx.pe_ratio > 0 else -1.0
            ep_peers = [1.0 / p if p > 0 else -1.0 for p in ctx.sector_pe_peers]
            z_ep = compute_sector_neutral_modified_z_score(ep_val, ep_peers)

        # 2. Book-to-Market (B/P)
        if ctx.pb_ratio is not None and ctx.sector_pb_peers:
            bp_val = 1.0 / ctx.pb_ratio if ctx.pb_ratio > 0 else -1.0
            bp_peers = [1.0 / p if p > 0 else -1.0 for p in ctx.sector_pb_peers]
            z_bp = compute_sector_neutral_modified_z_score(bp_val, bp_peers)

        if z_ep is not None and z_bp is not None:
            composite_z = 0.5 * z_ep + 0.5 * z_bp
        elif z_ep is not None:
            composite_z = z_ep
        elif z_bp is not None:
            composite_z = z_bp
        else:
            return None

        if composite_z >= self.min_composite_z:
            confidence = min(90, int(50 + (composite_z / 3.0) * 35))
            ep_str = f"{z_ep:+.2f}" if z_ep is not None else "N/A"
            bp_str = f"{z_bp:+.2f}" if z_bp is not None else "N/A"

            return Signal(
                signal_type=SignalType.FUNDAMENTAL_VALUE,
                asset_code=ctx.asset_code,
                action=TradeAction.BUY,
                confidence=confidence,
                message=(
                    f"Fundamental Value BUY for {ctx.asset_code} ({ctx.sector}): "
                    f"Sector Modified Z-Score = {composite_z:+.2f} (E/P Z: {ep_str}, "
                    f"B/P Z: {bp_str}). Undervalued relative to sector peers."
                ),
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )

        return None
