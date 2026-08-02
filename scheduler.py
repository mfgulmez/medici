"""
Medici — Scheduler

Runs scheduled tasks: data fetching, signal evaluation, portfolio snapshots,
and email notifications at configured intervals.

Can be run standalone or integrated with Windows Task Scheduler.
"""

import logging
import os
import sys
import time
from datetime import datetime, date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import schedule

from main import build_app, CONFIG_PATH
from src.core.config import load_config
from src.core.models import PriceSnapshot, AssetType
from src.signals.models import SignalContext

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger('scheduler')


class MediciScheduler:
    """Manages scheduled investment tracking tasks."""

    def __init__(self, components: dict):
        self._market = components['market_service']
        self._tracker = components['tracker']
        self._valuator = components['valuator']
        self._rebalancer = components['rebalancer']
        self._signal_engine = components['signal_engine']
        self._notification = components['notification_service']
        self._storage = components['storage']
        self._repository = components['repository']
        self._config = components['config']
        self._kap_adapter = components.get('kap_adapter')
        self._kap_analyzer = components.get('kap_analyzer')
        
        from src.signals.regime_detector import CompositeRegimeDetector
        self._regime_detector = CompositeRegimeDetector()

    def fetch_and_cache_prices(self):
        """Fetch current market data and cache price snapshots."""
        logger.info('Fetching market data...')
        try:
            summary = self._market.get_market_summary()
            logger.info(f'Market data fetched: {len(summary)} items')

            # Save price snapshots for historical tracking
            now = datetime.now()
            for key, value in summary.items():
                if key not in ('policy_rate', 'last_updated'):
                    snapshot = PriceSnapshot(
                        asset_code=str(key),
                        price=value if hasattr(value, 'quantize') else __import__('decimal').Decimal(str(value)),
                        timestamp=now,
                    )
                    self._storage.save_price_snapshot(snapshot)

            logger.info('Price snapshots saved.')
        except Exception as e:
            logger.error(f'Failed to fetch market data: {e}')

    def take_portfolio_snapshot(self):
        """Save a portfolio snapshot for performance tracking."""
        logger.info('Taking portfolio snapshot...')
        try:
            snapshot = self._valuator.get_portfolio_snapshot()
            self._storage.save_portfolio_snapshot(snapshot)
            logger.info(f'Portfolio snapshot: {snapshot.total_value} TL')
        except Exception as e:
            logger.error(f'Failed to take portfolio snapshot: {e}')

    def evaluate_signals(self):
        """Run signal evaluation on all holdings."""
        logger.info('Evaluating signals...')
        try:
            holdings = self._tracker.get_holdings()
            if not holdings:
                logger.info('No holdings to evaluate.')
                return

            contexts = []
            for holding in holdings:
                try:
                    current_price = self._market.get_fund_price(holding.asset_code)
                    # Try to get price history for technical indicators
                    try:
                        history = self._market.get_fund_history(
                            holding.asset_code,
                            start_date=date.today().replace(month=max(1, date.today().month - 3)),
                            end_date=date.today()
                        )
                    except Exception:
                        history = []

                    policy_rate = self._market.get_policy_rate()

                    ctx = SignalContext(
                        asset_code=holding.asset_code,
                        current_price=current_price,
                        cost_basis=holding.cost_basis,
                        price_history=history,
                        policy_rate=policy_rate,
                        inflation_rate=0.32,  # Updated periodically from config
                        asset_type=holding.asset_type,
                    )
                    contexts.append(ctx)
                except Exception as e:
                    logger.warning(f'Could not build context for {holding.asset_code}: {e}')

            # Evaluate non-held target assets for opportunity signals
            held_codes = {h.asset_code for h in holdings}
            for target in self._config.portfolio.targets:
                if target.asset_code not in held_codes and target.asset_code != 'IPO_FUND':
                    try:
                        price = self._market.get_fund_price(target.asset_code)
                        if price and price > 0:
                            try:
                                history = self._market.get_fund_history(
                                    target.asset_code,
                                    start_date=date.today().replace(month=max(1, date.today().month - 3)),
                                    end_date=date.today()
                                )
                            except Exception:
                                history = []
                            ctx = SignalContext(
                                asset_code=target.asset_code,
                                current_price=price,
                                price_history=history,
                                policy_rate=self._market.get_policy_rate(),
                                inflation_rate=0.32,
                                asset_type=target.asset_type,
                            )
                            contexts.append(ctx)
                    except Exception as e:
                        logger.warning(f'Could not build context for target {target.asset_code}: {e}')

            new_signals = []
            if contexts:
                new_signals = self._signal_engine.evaluate(contexts)
                
            active_ipos = self._market.get_active_ipos()
            held_asset_codes = {h.asset_code for h in holdings}
            unheld_active_ipos = [ipo for ipo in active_ipos if ipo['asset_code'] not in held_asset_codes]
            current_regime = self._signal_engine.evaluate_market_regime()
            ipo_signals = self._signal_engine.evaluate_ipos(unheld_active_ipos, market_regime=current_regime)
            
            all_new_signals = new_signals + ipo_signals
            
            if all_new_signals:
                logger.info(f'Generated {len(all_new_signals)} new signal(s)')
                for signal in all_new_signals:
                    try:
                        self._notification.send_signal_alert(signal)
                        logger.info(f'Alert sent for signal: {signal.signal_type.value} on {signal.asset_code}')
                    except Exception as e:
                        logger.error(f'Failed to send signal alert: {e}')
            else:
                logger.info('No new signals generated.')
                
            # Check for Regime Shifts
            try:
                price_histories = {}
                for holding in holdings:
                    try:
                        hist = self._market.get_fund_history(
                            holding.asset_code,
                            start_date=date.today().replace(month=max(1, date.today().month - 3)),
                            end_date=date.today()
                        )
                        if hist:
                            price_histories[holding.asset_code] = hist
                    except Exception:
                        pass
                
                # Fetch TIE as well to ensure trend proxy exists
                if 'TIE' not in price_histories:
                    try:
                        tie_hist = self._market.get_fund_history(
                            'TIE',
                            start_date=date.today().replace(month=max(1, date.today().month - 3)),
                            end_date=date.today()
                        )
                        if tie_hist:
                            price_histories['TIE'] = tie_hist
                    except Exception:
                        pass

                market_data = {
                    'price_histories': price_histories,
                    'policy_rate': self._market.get_policy_rate(),
                    'inflation': 0.32
                }
                new_regime = self._regime_detector.detect_regime(market_data)
            except Exception as e:
                logger.warning(f"Advanced regime detection failed: {e}")
                new_regime = self._signal_engine.evaluate_market_regime()
                
            current_regime = self._config.portfolio.active_regime
            
            if new_regime != current_regime:
                logger.info(f'Regime shift detected: {current_regime.value} -> {new_regime.value}')
                self._config.portfolio.active_regime = new_regime
                from src.core.config import save_config
                save_config(self._config, CONFIG_PATH)
                
                self._notification._notifier.send_alert(
                    'Market Regime Shift Detected',
                    f'The market regime has automatically shifted from {current_regime.value} to {new_regime.value} '
                    f'based on active technical and macro signals.\n\n'
                    f'Target allocations have been updated. The rebalancer will evaluate drift at the next scheduled check.'
                )
                
        except Exception as e:
            logger.error(f'Signal evaluation failed: {e}')

    def check_kap_disclosures(self):
        """Fetch and evaluate recent KAP disclosures."""
        if not self._config.kap.enabled:
            return

        if not self._kap_adapter or not self._kap_analyzer:
            logger.warning('KAP adapter or analyzer not initialized. Skipping KAP check.')
            return

        # Only run during market hours (09:30 - 18:30) on weekdays
        now = datetime.now()
        if now.weekday() >= 5:
            return
        current_minute = now.hour * 60 + now.minute
        start_minute = 9 * 60 + 30
        end_minute = 18 * 60 + 30
        if not (start_minute <= current_minute <= end_minute):
            return

        logger.info('Checking KAP disclosures...')
        try:
            watched_tickers = list(self._config.kap.watched_tickers)
            
            holdings = self._tracker.get_holdings()
            for h in holdings:
                if h.asset_code not in watched_tickers:
                    watched_tickers.append(h.asset_code)
                    
            try:
                active_ipos = self._market.get_active_ipos()
                for ipo in active_ipos:
                    if ipo.get('status') in ('ACTIVE', 'UPCOMING'):
                        code = ipo.get('asset_code')
                        if code and code not in watched_tickers:
                            watched_tickers.append(code)
            except Exception as e:
                logger.warning(f"Could not fetch active IPOs for KAP watchlist: {e}")

            raw_disc = self._kap_adapter.fetch_recent_disclosures()
            
            triggered_discs = self._signal_engine.evaluate_kap_disclosures(
                raw_disclosures=raw_disc,
                adapter=self._kap_adapter,
                analyzer=self._kap_analyzer,
                watched_tickers=watched_tickers
            )
            
            if triggered_discs:
                logger.info(f"KAP disclosures triggered {len(triggered_discs)} alert(s)!")
                for disc in triggered_discs:
                    try:
                        self._notification.send_kap_alert(disc)
                        logger.info(f"KAP Alert email sent for {disc.stock_code} (index: {disc.disclosure_index})")
                    except Exception as e:
                        logger.error(f"Failed to send KAP alert email: {e}")
            else:
                logger.info('No new KAP alerts triggered.')
                
        except Exception as e:
            logger.error(f'KAP disclosures check failed: {e}')

    def send_daily_report(self):
        """Send daily portfolio summary email."""
        logger.info('Sending daily report...')
        try:
            snapshot = self._valuator.get_portfolio_snapshot()
            signals = self._signal_engine.get_active_signals()
            self._notification.send_daily_report(snapshot, signals)
            logger.info('Daily report sent.')
        except Exception as e:
            logger.error(f'Failed to send daily report: {e}')

    def send_weekly_report(self):
        """Send weekly performance report."""
        logger.info('Sending weekly report...')
        try:
            snapshots = self._repository.get_portfolio_value_history(days=7)
            signals = self._storage.get_signals(active_only=False)
            self._notification.send_weekly_report(snapshots, signals)
            logger.info('Weekly report sent.')
        except Exception as e:
            logger.error(f'Failed to send weekly report: {e}')

    def check_rebalance(self):
        """Check if portfolio needs rebalancing and alert if so."""
        logger.info('Checking rebalance...')
        try:
            summary = self._valuator.get_portfolio_summary()
            if self._rebalancer.needs_rebalance(summary):
                orders = self._rebalancer.generate_rebalance_orders(summary)
                if orders:
                    order_text = '\n'.join(
                        f'  {o.action.value} {o.amount} TL of {o.asset_code} '
                        f'(current: {o.current_weight:.1%} → target: {o.target_weight:.1%})'
                        for o in orders
                    )
                    self._notification._notifier.send_alert(
                        'Rebalance Needed',
                        f'Your portfolio has drifted beyond the 7% threshold.\n\n'
                        f'Suggested orders:\n{order_text}\n\n'
                        f'Execute these trades via İşCep.'
                    )
                    logger.info(f'Rebalance alert sent with {len(orders)} order(s).')
            else:
                logger.info('Portfolio within bounds, no rebalance needed.')
        except Exception as e:
            logger.error(f'Rebalance check failed: {e}')

    def run_all(self):
        """Run all tasks once (for Task Scheduler single-shot mode)."""
        logger.info('=== Running all scheduled tasks ===')
        self.fetch_and_cache_prices()
        self.take_portfolio_snapshot()
        self.evaluate_signals()
        self.check_kap_disclosures()
        self.check_rebalance()
        logger.info('=== All tasks complete ===')


def setup_schedule(scheduler: MediciScheduler, config):
    """Configure the recurring schedule."""
    report_hour = config.notifications.daily_report_hour
    report_minute = config.notifications.daily_report_minute
    report_time = f'{report_hour:02d}:{report_minute:02d}'

    # Fetch market data every 15 minutes during market hours (10:00-18:30 Turkey time)
    schedule.every(15).minutes.do(scheduler.fetch_and_cache_prices)

    # Take portfolio snapshot every hour
    schedule.every(1).hours.do(scheduler.take_portfolio_snapshot)

    # Evaluate signals every 30 minutes
    schedule.every(30).minutes.do(scheduler.evaluate_signals)

    # Check KAP disclosures every 5 minutes
    if config.kap.enabled:
        schedule.every(5).minutes.do(scheduler.check_kap_disclosures)

    # Check rebalance daily at market close
    schedule.every().day.at('18:35').do(scheduler.check_rebalance)

    # Daily report after market close
    schedule.every().day.at(report_time).do(scheduler.send_daily_report)

    # Weekly report on Sundays
    schedule.every().sunday.at('20:00').do(scheduler.send_weekly_report)

    logger.info(f'Schedule configured:')
    logger.info(f'  - Market data: every 15 min')
    logger.info(f'  - Portfolio snapshot: every 1 hour')
    logger.info(f'  - Signal evaluation: every 30 min')
    if config.kap.enabled:
        logger.info(f'  - KAP disclosures check: every 5 min')
    logger.info(f'  - Rebalance check: daily at 18:35')
    logger.info(f'  - Daily report: daily at {report_time}')
    logger.info(f'  - Weekly report: Sundays at 20:00')


def main():
    """Run the scheduler in continuous mode."""
    config = load_config(CONFIG_PATH)
    components = build_app(config)
    scheduler = MediciScheduler(components)

    # Check for single-shot mode (used by Windows Task Scheduler)
    if '--once' in sys.argv:
        scheduler.run_all()
        if '--daily-report' in sys.argv:
            scheduler.send_daily_report()
        components['storage'].close()
        return

    # Continuous mode
    setup_schedule(scheduler, config)
    logger.info('Scheduler running. Press Ctrl+C to stop.')

    try:
        while True:
            schedule.run_pending()
            time.sleep(30)
    except KeyboardInterrupt:
        logger.info('Scheduler stopped.')
    finally:
        components['storage'].close()


if __name__ == '__main__':
    main()
