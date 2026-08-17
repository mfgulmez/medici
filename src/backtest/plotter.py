import logging
from datetime import datetime

import numpy as np
import plotly.graph_objects as go

from src.backtest.models import BacktestResult, DailySnapshot, TradeRecord

logger = logging.getLogger(__name__)


def _compute_monthly_returns(
    snapshots: list[DailySnapshot],
) -> dict[int, dict[int, float | None]]:
    """
    Compute monthly return percentage for each (year, month).
    Returns dict: year -> {month -> pct, 13 -> ytd_pct}.
    """
    if not snapshots:
        return {}

    monthly_vals: dict[int, dict[int, list[float]]] = {}
    for snap in snapshots:
        dt = datetime.strptime(snap.date, "%Y-%m-%d").date()
        yr, mo = dt.year, dt.month
        val = float(snap.total_value)
        if yr not in monthly_vals:
            monthly_vals[yr] = {}
        if mo not in monthly_vals[yr]:
            monthly_vals[yr][mo] = []
        monthly_vals[yr][mo].append(val)

    res: dict[int, dict[int, float | None]] = {}
    prev_month_end = None
    prev_year_end = None

    for yr in sorted(monthly_vals.keys()):
        res[yr] = {}
        yr_start_val = None
        yr_end_val = None
        for mo in range(1, 13):
            if mo in monthly_vals[yr] and len(monthly_vals[yr][mo]) > 0:
                vals = monthly_vals[yr][mo]
                end_v = vals[-1]
                start_v = prev_month_end if prev_month_end is not None else vals[0]
                if yr_start_val is None:
                    yr_start_val = start_v
                yr_end_val = end_v
                ret_pct = ((end_v - start_v) / start_v) * 100.0 if start_v > 0 else 0.0
                res[yr][mo] = ret_pct
                prev_month_end = end_v
            else:
                res[yr][mo] = None

        ytd_start = prev_year_end if prev_year_end is not None else yr_start_val
        if ytd_start and yr_end_val and ytd_start > 0:
            res[yr][13] = ((yr_end_val - ytd_start) / ytd_start) * 100.0
        else:
            res[yr][13] = 0.0
        prev_year_end = yr_end_val

    return res


def _build_kpi_cards_html(res: BacktestResult) -> str:
    """Build HTML snippet for Executive Summary KPI dashboard cards."""

    def fmt_num(
        v: float | None, suffix: str = "", default: str = "N/A", decimals: int = 2
    ) -> str:
        if v is None or np.isnan(v):
            return default
        return f"{v:.{decimals}f}{suffix}"

    # Calculate CAGR
    cagr_val = res.cagr * 100.0 if res.cagr is not None else None
    cagr_str = fmt_num(cagr_val, "%")

    real_cagr_val = res.real_cagr * 100.0 if res.real_cagr is not None else None

    cards = [
        {
            "title": "Total Return",
            "val": fmt_num(res.total_return_pct, "%"),
            "color": "#10b981" if res.total_return_pct >= 0 else "#ef4444",
        },
        {"title": "Annualized (CAGR)", "val": cagr_str, "color": "#3b82f6"},
        {
            "title": "Real Return (Infl. Adj.)",
            "val": fmt_num(res.real_total_return_pct, "%"),
            "color": "#10b981" if (res.real_total_return_pct or 0) >= 0 else "#ef4444",
        },
        {
            "title": "Real CAGR",
            "val": fmt_num(real_cagr_val, "%"),
            "color": "#3b82f6",
        },
        {
            "title": "Sharpe Ratio",
            "val": fmt_num(res.sharpe_ratio),
            "color": "#8b5cf6" if res.sharpe_ratio >= 1.0 else "#f59e0b",
        },
        {
            "title": "Sortino Ratio",
            "val": fmt_num(res.sortino_ratio),
            "color": "#8b5cf6",
        },
        {"title": "Calmar Ratio", "val": fmt_num(res.calmar_ratio), "color": "#06b6d4"},
        {
            "title": "Max Drawdown",
            "val": fmt_num(res.max_drawdown_pct, "%"),
            "color": "#ef4444",
        },
        {
            "title": "Drawdown Duration",
            "val": f"{res.max_drawdown_duration_days or '0'} days",
            "color": "#64748b",
        },
        {
            "title": "Recovery Time",
            "val": f"{res.max_drawdown_recovery_days or '0'} days",
            "color": "#64748b",
        },
        {
            "title": "Win Rate",
            "val": fmt_num(
                res.win_rate * 100.0 if res.win_rate is not None else None, "%"
            ),
            "color": "#10b981" if (res.win_rate or 0) >= 0.50 else "#f97316",
        },
        {
            "title": "Profit Factor",
            "val": fmt_num(res.profit_factor),
            "color": "#10b981" if (res.profit_factor or 0) >= 1.5 else "#f59e0b",
        },
        {
            "title": "Alpha (vs Proxy)",
            "val": fmt_num(res.alpha * 100.0 if res.alpha is not None else None, "%"),
            "color": "#10b981" if (res.alpha or 0) > 0 else "#ef4444",
        },
        {"title": "Beta", "val": fmt_num(res.beta), "color": "#3b82f6"},
        {
            "title": "Information Ratio",
            "val": fmt_num(res.information_ratio),
            "color": "#8b5cf6",
        },
        {
            "title": "Tracking Error",
            "val": fmt_num(
                res.tracking_error * 100.0 if res.tracking_error is not None else None,
                "%",
            ),
            "color": "#64748b",
        },
        {
            "title": "Value at Risk (95%)",
            "val": fmt_num(res.var_95 * 100.0 if res.var_95 is not None else None, "%"),
            "color": "#ef4444",
        },
        {
            "title": "Conditional VaR (95%)",
            "val": fmt_num(
                res.cvar_95 * 100.0 if res.cvar_95 is not None else None, "%"
            ),
            "color": "#ef4444",
        },
        {
            "title": "Total Trades",
            "val": str(res.total_trades_executed),
            "color": "#64748b",
        },
        {
            "title": "Final Portfolio Value",
            "val": f"₺{float(res.final_value):,.2f}",
            "color": "#10b981",
        },
    ]

    html = '<div class="kpi-grid">'
    for c in cards:
        html += f"""
        <div class="kpi-card">
            <div class="kpi-title">{c["title"]}</div>
            <div class="kpi-val" style="color: {c["color"]};">{c["val"]}</div>
        </div>
        """
    html += "</div>"
    return html


def _build_monthly_table_html(monthly_data: dict[int, dict[int, float | None]]) -> str:
    """Build HTML table for monthly returns heatmap."""
    if not monthly_data:
        return "<p>No monthly data available.</p>"

    months = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
        "YTD",
    ]
    html = '<table class="heatmap-table"><thead><tr><th>Year</th>'
    for m in months:
        html += f"<th>{m}</th>"
    html += "</tr></thead><tbody>"

    for yr in sorted(monthly_data.keys(), reverse=True):
        html += f"<tr><td><strong>{yr}</strong></td>"
        for mo in range(1, 14):
            val = monthly_data[yr].get(mo, None)
            if val is None or (isinstance(val, float) and np.isnan(val)):
                cell_style = "background-color: #1e293b; color: #64748b;"
                cell_text = "-"
            else:
                if mo == 13:
                    # YTD column bold
                    if val >= 0:
                        cell_style = "background-color: rgba(16, 185, 129, 0.25); color: #10b981; font-weight: bold;"
                    else:
                        cell_style = "background-color: rgba(239, 68, 68, 0.25); color: #ef4444; font-weight: bold;"
                else:
                    # Color gradient based on intensity
                    intensity = min(1.0, abs(val) / 15.0)
                    if val >= 0:
                        cell_style = f"background-color: rgba(16, 185, 129, {0.1 + 0.5 * intensity}); color: #a7f3d0;"
                    else:
                        cell_style = f"background-color: rgba(239, 68, 68, {0.1 + 0.5 * intensity}); color: #fecaca;"
                cell_text = f"{val:+.1f}%"
            html += f'<td style="{cell_style}">{cell_text}</td>'
        html += "</tr>"
    html += "</tbody></table>"
    return html


def _build_trade_log_table_html(trades: list[TradeRecord]) -> str:
    """Build HTML table for trade analysis log."""
    if not trades:
        return "<p>No trades executed during this simulation period.</p>"

    html = """
    <div class="table-responsive">
    <table class="trade-table">
        <thead>
            <tr>
                <th>Trade Date</th>
                <th>Settlement</th>
                <th>Asset</th>
                <th>Action</th>
                <th>Qty</th>
                <th>Exec Price</th>
                <th>Comm</th>
                <th>Stopaj</th>
                <th>Net Proceeds</th>
                <th>P&L</th>
            </tr>
        </thead>
        <tbody>
    """
    for t in reversed(trades[-100:]):  # Show latest 100 trades
        action_class = "badge-buy" if t.action == "BUY" else "badge-sell"
        pnl_str = "-"
        pnl_style = ""
        if t.pnl is not None:
            pnl_val = float(t.pnl)
            pnl_pct_val = (
                float(t.pnl_pct)
                if hasattr(t, "pnl_pct") and t.pnl_pct is not None
                else None
            )
            pnl_style = "color: #10b981;" if pnl_val >= 0 else "color: #ef4444;"
            if pnl_pct_val is not None:
                pnl_str = f"₺{pnl_val:+,.2f} ({pnl_pct_val:+.2f}%)"
            else:
                pnl_str = f"₺{pnl_val:+,.2f}"

        html += f"""
            <tr>
                <td>{t.trade_date}</td>
                <td>{t.settlement_date or "-"}</td>
                <td><strong>{t.asset_code}</strong></td>
                <td><span class="badge {action_class}">{t.action}</span></td>
                <td>{float(t.quantity):,.2f}</td>
                <td>₺{float(t.execution_price):,.2f}</td>
                <td>₺{float(t.commission):,.2f}</td>
                <td>₺{float(t.stopaj):,.2f}</td>
                <td>₺{float(t.net_proceeds):,.2f}</td>
                <td style="{pnl_style}"><strong>{pnl_str}</strong></td>
            </tr>
        """
    html += "</tbody></table></div>"
    if len(trades) > 100:
        html += f"<p style='color: #64748b; font-size: 12px; margin-top: 8px;'>Showing latest 100 of {len(trades)} executed trades.</p>"
    return html


def generate_html_report(
    result: BacktestResult, output_path: str = "backtest_report.html"
) -> str:
    """
    Generates a stunning, comprehensive interactive HTML dashboard report
    featuring multi-benchmark comparisons, underwater drawdown analysis,
    monthly return heatmaps, trade analysis logs, and risk decomposition.
    """
    if not result.daily_snapshots:
        logger.warning("No daily snapshots available to generate report.")
        return output_path

    dates = [snap.date for snap in result.daily_snapshots]
    values = [float(snap.total_value) for snap in result.daily_snapshots]
    cash = [float(snap.cash) for snap in result.daily_snapshots]

    # 1. Multi-Benchmark Equity Curve Figure
    fig_eq = go.Figure()
    fig_eq.add_trace(
        go.Scatter(
            x=dates,
            y=values,
            mode="lines",
            name="Strategy Portfolio",
            line=dict(color="#3b82f6", width=3),
        )
    )
    fig_eq.add_trace(
        go.Scatter(
            x=dates,
            y=cash,
            mode="lines",
            name="Cash Balance",
            line=dict(color="#10b981", width=1.5, dash="dot"),
            opacity=0.7,
        )
    )

    # Add benchmark curves
    colors = [
        "#f59e0b",
        "#8b5cf6",
        "#ec4899",
        "#06b6d4",
        "#eab308",
        "#14b8a6",
        "#f43f5e",
        "#6366f1",
        "#84cc16",
    ]
    for i, (bm_code, bm_curve) in enumerate(result.benchmark_curves.items()):
        if len(bm_curve) == len(dates):
            fig_eq.add_trace(
                go.Scatter(
                    x=dates,
                    y=bm_curve,
                    mode="lines",
                    name=f"Benchmark: {bm_code}",
                    line=dict(color=colors[i % len(colors)], width=1.5),
                    opacity=0.75,
                )
            )

    fig_eq.update_layout(
        title="Multi-Benchmark Equity Curve Comparison",
        xaxis_title="Date",
        yaxis_title="Portfolio Value (TRY)",
        hovermode="x unified",
        template="plotly_dark",
        margin=dict(l=40, r=40, t=50, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.6)",
    )

    # 2. Underwater Drawdown Figure
    peak_val = values[0] if values else 1.0
    drawdowns = []
    for v in values:
        if v > peak_val:
            peak_val = v
        dd = ((v - peak_val) / peak_val) * 100.0 if peak_val > 0 else 0.0
        drawdowns.append(dd)

    fig_dd = go.Figure()
    fig_dd.add_trace(
        go.Scatter(
            x=dates,
            y=drawdowns,
            mode="lines",
            name="Drawdown %",
            line=dict(color="#ef4444", width=1.5),
            fill="tozeroy",
            fillcolor="rgba(239, 68, 68, 0.25)",
        )
    )
    fig_dd.update_layout(
        title="Underwater Drawdown Analysis (%)",
        xaxis_title="Date",
        yaxis_title="Drawdown (%)",
        hovermode="x unified",
        template="plotly_dark",
        margin=dict(l=40, r=40, t=50, b=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.6)",
    )

    # 3. Asset Allocation Donut Chart (Latest snapshot)
    latest_holdings = (
        result.daily_snapshots[-1].holdings if result.daily_snapshots else {}
    )
    labels = list(latest_holdings.keys()) + ["Cash"]
    # Estimate holding values by ratio or quantity
    # For a simple visual representation, use quantities or even split if price unavailable
    alloc_vals = [float(q) for q in latest_holdings.values()] + [
        float(result.daily_snapshots[-1].cash)
    ]

    fig_alloc = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=alloc_vals,
                hole=0.5,
                marker=dict(
                    colors=[
                        "#3b82f6",
                        "#10b981",
                        "#f59e0b",
                        "#8b5cf6",
                        "#ec4899",
                        "#06b6d4",
                        "#64748b",
                    ]
                ),
            )
        ]
    )
    fig_alloc.update_layout(
        title="Final Asset Allocation Breakdown",
        template="plotly_dark",
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )

    # Generate HTML strings for Plotly charts
    chart_eq_html = fig_eq.to_html(full_html=False, include_plotlyjs=False)
    chart_dd_html = fig_dd.to_html(full_html=False, include_plotlyjs=False)
    chart_alloc_html = fig_alloc.to_html(full_html=False, include_plotlyjs=False)

    # Build HTML sections
    kpi_cards = _build_kpi_cards_html(result)
    monthly_data = _compute_monthly_returns(result.daily_snapshots)
    monthly_table = _build_monthly_table_html(monthly_data)
    trade_table = _build_trade_log_table_html(result.trade_log)

    # Benchmark Comparison Table
    bm_table_html = """
    <table class="heatmap-table">
        <thead>
            <tr>
                <th>Benchmark Fund</th>
                <th>Total Return</th>
                <th>Alpha (Annualized)</th>
                <th>Beta</th>
                <th>R²</th>
                <th>Information Ratio</th>
                <th>Tracking Error</th>
            </tr>
        </thead>
        <tbody>
    """
    for bm_code, metrics in result.benchmark_metrics.items():
        ret_val = metrics.get("benchmark_return_pct", 0.0)
        alpha_v = metrics.get("alpha", 0.0)
        beta_v = metrics.get("beta", 0.0)
        r2_v = metrics.get("r_squared", 0.0)
        ir_v = metrics.get("information_ratio", 0.0)
        te_v = metrics.get("tracking_error", 0.0)

        alpha_style = (
            "color: #10b981; font-weight: bold;" if alpha_v > 0 else "color: #ef4444;"
        )
        bm_table_html += f"""
            <tr>
                <td><strong>{bm_code}</strong></td>
                <td>{ret_val:+.2f}%</td>
                <td style="{alpha_style}">{alpha_v * 100.0:+.2f}%</td>
                <td>{beta_v:.2f}</td>
                <td>{r2_v:.2f}</td>
                <td>{ir_v:+.2f}</td>
                <td>{te_v * 100.0:.2f}%</td>
            </tr>
        """
    bm_table_html += "</tbody></table>"

    html_template = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Medici Advanced Backtest Dashboard</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        :root {{
            --bg-dark: #090d16;
            --card-bg: #111827;
            --border-color: #1f2937;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --accent-blue: #3b82f6;
            --accent-green: #10b981;
            --accent-red: #ef4444;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            background-color: var(--bg-dark);
            color: var(--text-main);
            margin: 0;
            padding: 24px;
            line-height: 1.5;
        }}
        .header {{
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 16px;
            margin-bottom: 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 24px;
            background: linear-gradient(to right, #60a5fa, #a78bfa);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .header .meta {{
            font-size: 13px;
            color: var(--text-muted);
        }}
        .section {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 24px;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);
        }}
        .section-title {{
            font-size: 18px;
            font-weight: 600;
            margin-top: 0;
            margin-bottom: 16px;
            color: #e2e8f0;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
            gap: 16px;
        }}
        .kpi-card {{
            background: rgba(30, 41, 59, 0.4);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 8px;
            padding: 14px;
            text-align: center;
        }}
        .kpi-title {{
            font-size: 12px;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 4px;
        }}
        .kpi-val {{
            font-size: 20px;
            font-weight: 700;
        }}
        .grid-2col {{
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 24px;
        }}
        @media (max-width: 1024px) {{
            .grid-2col {{
                grid-template-columns: 1fr;
            }}
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }}
        th, td {{
            padding: 10px 12px;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
        }}
        th {{
            background-color: #1e293b;
            color: var(--text-muted);
            font-weight: 600;
            text-transform: uppercase;
            font-size: 11px;
            letter-spacing: 0.5px;
        }}
        tr:hover td {{
            background-color: rgba(255, 255, 255, 0.02);
        }}
        .heatmap-table th, .heatmap-table td {{
            text-align: center;
            padding: 8px 6px;
        }}
        .table-responsive {{
            max-height: 400px;
            overflow-y: auto;
        }}
        .badge {{
            padding: 2px 8px;
            border-radius: 9999px;
            font-size: 11px;
            font-weight: 600;
        }}
        .badge-buy {{
            background-color: rgba(16, 185, 129, 0.2);
            color: #10b981;
            border: 1px solid rgba(16, 185, 129, 0.3);
        }}
        .badge-sell {{
            background-color: rgba(239, 68, 68, 0.2);
            color: #ef4444;
            border: 1px solid rgba(239, 68, 68, 0.3);
        }}
    </style>
</head>
<body>
    <div class="header">
        <div>
            <h1>Medici Quant Backtest Dashboard</h1>
            <div class="meta">Simulation Period: {dates[0] if dates else "-"} to {dates[-1] if dates else "-"} | Strategy Config: RF Rate = {result.config.risk_free_rate * 100:.1f}% | Valör = {result.config.simulate_valor} | Stopaj = {result.config.simulate_stopaj}</div>
        </div>
        <div class="meta">Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</div>
    </div>

    <div class="section">
        <div class="section-title">⚡ Executive Summary & Key Performance Indicators</div>
        {kpi_cards}
    </div>

    <div class="section">
        <div class="section-title">📈 Multi-Benchmark Equity Curve Comparison</div>
        {chart_eq_html}
    </div>

    <div class="grid-2col">
        <div class="section">
            <div class="section-title">🌊 Underwater Drawdown Analysis</div>
            {chart_dd_html}
        </div>
        <div class="section">
            <div class="section-title">pie Final Asset Allocation</div>
            {chart_alloc_html}
        </div>
    </div>

    <div class="section">
        <div class="section-title">📅 Monthly Returns Heatmap & Seasonality</div>
        {monthly_table}
    </div>

    <div class="section">
        <div class="section-title">🎯 Multi-Benchmark Risk & Return Decomposition</div>
        {bm_table_html}
    </div>

    <div class="section">
        <div class="section-title">📝 Detailed Trade Execution Log (Latest 100 Trades)</div>
        {trade_table}
    </div>
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_template)

    logger.info(f"Generated advanced interactive HTML report at: {output_path}")
    return output_path
