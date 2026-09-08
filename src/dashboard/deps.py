from typing import Any

from fastapi import Request


def get_portfolio_valuator(request: Request) -> Any:
    return getattr(request.app.state, "portfolio_valuator", None)


def get_signal_engine(request: Request) -> Any:
    return getattr(request.app.state, "signal_engine", None)


def get_storage(request: Request) -> Any:
    return getattr(request.app.state, "storage", None)


def get_market_service(request: Request) -> Any:
    return getattr(request.app.state, "market_service", None)


def get_portfolio_tracker(request: Request) -> Any:
    return getattr(request.app.state, "portfolio_tracker", None)


def get_rebalancer(request: Request) -> Any:
    return getattr(request.app.state, "rebalancer", None)


def get_config(request: Request) -> Any:
    return getattr(request.app.state, "config", None)


def get_kap_adapter(request: Request) -> Any:
    return getattr(request.app.state, "kap_adapter", None)


def get_kap_analyzer(request: Request) -> Any:
    return getattr(request.app.state, "kap_analyzer", None)


def get_notification_service(request: Request) -> Any:
    return getattr(request.app.state, "notification_service", None)


from fastapi import Depends


def get_signal_service(
    engine: Any = Depends(get_signal_engine),
    storage: Any = Depends(get_storage),
    valuator: Any = Depends(get_portfolio_valuator),
    rebalancer: Any = Depends(get_rebalancer),
) -> Any:
    from src.services.signals import SignalApplicationService

    return SignalApplicationService(
        engine=engine, storage=storage, valuator=valuator, rebalancer=rebalancer
    )


def get_backtest_service(
    config: Any = Depends(get_config), market_service: Any = Depends(get_market_service)
) -> Any:
    from src.services.backtest import BacktestService

    return BacktestService(config=config, market_service=market_service)


def get_sync_coordinator(
    config: Any = Depends(get_config),
    storage: Any = Depends(get_storage),
    tracker: Any = Depends(get_portfolio_tracker),
) -> Any:
    from src.sync.coordinator import SyncCoordinator

    sync_cfg = getattr(config, "sync", config)
    return SyncCoordinator(config=sync_cfg, storage=storage, tracker=tracker)


def get_backtest_store() -> Any:
    from src.backtest.result_store import BacktestResultStore

    return BacktestResultStore()


def get_optimizer_store() -> Any:
    from src.backtest.result_store import OptimizerResultStore

    return OptimizerResultStore()


def get_market_query_service(
    market_service: Any = Depends(get_market_service),
) -> Any:
    from src.services.market import MarketQueryService

    return MarketQueryService(market_service)


def get_model_portfolio_repo(
    storage: Any = Depends(get_storage),
) -> Any:
    from src.persistence.model_portfolio_repository import ModelPortfolioRepository

    return ModelPortfolioRepository(storage)


def get_authenticated_user(request: Request) -> Any:
    """Dependency helper extracting authenticated user from HttpOnly cookie or Bearer fallback."""
    from fastapi import HTTPException

    from src.core.models import SubscriptionStatus, User, UserTier

    # 1. Check session cookie
    token = request.cookies.get("medici_session", "").strip()

    # 2. Fallback to Authorization: Bearer <token>
    if not token:
        auth_header = request.headers.get("Authorization", "").strip()
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()

    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")

    from src.dashboard.server import _SESSION_STORE, _validate_session

    if not _validate_session(token):
        raise HTTPException(status_code=401, detail="Invalid or expired session")

    session = _SESSION_STORE.get(token)
    if not session:
        raise HTTPException(status_code=401, detail="Session not found")

    user_id = session.get("user_id")
    storage = getattr(request.app.state, "storage", None)
    if storage and user_id:
        db_user = storage.get_user_by_id(user_id)
        if db_user and isinstance(db_user, User):
            return db_user

    return User(
        id=str(user_id or "usr_session"),
        email=str(session.get("email", "")),
        password_hash="",
        name=str(session.get("name", "System Operator")),
        tier=UserTier(session.get("tier", "admin")),
        subscription_status=SubscriptionStatus(
            session.get("subscription_status", "active")
        ),
    )
