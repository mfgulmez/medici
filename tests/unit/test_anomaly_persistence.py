from datetime import UTC, date, datetime
from decimal import Decimal

from src.core.models import (
    AnomalyResolution,
    AnomalyType,
    AssetType,
    PriceAnomalyRecord,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


def test_price_anomaly_persistence_crud(tmp_path):
    """Verify storing and retrieving PriceAnomalyRecord instances in SQLite."""
    db_path = tmp_path / "test_anomalies.db"
    adapter = SQLiteAdapter(db_path=str(db_path))

    record1 = PriceAnomalyRecord(
        id="anom-001",
        asset_code="GLD",
        asset_type=AssetType.GOLD,
        anomaly_date=date(2023, 1, 2),
        raw_price=Decimal("0.1175"),
        imputed_price=Decimal("1105.50"),
        z_score=142.5,
        anomaly_type=AnomalyType.SINGLE_DAY_SPIKE,
        resolution=AnomalyResolution.AUTO_CORRECTED,
        details="US Holiday COMEX drop forward-filled from previous day",
        created_at=datetime.now(UTC),
    )

    record2 = PriceAnomalyRecord(
        id="anom-002",
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        anomaly_date=date(2023, 1, 3),
        raw_price=Decimal("250.00"),
        imputed_price=Decimal("144.50"),
        z_score=48.2,
        anomaly_type=AnomalyType.STATUTORY_VIOLATION,
        resolution=AnomalyResolution.AUTO_CORRECTED,
        details="BIST +73% limit violation, capped and forward-filled",
        created_at=datetime.now(UTC),
    )

    # Save anomalies
    adapter.save_anomalies([record1, record2])

    # Fetch all anomalies
    all_anomalies = adapter.get_anomalies()
    assert len(all_anomalies) == 2

    # Fetch by asset code
    gld_anomalies = adapter.get_anomalies(asset_code="GLD")
    assert len(gld_anomalies) == 1
    assert gld_anomalies[0].id == "anom-001"
    assert gld_anomalies[0].raw_price == Decimal("0.1175")
    assert gld_anomalies[0].imputed_price == Decimal("1105.50")
    assert gld_anomalies[0].anomaly_type == AnomalyType.SINGLE_DAY_SPIKE
    assert gld_anomalies[0].resolution == AnomalyResolution.AUTO_CORRECTED
