from typing import Any

from fastapi import Request


def get_portfolio_valuator(request: Request) -> Any:
    return request.app.state.portfolio_valuator


def get_signal_engine(request: Request) -> Any:
    return request.app.state.signal_engine


def get_storage(request: Request) -> Any:
    return request.app.state.storage


def get_market_service(request: Request) -> Any:
    return request.app.state.market_service


def get_portfolio_tracker(request: Request) -> Any:
    return request.app.state.portfolio_tracker


def get_rebalancer(request: Request) -> Any:
    return request.app.state.rebalancer


def get_config(request: Request) -> Any:
    return request.app.state.config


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
