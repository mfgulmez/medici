from typing import List, Any
import logging
from src.core.models import Signal, AssetType, MarketRegime, SignalType, TradeAction, KAPDisclosure
from src.core.ports import StoragePort
from src.signals.models import SignalContext
from src.signals.rules import StrategyRules

logger = logging.getLogger(__name__)

class SignalEngine:
    """Orchestrates signal generation from all rule sources."""
    
    def __init__(self, rules: StrategyRules, storage: StoragePort):
        self._rules = rules
        self._storage = storage
    
    def evaluate(self, contexts: List[SignalContext]) -> List[Signal]:
        """Run all rules against all asset contexts."""
        new_signals = []
        active_signals = self.get_active_signals()
        
        # Build set of (asset_code, signal_type) for currently active signals
        active_pairs = {(s.asset_code, s.signal_type) for s in active_signals}
        
        for ctx in contexts:
            # Generate potential signals
            candidates = [
                self._rules.check_dip_buy(ctx),
                self._rules.check_profit_take(ctx),
                self._rules.check_rsi(ctx),
                self._rules.check_sma_crossover(ctx),
                self._rules.check_rate_cut(ctx),
            ]
            
            # Use TIE or general EQUITY as market proxy for volatility override
            if ctx.asset_type == AssetType.EQUITY:
                candidates.append(self._rules.check_volatility(ctx))
                candidates.append(self._rules.check_taban_lockup(ctx))
                
            if ctx.asset_type == AssetType.IPO:
                candidates.append(self._rules.check_ceiling_break(ctx))

            
            for sig in candidates:
                if sig is not None:
                    # Deduplicate
                    if (sig.asset_code, sig.signal_type) not in active_pairs:
                        new_signals.append(sig)
                        active_pairs.add((sig.asset_code, sig.signal_type))
                        
        # Save new signals to storage
        for sig in new_signals:
            if hasattr(self._storage, 'save_signal'):
                self._storage.save_signal(sig)
            
        return new_signals
    
    def evaluate_ipos(self, active_ipos: list[dict], market_regime: MarketRegime | None = None) -> List[Signal]:
        """Evaluate upcoming IPOs for alerts with market regime gating."""
        if market_regime is None:
            market_regime = self.evaluate_market_regime()

        new_signals = []
        active_signals = self.get_active_signals()
        active_pairs = {(s.asset_code, s.signal_type) for s in active_signals}
        
        candidates = self._rules.check_ipo_alert(active_ipos, market_regime=market_regime)
        for sig in candidates:
            if (sig.asset_code, sig.signal_type) not in active_pairs:
                new_signals.append(sig)
                active_pairs.add((sig.asset_code, sig.signal_type))
                
        for sig in new_signals:
            if hasattr(self._storage, 'save_signal'):
                self._storage.save_signal(sig)
                
        return new_signals
    
    def deactivate_signal(self, signal_id: str) -> None:
        """Mark a signal as inactive (acted upon or dismissed)."""
        if hasattr(self._storage, 'get_signal') and hasattr(self._storage, 'save_signal'):
            signal = self._storage.get_signal(signal_id)
            if signal:
                signal.is_active = False
                self._storage.save_signal(signal)
    
    def get_active_signals(self) -> List[Signal]:
        """Get all currently active signals."""
        if hasattr(self._storage, 'get_signals'):
            return self._storage.get_signals(active_only=True)
        return []

    def evaluate_market_regime(self) -> MarketRegime:
        """Determine the current market regime based on active macro and trend signals."""
        active_signals = self.get_active_signals()
        
        has_high_volatility = any(s.signal_type == SignalType.HIGH_VOLATILITY for s in active_signals)
        has_rate_cut = any(s.signal_type == SignalType.RATE_CUT for s in active_signals)
        has_golden_cross = any(s.signal_type == SignalType.SMA_CROSSOVER and s.action == TradeAction.BUY for s in active_signals)
        has_death_cross = any(s.signal_type == SignalType.SMA_CROSSOVER and s.action == TradeAction.SELL for s in active_signals)
        
        # Volatility Override (Circuit Breaker)
        if has_high_volatility:
            return MarketRegime.BEAR
            
        # Bull Market: Rate cuts provide liquidity, or strong upward momentum across assets
        if has_rate_cut or has_golden_cross:
            return MarketRegime.BULL
            
        # Bear Market: Strong downward momentum
        if has_death_cross:
            return MarketRegime.BEAR
            
        return MarketRegime.NEUTRAL

    def evaluate_kap_disclosures(
        self, 
        raw_disclosures: list[dict], 
        adapter: Any, 
        analyzer: Any, 
        watched_tickers: list[str]
    ) -> List[KAPDisclosure]:
        """Process raw KAP disclosures, fetch bodies, run analysis, and produce signals."""
        new_signals = []
        watched = {t.strip().upper() for t in watched_tickers if t.strip()}
        
        active_signals = self.get_active_signals()
        active_pairs = {(s.asset_code, s.signal_type) for s in active_signals}

        for d in raw_disclosures:
            try:
                stock_codes_raw = d.get("stockCodes") or ""
                stock_codes = [c.strip().upper() for c in stock_codes_raw.split(",") if c.strip()]
                
                matched_tickers = [t for t in stock_codes if t in watched]
                if not matched_tickers:
                    continue
                    
                idx = int(d["disclosureIndex"])
                
                # Check if already processed
                if hasattr(self._storage, 'conn'):
                    cur = self._storage.conn.cursor()
                    cur.execute("SELECT 1 FROM kap_disclosures WHERE disclosure_index = ?", (idx,))
                    if cur.fetchone():
                        continue

                # It's a new match! Fetch body
                body_text = adapter.fetch_disclosure_body(idx)
                if not body_text:
                    continue
                
                # Analyze using Gemini/LLM
                company_name = d.get("kapTitle") or d.get("memberTitle") or ""
                subject = d.get("subject") or ""
                summary = d.get("summary") or ""
                
                analysis = analyzer.analyze_disclosure(
                    company_name=company_name,
                    stock_code=matched_tickers[0],
                    subject=subject,
                    summary=summary,
                    body_text=body_text
                )
                
                if not analysis:
                    continue
                
                publish_date_str = d.get("publishDate") or ""
                from datetime import datetime
                try:
                    if " " in publish_date_str:
                        pub_dt = datetime.strptime(publish_date_str, "%d.%m.%Y %H:%M:%S")
                    else:
                        pub_dt = datetime.fromisoformat(publish_date_str)
                except Exception:
                    pub_dt = datetime.now()
                
                import uuid
                disc = KAPDisclosure(
                    id=str(uuid.uuid4())[:12],
                    disclosure_index=idx,
                    stock_code=matched_tickers[0],
                    company_name=company_name,
                    subject=subject,
                    summary=summary,
                    publish_date=pub_dt,
                    disclosure_class=d.get("disclosureClass") or "ODA",
                    event_type=analysis.get("event_type") or "DIGER",
                    sentiment=analysis.get("sentiment") or "NEUTRAL",
                    impact_score=float(analysis.get("impact_score") or 0.0),
                    summary_tr=analysis.get("summary_tr") or "",
                    urgency=analysis.get("urgency") or "LOW",
                    is_processed=True
                )
                
                if hasattr(self._storage, 'save_kap_disclosure'):
                    self._storage.save_kap_disclosure(disc)
                
                sig = self._rules.check_kap_alert(disc)
                if sig:
                    if (sig.asset_code, sig.signal_type) not in active_pairs:
                        new_signals.append(disc) # Return the disclosure instead
                        active_pairs.add((sig.asset_code, sig.signal_type))
                        
                        if hasattr(self._storage, 'save_signal'):
                            self._storage.save_signal(sig)
                            
            except Exception as e:
                logger.error(f"Error processing KAP disclosure {d.get('disclosureIndex')}: {e}")
                
        return new_signals
