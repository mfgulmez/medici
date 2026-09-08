from fastapi import APIRouter

from src.dashboard.routes.agent import router as agent_router
from src.dashboard.routes.auth import router as auth_router
from src.dashboard.routes.backtest import router as backtest_router
from src.dashboard.routes.kap import router as kap_router
from src.dashboard.routes.market import router as market_router
from src.dashboard.routes.portfolio import router as portfolio_router
from src.dashboard.routes.shadow import router as shadow_router
from src.dashboard.routes.signals import router as signals_router
from src.dashboard.routes.strategies import router as strategies_router
from src.dashboard.routes.subscription import router as subscription_router
from src.dashboard.routes.sync import router as sync_router

router = APIRouter()

router.include_router(auth_router, tags=["Auth"])
router.include_router(agent_router, tags=["Agent"])
router.include_router(subscription_router, tags=["Subscription"])
router.include_router(portfolio_router, tags=["Portfolio"])
router.include_router(signals_router, tags=["Signals"])
router.include_router(market_router, tags=["Market"])
router.include_router(sync_router, tags=["Sync"])
router.include_router(kap_router, tags=["KAP"])
router.include_router(backtest_router, tags=["Backtest"])
router.include_router(strategies_router, tags=["Strategies"])
router.include_router(shadow_router, tags=["Shadow"])
