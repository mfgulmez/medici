from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from src.core.models import ModelPortfolio
from src.core.ports import ModelPortfolioStoragePort

if TYPE_CHECKING:
    from src.persistence.adapters.sqlite_adapter import SQLiteAdapter

logger = logging.getLogger(__name__)


class ModelPortfolioRepository:
    """Repository for managing ModelPortfolio persistence and lifecycle operations."""

    def __init__(self, storage: ModelPortfolioStoragePort | SQLiteAdapter) -> None:
        self.storage = storage

    def save(self, portfolio: ModelPortfolio) -> None:
        """Insert or update a ModelPortfolio record."""
        self.storage.save_model_portfolio(portfolio)

    def get(self, portfolio_id: str) -> ModelPortfolio | None:
        """Retrieve a ModelPortfolio by ID."""
        return self.storage.get_model_portfolio(portfolio_id)

    def get_active(self) -> ModelPortfolio | None:
        """Retrieve the currently active ModelPortfolio, or None if none is active."""
        return self.storage.get_active_model_portfolio()

    def list_all(self) -> list[ModelPortfolio]:
        """List all ModelPortfolios ordered by creation date descending."""
        return self.storage.list_model_portfolios()

    def activate(self, portfolio_id: str) -> None:
        """Atomically activate the specified ModelPortfolio and deactivate others."""
        self.storage.activate_model_portfolio(portfolio_id)

    def delete(self, portfolio_id: str) -> None:
        """Delete the specified ModelPortfolio."""
        self.storage.delete_model_portfolio(portfolio_id)
