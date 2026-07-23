from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from decimal import Decimal
from datetime import datetime
from typing import Any, List, Dict, Optional
import uuid
import os
import logging

logger = logging.getLogger(__name__)

from src.core.models import PortfolioSnapshot, Signal, Trade, Holding, TradeAction, AssetType, SignalType

router = APIRouter()

# These will be set by main.py during app initialization
_portfolio_valuator = None  
_signal_engine = None
_storage = None
_market_service = None
_portfolio_tracker = None
_rebalancer = None
_config = None
_kap_adapter = None
_kap_analyzer = None
_notification_service = None

def init_api(portfolio_valuator, signal_engine, storage, market_service, portfolio_tracker, rebalancer, config, kap_adapter=None, kap_analyzer=None, notification_service=None):
    """Initialize API with dependencies (called from main.py composition root)."""
    global _portfolio_valuator, _signal_engine, _storage, _market_service, _portfolio_tracker, _rebalancer, _config, _kap_adapter, _kap_analyzer, _notification_service
    _portfolio_valuator = portfolio_valuator
    _signal_engine = signal_engine
    _storage = storage
    _market_service = market_service
    _portfolio_tracker = portfolio_tracker
    _rebalancer = rebalancer
    _config = config
    _kap_adapter = kap_adapter
    _kap_analyzer = kap_analyzer
    _notification_service = notification_service


# --- Pydantic response models ---
class PortfolioResponse(BaseModel):
    total_value: str
    total_cost: str
    total_return: str
    total_return_pct: float
    holdings: list[dict[str, Any]]
    allocation: dict[str, float]
    cash_balance: str = '0'

class SignalResponse(BaseModel):
    id: str
    signal_type: str
    asset_code: str
    action: str
    confidence: int
    message: str
    created_at: str
    is_active: bool

class MarketResponse(BaseModel):
    prices: dict[str, str]
    policy_rate: str
    last_updated: str

from pydantic import BaseModel, Field, field_validator

class TradeRequest(BaseModel):
    asset_code: str = Field(max_length=20, pattern=r'^[A-Za-z0-9_]+$')
    asset_type: str = Field(max_length=20)
    action: str = Field(pattern=r'^(BUY|SELL)$')
    quantity: str = Field(max_length=30)
    price: str = Field(max_length=30)
    notes: str = Field(default='', max_length=500)
    timestamp: Optional[str] = Field(default=None, max_length=30)

    @field_validator('quantity', 'price')
    @classmethod
    def validate_decimal(cls, v):
        from decimal import Decimal, InvalidOperation
        try:
            d = Decimal(v)
            if d <= 0:
                raise ValueError('Değer pozitif olmalı')
            return v
        except InvalidOperation:
            raise ValueError('Geçerli bir sayı giriniz')

# --- Endpoints ---

@router.get('/portfolio', response_model=PortfolioResponse)
async def get_portfolio():
    """Get current portfolio summary."""
    try:
        summary = _portfolio_valuator.get_portfolio_summary()
        holdings = []
        for h in summary.holdings:
            holdings.append({
                "asset_code": h.asset_code,
                "asset_type": h.asset_type.value,
                "quantity": str(h.quantity),
                "cost_basis": str(h.cost_basis),
                "current_price": str(h.current_price),
                "current_value": str(h.current_value),
                "pnl": str(h.pnl),
                "pnl_pct": h.pnl_pct,
                "weight": h.weight,
                "net_pnl": str(h.net_pnl),
                "net_pnl_pct": h.net_pnl_pct,
                "buy_valor_days": h.buy_valor_days,
                "sell_valor_days": h.sell_valor_days,
                "stopaj_rate": h.stopaj_rate
            })
        
        return PortfolioResponse(
            total_value=str(summary.total_value),
            total_cost=str(summary.total_cost),
            total_return=str(summary.total_return),
            total_return_pct=summary.total_return_pct,
            holdings=holdings,
            allocation=summary.allocation,
            cash_balance=str(summary.cash_balance)
        )

    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

@router.get('/performance')
async def get_performance(days: int = 30):
    """Get portfolio performance history for charting."""
    try:
        snapshots = _storage.get_portfolio_snapshots()
        snapshots.sort(key=lambda s: s.timestamp)
        recent_snapshots = snapshots[-days:] if days > 0 else snapshots
        result = []
        for snap in recent_snapshots:
            result.append({
                "timestamp": snap.timestamp.isoformat(),
                "total_value": str(snap.total_value),
                "daily_pnl": str(snap.daily_pnl)
            })
        return result
    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

@router.get('/signals', response_model=List[SignalResponse])
async def get_signals(active_only: bool = True):
    """Get trading signals."""
    try:
        signals = _signal_engine.get_active_signals() if active_only else _storage.get_signals()
        result = []
        
        # 1. Generate dynamic rebalance signals on the fly
        summary = _portfolio_valuator.get_portfolio_summary()
        
        # Use actual total value (holdings + cash) for rebalancing
        total_value = summary.total_value
        if total_value == 0:
            # No cash and no holdings — nothing to suggest
            pass
            
        rebalance_orders = _rebalancer.generate_rebalance_orders(summary) if total_value > 0 else []
        from datetime import datetime
        for idx, o in enumerate(rebalance_orders):
            # Don't show SELL signals for assets user doesn't actually hold
            if o.action == TradeAction.SELL and o.current_weight == 0.0:
                continue
                
            # Build a user-friendly message
            if o.action == TradeAction.BUY:
                msg = f"Hedef: %{o.target_weight:.0%} — Şu an: %{o.current_weight:.0%}. ~₺{o.amount:,.0f} alım önerisi."
            else:
                msg = f"Hedef: %{o.target_weight:.0%} — Şu an: %{o.current_weight:.0%}. ~₺{o.amount:,.0f} satış önerisi."
            
            result.append(SignalResponse(
                id=f"reb-{idx}",
                signal_type="REBALANCE",
                asset_code=o.asset_code,
                action=o.action.value,
                confidence=1.0,
                message=msg,
                created_at=datetime.now().isoformat(),
                is_active=True
            ))
            
        # 2. Generate dynamic IPO alerts on the fly
        active_ipos = _market_service.get_active_ipos()
        held_asset_codes = {h.asset_code for h in summary.holdings}
        unheld_active_ipos = [ipo for ipo in active_ipos if ipo['asset_code'] not in held_asset_codes]
        ipo_signals = _signal_engine.evaluate_ipos(unheld_active_ipos)
        
        for s in ipo_signals:
            result.append(SignalResponse(
                id=s.id,
                signal_type=s.signal_type.value,
                asset_code=s.asset_code,
                action=s.action.value,
                confidence=s.confidence,
                message=s.message,
                created_at=s.created_at.isoformat(),
                is_active=s.is_active
            ))
            
        # 3. Append stored active signals (if any background task runs)
        for s in signals:
            result.append(SignalResponse(
                id=s.id,
                signal_type=s.signal_type.value,
                asset_code=s.asset_code,
                action=s.action.value,
                confidence=s.confidence,
                message=s.message,
                created_at=s.created_at.isoformat(),
                is_active=s.is_active
            ))
            
        # Calculate IPO budget
        ipo_target_weight = 0.10 # default 10%
        for t in _rebalancer._config.targets:
            if t.asset_type.value == 'IPO' or t.asset_code == 'IPO_FUND':
                ipo_target_weight = t.target_weight
                break
                
        ipo_budget = float(summary.total_value) * ipo_target_weight
        num_active_ipos = sum(1 for r in result if r.signal_type == 'IPO_ALERT')
        suggested_amount_per_ipo = ipo_budget / num_active_ipos if num_active_ipos > 0 else 0
            
        # 4. Append IPO budget to all IPO alerts
        for r in result:
            if r.signal_type == 'IPO_ALERT' and suggested_amount_per_ipo > 0:
                # To prevent double appending if somehow already there
                if "alım önerisi" not in r.message:
                    r.message += f". ~₺{suggested_amount_per_ipo:,.0f} alım önerisi."
            
        return result
    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

@router.get('/market', response_model=MarketResponse)
async def get_market():
    """Get current market data."""
    try:
        market_data = _market_service.get_market_summary()
        policy_rate = market_data.pop('policy_rate', Decimal('0'))
        # Only include symbols that were successfully fetched (non-zero price)
        prices = {
            k: str(v) for k, v in market_data.items()
            if k != 'last_updated' and v and Decimal(str(v)) > 0
        }
        
        return MarketResponse(
            prices=prices,
            policy_rate=str(policy_rate),
            last_updated=datetime.now().isoformat()
        )
    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

@router.get('/market/all')
async def get_market_all():
    """Get ALL available market data: every TCMB currency + every TEFAS fund."""
    try:
        data = _market_service.get_full_market_data()
        
        currencies = {k: str(v) for k, v in data['currencies'].items() if v and v > 0}
        
        funds = {}
        for code, info in data['funds'].items():
            if info['price'] and info['price'] > 0:
                buy_val = 1
                sell_val = 2
                stopaj_rate = 0.10
                if code in ('TIV', 'TI1', 'IPB', 'PPF'):
                    buy_val = 0
                    sell_val = 0
                elif code in ('TIE', 'TTE', 'AYA', 'YAS', 'HKH', 'MAC'):
                    buy_val = 1
                    sell_val = 2
                    stopaj_rate = 0.0
                elif code in ('YAY', 'AFA', 'AFV'):
                    buy_val = 1
                    sell_val = 3

                funds[code] = {
                    'price': str(info['price']),
                    'name': info.get('name', ''),
                    'kind': info.get('kind', 'YAT'),
                    'buy_valor_days': buy_val,
                    'sell_valor_days': sell_val,
                    'stopaj_rate': stopaj_rate
                }
        
        return {
            'policy_rate': str(data['policy_rate']),
            'gold': str(data['gold']),
            'currencies': currencies,
            'funds': funds,
            'ipos': data.get('ipos', []),
            'last_updated': datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

@router.get('/market/fund_detail')
async def get_fund_detail(code: str):
    """Get detailed fund information including TEFAS valör days and stopaj."""
    try:
        code_upper = code.upper()
        price = _market_service.get_fund_price(code_upper)
        
        valor = {'buy_valor_days': 1, 'sell_valor_days': 2}
        if len(code_upper) == 3 and hasattr(_market_service, 'tefas') and _market_service.tefas:
            try:
                valor = _market_service.tefas.get_fund_valor(code_upper)
            except Exception:
                pass
                
        stopaj_rate = 0.10
        if code_upper in ('TIE', 'TTE', 'TI1', 'AYA', 'YAS', 'HKH', 'MAC'):
            stopaj_rate = 0.0
        elif code_upper in ('TIV', 'IPB', 'PPF'):
            valor = {'buy_valor_days': 0, 'sell_valor_days': 0}
            
        buy_val = valor.get('buy_valor_days', 1)
        sell_val = valor.get('sell_valor_days', 2)

        return {
            'asset_code': code_upper,
            'price': str(price),
            'buy_valor_days': buy_val,
            'sell_valor_days': sell_val,
            'valor_type': f"T+{buy_val} Alış / T+{sell_val} Satış",
            'stopaj_rate': stopaj_rate,
            'cutoff_time': '13:30',
        }
    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')


@router.get('/market/historical')
async def get_historical_price(asset_code: str, date: str):
    """Fetch historical price for a specific asset on a specific date."""
    try:
        from datetime import datetime, timezone
        
        target_date = datetime.strptime(date, "%Y-%m-%d").date()
        
        # Check Gold
        if asset_code == 'GLD':
            try:
                price = _market_service.gold.get_gold_price()
                return {"price": str(price)}
            except:
                pass
                
        # Check TEFAS first
        try:
            if len(asset_code) == 3:
                price = _market_service.tefas.get_fund_price(asset_code, target_date)
                if price > 0:
                    return {"price": str(price)}
        except Exception:
            pass
            
        # Fallback to general market service get_fund_price (looks back 7 days)
        try:
            price = _market_service.get_fund_price(asset_code)
            if price > 0:
                return {"price": str(price)}
        except Exception:
            pass
            
        # Check TCMB
        try:
            rate = _market_service.get_exchange_rate(asset_code)
            if rate > 0:
                return {"price": str(rate)}
        except Exception:
            pass
            
        # Check IPOs
        if _market_service.ipo:
            try:
                price = _market_service.ipo.get_ipo_price(asset_code)
                if price > 0:
                    return {"price": str(price)}
            except Exception:
                pass
            
        return {"price": "0"}

    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

@router.post('/trades')
async def record_trade(trade: TradeRequest):
    """Log a manual trade."""
    try:
        from datetime import timezone
        dt = None
        if trade.timestamp:
            # handle formats like YYYY-MM-DD or ISO 
            if 'T' in trade.timestamp:
                dt = datetime.fromisoformat(trade.timestamp.replace('Z', '+00:00'))
            else:
                dt = datetime.strptime(trade.timestamp, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                
        new_trade = _portfolio_tracker.record_trade(
            asset_code=trade.asset_code,
            asset_type=AssetType(trade.asset_type),
            action=TradeAction(trade.action),
            quantity=Decimal(trade.quantity),
            price=Decimal(trade.price),
            notes=trade.notes,
            timestamp=dt
        )
        return {"status": "success", "trade_id": new_trade.id if hasattr(new_trade, 'id') else getattr(new_trade, 'trade_id', 'unknown')}
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.error(f\'Bad Request: {e}\'); raise HTTPException(status_code=400, detail=\'Geçersiz istek.\')

@router.get('/rebalance')
async def check_rebalance():
    """Check if rebalancing is needed and get suggested orders."""
    try:
        summary = _portfolio_valuator.get_portfolio_summary()
        total_value = summary.total_value
        if total_value == 0:
            return []
            
        orders = _rebalancer.generate_rebalance_orders(summary)
        return [
            {
                "asset_code": o.asset_code,
                "action": o.action.value,
                "amount": str(o.amount),
                "current_weight": o.current_weight,
                "target_weight": o.target_weight,
                "reason": o.reason
            }
            for o in orders
        ]
    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

class BalanceRequest(BaseModel):
    amount: str

@router.get('/balance')
async def get_balance():
    """Get current cash balance."""
    balance = _storage.get_cash_balance()
    return {"balance": str(balance)}

@router.post('/balance')
async def set_balance(req: BalanceRequest):
    """Set cash balance (deposit/withdraw/sync from İşCep)."""
    try:
        amount = Decimal(req.amount)
        if amount < 0:
            raise ValueError("Bakiye negatif olamaz.")
        _storage.set_cash_balance(amount)
        return {"status": "success", "balance": str(amount)}
    except Exception as e:
        logger.error(f\'Bad Request: {e}\'); raise HTTPException(status_code=400, detail=\'Geçersiz istek.\')


# --- Sync Subsystem Endpoints ---

class SyncConfigRequest(BaseModel):
    imap_host: str
    imap_port: int
    imap_username: str
    imap_password: str
    auto_apply_trades: bool
    email_sync_interval_minutes: int

@router.post('/sync/email')
async def run_email_sync():
    """Manual trigger to pull İşBank email statements and reconcile."""
    try:
        from src.sync.coordinator import SyncCoordinator
        coordinator = SyncCoordinator(config=_config.sync, storage=_storage, tracker=_portfolio_tracker)
        result = coordinator.run_email_sync()
        
        # Serialize reconciliation report to dictionary for JSON output
        report_dict = None
        if result.report:
            report_dict = {
                "new_holdings": [
                    {
                        "asset_code": h.asset_code,
                        "asset_type": h.asset_type.value,
                        "quantity": str(h.quantity),
                        "cost_basis": str(h.cost_basis),
                        "current_nav": str(h.current_nav)
                    } for h in result.report.new_holdings
                ],
                "closed_holdings": result.report.closed_holdings,
                "quantity_diffs": [
                    {
                        "asset_code": d["asset_code"],
                        "parsed": str(d["parsed"]),
                        "local": str(d["local"]),
                        "diff": str(d["diff"])
                    } for d in result.report.quantity_diffs
                ],
                "cost_basis_diffs": [
                    {
                        "asset_code": d["asset_code"],
                        "parsed": str(d["parsed"]),
                        "local": str(d["local"]),
                        "diff": str(d["diff"])
                    } for d in result.report.cost_basis_diffs
                ],
                "cash_diff": str(result.report.cash_diff),
                "unmatched_trades": [
                    {
                        "asset_code": t.asset_code,
                        "asset_type": t.asset_type.value,
                        "action": t.action.value,
                        "quantity": str(t.quantity),
                        "price": str(t.price),
                        "date": t.date.isoformat(),
                        "notes": t.notes
                    } for t in result.report.unmatched_trades
                ]
            }
            
        return {
            "status": result.status,
            "timestamp": result.timestamp.isoformat(),
            "report": report_dict,
            "errors": result.errors
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

@router.get('/sync/status')
async def get_sync_status():
    """Retrieve last sync log and settings."""
    try:
        logs = _storage.get_sync_logs(limit=1)
        last_run = None
        if logs:
            l = logs[0]
            last_run = {
                "source": l.source,
                "status": l.status,
                "started_at": l.started_at.isoformat(),
                "completed_at": l.completed_at.isoformat() if l.completed_at else None,
                "summary": l.summary,
                "error_detail": l.error_detail
            }
            
        return {
            "last_run": last_run,
            "config": {
                "imap_host": _config.sync.imap_host,
                "imap_port": _config.sync.imap_port,
                "imap_username": _config.sync.imap_username,
                # obfuscate password for security
                "imap_password": "••••••••" if _config.sync.imap_password else "",
                "auto_apply_trades": _config.sync.auto_apply_trades,
                "email_sync_interval_minutes": _config.sync.email_sync_interval_minutes
            }
        }
    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

@router.get('/sync/history')
async def get_sync_history():
    """Retrieve list of recent sync logs."""
    try:
        logs = _storage.get_sync_logs(limit=20)
        return [
            {
                "id": l.id,
                "source": l.source,
                "status": l.status,
                "started_at": l.started_at.isoformat(),
                "completed_at": l.completed_at.isoformat() if l.completed_at else None,
                "summary": l.summary,
                "error_detail": l.error_detail
            } for l in logs
        ]
    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

@router.get('/sync/pending')
async def get_pending_trades():
    """Retrieve all pending verification trades parsed from statements."""
    try:
        trades = _storage.get_pending_trades()
        return [
            {
                "id": t.id,
                "asset_code": t.asset_code,
                "asset_type": t.asset_type.value,
                "action": t.action.value,
                "quantity": str(t.quantity),
                "price": str(t.price),
                "date": t.date.isoformat(),
                "source": t.source,
                "status": t.status,
                "created_at": t.created_at.isoformat() if t.created_at else None
            } for t in trades
        ]
    except Exception as e:
        logger.error(f\'API Error: {e}\'); raise HTTPException(status_code=500, detail=\'Sunucu hatası oluştu.\')

@router.post('/sync/pending/{trade_id}/approve')
async def approve_pending_trade(trade_id: str):
    """Approve a pending trade and log it into trade history."""
    try:
        trades = _storage.get_pending_trades()
        pending = None
        for t in trades:
            if t.id == trade_id:
                pending = t
                break
                
        if not pending:
            raise HTTPException(status_code=404, detail="Pending trade not found.")
            
        # Log to portfolio tracker
        _portfolio_tracker.record_trade(
            asset_code=pending.asset_code,
            asset_type=pending.asset_type,
            action=pending.action,
            quantity=pending.quantity,
            price=pending.price,
            notes=f"Approved sync: {pending.source}",
            timestamp=pending.date
        )
        
        # Update status in pending table
        _storage.update_pending_trade_status(trade_id, "approved")
        return {"status": "success", "message": f"Trade {trade_id} approved and recorded."}
    except Exception as e:
        logger.error(f\'Bad Request: {e}\'); raise HTTPException(status_code=400, detail=\'Geçersiz istek.\')

@router.post('/sync/pending/{trade_id}/reject')
async def reject_pending_trade(trade_id: str):
    """Reject a pending trade."""
    try:
        _storage.update_pending_trade_status(trade_id, "rejected")
        return {"status": "success", "message": f"Trade {trade_id} rejected."}
    except Exception as e:
        logger.error(f\'Bad Request: {e}\'); raise HTTPException(status_code=400, detail=\'Geçersiz istek.\')

@router.post('/sync/config')
async def save_sync_config(req: SyncConfigRequest):
    """Save sync settings to local config file."""
    try:
        from src.core.config import save_config
        
        # update active config object
        _config.sync.imap_host = req.imap_host
        _config.sync.imap_port = req.imap_port
        _config.sync.imap_username = req.imap_username
        
        # Only overwrite password if user updated it (not obfuscated placeholders)
        if req.imap_password and req.imap_password != "••••••••":
            _config.sync.imap_password = req.imap_password
            
        _config.sync.auto_apply_trades = req.auto_apply_trades
        _config.sync.email_sync_interval_minutes = req.email_sync_interval_minutes
        
        # save config to file
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'config', 'settings.json')
        save_config(_config, config_path)
        
        return {"status": "success", "message": "Sync configuration updated successfully."}
    except Exception as e:
        logger.error(f\'Bad Request: {e}\'); raise HTTPException(status_code=400, detail=\'Geçersiz istek.\')


@router.get('/kap/disclosures')
async def get_kap_disclosures(limit: int = 50):
    """Get recent KAP disclosures from database."""
    try:
        if not _storage or not hasattr(_storage, 'get_kap_disclosures'):
            return []
        disclosures = _storage.get_kap_disclosures(limit=limit)
        return [
            {
                "id": d.id,
                "disclosure_index": d.disclosure_index,
                "stock_code": d.stock_code,
                "company_name": d.company_name,
                "subject": d.subject,
                "summary": d.summary,
                "publish_date": d.publish_date.isoformat(),
                "disclosure_class": d.disclosure_class,
                "event_type": d.event_type,
                "sentiment": d.sentiment,
                "impact_score": d.impact_score,
                "summary_tr": d.summary_tr,
                "urgency": d.urgency,
                "is_processed": d.is_processed
            } for d in disclosures
        ]
    except Exception as e:
        logger.error(f\'Bad Request: {e}\'); raise HTTPException(status_code=400, detail=\'Geçersiz istek.\')


@router.post('/kap/check')
async def trigger_kap_check():
    """Manually trigger a KAP check and return new triggered disclosures."""
    try:
        if not _kap_adapter or not _kap_analyzer or not _signal_engine or not _config:
            raise HTTPException(status_code=400, detail="KAP components not initialized.")
            
        # Build watched tickers
        watched_tickers = list(_config.kap.watched_tickers)
        holdings = _portfolio_tracker.get_holdings()
        for h in holdings:
            if h.asset_code not in watched_tickers:
                watched_tickers.append(h.asset_code)
                
        try:
            active_ipos = _market_service.get_active_ipos()
            for ipo in active_ipos:
                if ipo.get('status') in ('ACTIVE', 'UPCOMING'):
                    code = ipo.get('asset_code')
                    if code and code not in watched_tickers:
                        watched_tickers.append(code)
        except Exception:
            pass

        # Fetch recent disclosures (today)
        raw_disc = _kap_adapter.fetch_recent_disclosures()
        
        # Evaluate disclosures
        triggered = _signal_engine.evaluate_kap_disclosures(
            raw_disclosures=raw_disc,
            adapter=_kap_adapter,
            analyzer=_kap_analyzer,
            watched_tickers=watched_tickers
        )
        
        # Send alerts for any new triggered disclosures
        if triggered and _notification_service:
            for disc in triggered:
                try:
                    _notification_service.send_kap_alert(disc)
                except Exception as e:
                    print(f"Failed to send manual KAP alert: {e}")
                    
        return {
            "status": "success", 
            "message": f"KAP check completed. Found {len(raw_disc)} disclosures today. Triggered {len(triggered)} alerts.",
            "triggered_count": len(triggered)
        }
    except Exception as e:
        logger.error(f\'Bad Request: {e}\'); raise HTTPException(status_code=400, detail=\'Geçersiz istek.\')

