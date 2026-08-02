from fastapi import Request
from typing import Optional

def get_portfolio_valuator(request: Request):
    return request.app.state.portfolio_valuator

def get_signal_engine(request: Request):
    return request.app.state.signal_engine

def get_storage(request: Request):
    return request.app.state.storage

def get_market_service(request: Request):
    return request.app.state.market_service

def get_portfolio_tracker(request: Request):
    return request.app.state.portfolio_tracker

def get_rebalancer(request: Request):
    return request.app.state.rebalancer

def get_config(request: Request):
    return request.app.state.config

def get_kap_adapter(request: Request):
    return getattr(request.app.state, 'kap_adapter', None)

def get_kap_analyzer(request: Request):
    return getattr(request.app.state, 'kap_analyzer', None)

def get_notification_service(request: Request):
    return getattr(request.app.state, 'notification_service', None)

from fastapi import Depends

def get_signal_service(
    engine=Depends(get_signal_engine),
    storage=Depends(get_storage),
    valuator=Depends(get_portfolio_valuator),
    rebalancer=Depends(get_rebalancer)
):
    from src.services.signals import SignalApplicationService
    return SignalApplicationService(
        engine=engine,
        storage=storage,
        valuator=valuator,
        rebalancer=rebalancer
    )

def get_backtest_service(
    config=Depends(get_config),
    market_service=Depends(get_market_service)
):
    from src.services.backtest import BacktestService
    return BacktestService(
        config=config,
        market_service=market_service
    )
