// Medici Quant Backtest & Risk Analytics Dashboard Logic

let chartEquityInstance = null;
let chartDrawdownInstance = null;
let chartRollingSharpeInstance = null;
let currentTradeLogs = [];
let savedHistoryList = [];

document.addEventListener('DOMContentLoaded', () => {
    initDefaultDates();
    loadHistoryList();
});

function initDefaultDates() {
    const today = new Date();
    const ninetyDaysAgo = new Date();
    ninetyDaysAgo.setDate(today.getDate() - 90);

    document.getElementById('btEndDate').value = today.toISOString().split('T')[0];
    document.getElementById('btStartDate').value = ninetyDaysAgo.toISOString().split('T')[0];
}

async function fetchAPI(url, options = {}) {
    const res = await fetch(url, options);
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: 'API Error' }));
        throw new Error(err.detail || 'Request failed');
    }
    return res.json();
}

async function handleBacktestRun(event) {
    event.preventDefault();
    const btn = document.getElementById('btnSubmitBt');
    const pBox = document.getElementById('btProgressBox');
    const pFill = document.getElementById('btProgressBarFill');
    const pText = document.getElementById('btProgressText');
    const pPct = document.getElementById('btProgressPct');

    btn.disabled = true;
    btn.innerHTML = '⚡ Hesaplamalar Yapılıyor...';
    pBox.style.display = 'block';
    pFill.style.width = '20%';
    pText.textContent = 'Veriler çekiliyor ve simüle ediliyor...';
    pPct.textContent = '20%';

    const selectedFunds = Array.from(document.getElementById('btFunds').selectedOptions).map(o => o.value);
    
    const payload = {
        start_date: document.getElementById('btStartDate').value,
        end_date: document.getElementById('btEndDate').value,
        initial_capital: parseFloat(document.getElementById('btCapital').value),
        use_kelly: document.getElementById('btUseKelly').checked,
        use_atr: document.getElementById('btUseAtr').checked,
        funds_to_trade: selectedFunds.length > 0 ? selectedFunds : ["TEFAS:TIE", "TEFAS:TI3"],
        run_walk_forward: document.getElementById('btRunWf').checked,
        wf_preset: 'turkey_standard',
        run_monte_carlo: document.getElementById('btRunMc').checked,
        mc_simulations: 500,
        accrue_cash_yield: document.getElementById('btAccrueCash').checked,
        cash_yield_rate: parseFloat(document.getElementById('btCashRate').value) || 40.0,
    };

    try {
        pFill.style.width = '60%';
        pPct.textContent = '60%';
        pText.textContent = 'İşlemler yürütülüyor ve metrikler hesaplanıyor...';

        const data = await fetchAPI('/api/backtest/run', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        pFill.style.width = '100%';
        pPct.textContent = '100%';
        pText.textContent = 'Tamamlandı!';

        setTimeout(() => { pBox.style.display = 'none'; }, 800);

        if (data && data.status === 'success') {
            renderDashboardResults(data);
            loadHistoryList();
        } else {
            alert('Backtest hatası: ' + (data?.detail || 'Bilinmeyen hata'));
        }
    } catch (err) {
        console.error(err);
        alert('Simülasyon yürütülürken bağlantı hatası: ' + err.message);
        pBox.style.display = 'none';
    } finally {
        btn.disabled = false;
        btn.innerHTML = '🚀 Simülasyonu Çalıştır';
    }
}

function renderDashboardResults(res) {
    // 1. KPI Cards
    const fmt = (v, s = '', d = 2) => (v !== null && v !== undefined && !isNaN(v)) ? `${v.toFixed(d)}${s}` : 'N/A';
    
    document.getElementById('kpiReturn').textContent = `%${res.return_pct > 0 ? '+' : ''}${fmt(res.return_pct)}`;
    document.getElementById('kpiReturn').style.color = res.return_pct >= 0 ? 'var(--accent-emerald)' : 'var(--danger)';
    
    document.getElementById('kpiMaxDD').textContent = `%${fmt(res.max_dd_pct)}`;
    document.getElementById('kpiSharpe').textContent = fmt(res.sharpe_ratio);
    document.getElementById('kpiSortino').textContent = fmt(res.sortino_ratio);
    document.getElementById('kpiCalmar').textContent = fmt(res.calmar_ratio);
    
    document.getElementById('kpiVaR').textContent = `%${fmt(res.var_95)}`;
    document.getElementById('kpiCVaR').textContent = `CVaR: %${fmt(res.cvar_95)}`;
    
    document.getElementById('kpiWinRate').textContent = `%${fmt(res.win_rate, '', 1)}`;
    document.getElementById('kpiProfitFactor').textContent = `PF: ${fmt(res.profit_factor)}`;
    
    document.getElementById('kpiTradesCount').textContent = `${res.total_trades} İşlem`;
    if (res.daily_snapshots && res.daily_snapshots.length > 0) {
        const lastVal = res.daily_snapshots[res.daily_snapshots.length - 1].total_value;
        document.getElementById('kpiFinalVal').textContent = `Son: ₺${lastVal.toLocaleString('tr-TR', {maximumFractionDigits: 0})}`;
    }

    // 2. Overfitting Cards (WFE & Monte Carlo)
    const advSec = document.getElementById('advancedOverfitSection');
    let showAdv = false;

    if (res.wf_result) {
        showAdv = true;
        const wf = res.wf_result;
        const wfeColor = wf.is_overfitted ? 'var(--danger)' : 'var(--accent-emerald)';
        document.getElementById('wfBody').innerHTML = `
            <div style="font-size: 1.1rem; font-weight: 700; color: ${wfeColor}; mb-1">${wf.wfe_ratio.toFixed(2)} Rasyo</div>
            <div style="color: ${wfeColor}; font-weight: 600;">${wf.is_overfitted ? '🔴 Overfitted (Aşırı Öğrenme Riski)' : '🟢 Robust (Dayanıklı)'}</div>
            <div style="margin-top: 4px; color: var(--text-secondary); font-size: 0.76rem;">IS Getiri: %${wf.is_return_pct.toFixed(1)} | OOS Getiri: %${wf.oos_return_pct.toFixed(1)}</div>
        `;
    }

    if (res.mc_result) {
        showAdv = true;
        const mc = res.mc_result;
        const mcColor = mc.is_significant ? 'var(--accent-emerald)' : 'var(--warning)';
        document.getElementById('mcBody').innerHTML = `
            <div style="font-size: 1.1rem; font-weight: 700; color: var(--text-main); mb-1">%95 Güven: %${mc.ci_lower_pct.toFixed(1)} - %${mc.ci_upper_pct.toFixed(1)}</div>
            <div style="color: ${mcColor}; font-weight: 600;">${mc.is_significant ? '🟢 İstatistiksel Anlamlı (p < 0.05)' : '🟡 Şans Faktörü Var'} (p=${mc.p_value.toFixed(4)})</div>
            <div style="margin-top: 4px; color: var(--text-secondary); font-size: 0.76rem;">${mc.simulations} Shuffling Simülasyonu | %95 Max DD: %${mc.max_dd_95_pct.toFixed(1)}</div>
        `;
    }
    advSec.style.display = showAdv ? 'grid' : 'none';

    // 3. Render Equity Chart + Trade Markers
    renderEquityChart(res.daily_snapshots, res.trade_log || []);

    // 4. Render Drawdown Chart
    renderDrawdownChart(res.daily_snapshots, res.rolling_drawdown);

    // 5. Render Rolling Sharpe Chart
    renderRollingSharpeChart(res.daily_snapshots, res.rolling_sharpe);

    // 6. Render Monthly Heatmap
    renderMonthlyHeatmap(res.monthly_returns);

    // 7. Render Benchmark Table
    renderBenchmarkTable(res.benchmark_summary);

    // 8. Render Return Distribution Stats
    renderDistributionStats(res.return_distribution, res.trade_summary);

    // 9. Render Trade Log Table
    currentTradeLogs = res.trade_log || [];
    renderTradeTable(currentTradeLogs);
}

function renderEquityChart(snapshots, tradeLogs) {
    const ctx = document.getElementById('chartEquity').getContext('2d');
    if (chartEquityInstance) chartEquityInstance.destroy();

    if (!snapshots || snapshots.length === 0) return;

    const labels = snapshots.map(s => s.date);
    const equityData = snapshots.map(s => s.total_value);

    // Map trades to dates for scatter overlays
    const buyScatter = [];
    const sellScatter = [];

    tradeLogs.forEach(t => {
        const idx = labels.indexOf(t.trade_date);
        if (idx !== -1) {
            const point = { x: labels[idx], y: equityData[idx] };
            if (t.action === 'BUY') buyScatter.push(point);
            else if (t.action === 'SELL') sellScatter.push(point);
        }
    });

    chartEquityInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Portföy Değeri (TRY)',
                    data: equityData,
                    borderColor: '#3B82F6',
                    backgroundColor: 'rgba(59, 130, 246, 0.08)',
                    fill: true,
                    tension: 0.25,
                    borderWidth: 2.5,
                    pointRadius: 0,
                    pointHoverRadius: 5,
                },
                {
                    label: 'Alım (BUY 🟢)',
                    data: buyScatter,
                    type: 'scatter',
                    backgroundColor: '#10B981',
                    borderColor: '#064E3B',
                    pointStyle: 'triangle',
                    pointRadius: 7,
                    pointHoverRadius: 10,
                },
                {
                    label: 'Satım (SELL 🔴)',
                    data: sellScatter,
                    type: 'scatter',
                    backgroundColor: '#EF4444',
                    borderColor: '#7F1D1D',
                    pointStyle: 'rectRot',
                    pointRadius: 7,
                    pointHoverRadius: 10,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: { labels: { color: '#94A3B8', font: { size: 11 } } },
                tooltip: {
                    callbacks: {
                        label: function(ctx) {
                            if (ctx.dataset.type === 'scatter') {
                                return `${ctx.dataset.label}: ₺${ctx.parsed.y.toLocaleString('tr-TR')}`;
                            }
                            return `Portföy: ₺${ctx.parsed.y.toLocaleString('tr-TR', {minimumFractionDigits: 2})}`;
                        }
                    }
                }
            },
            scales: {
                x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748B', font: { size: 10 } } },
                y: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748B', callback: v => '₺' + v.toLocaleString('tr-TR') } }
            }
        }
    });
}

function renderDrawdownChart(snapshots, rollingDD) {
    const ctx = document.getElementById('chartDrawdown').getContext('2d');
    if (chartDrawdownInstance) chartDrawdownInstance.destroy();

    if (!snapshots || snapshots.length === 0) return;

    const labels = snapshots.map(s => s.date);
    
    // Calculate DD array if not provided
    let ddData = rollingDD;
    if (!ddData || ddData.length === 0) {
        let peak = float(snapshots[0].total_value);
        ddData = snapshots.map(s => {
            const v = float(s.total_value);
            if (v > peak) peak = v;
            return peak > 0 ? ((v - peak) / peak) * 100.0 : 0.0;
        });
    }

    chartDrawdownInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Drawdown %',
                data: ddData,
                borderColor: '#EF4444',
                backgroundColor: 'rgba(239, 68, 68, 0.25)',
                fill: true,
                tension: 0.2,
                borderWidth: 1.5,
                pointRadius: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748B', font: { size: 9 } } },
                y: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748B', callback: v => `%${v.toFixed(1)}` } }
            }
        }
    });
}

function renderRollingSharpeChart(snapshots, rollingSharpe) {
    const ctx = document.getElementById('chartRollingSharpe').getContext('2d');
    if (chartRollingSharpeInstance) chartRollingSharpeInstance.destroy();

    if (!snapshots || snapshots.length === 0 || !rollingSharpe || rollingSharpe.length === 0) return;

    const labels = snapshots.map(s => s.date);

    chartRollingSharpeInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Rolling Sharpe (63 Gün)',
                    data: rollingSharpe,
                    borderColor: '#8B5CF6',
                    backgroundColor: 'rgba(139, 92, 246, 0.1)',
                    fill: true,
                    tension: 0.3,
                    borderWidth: 2,
                    pointRadius: 0
                },
                {
                    label: 'Referans (1.0)',
                    data: new Array(labels.length).fill(1.0),
                    borderColor: 'rgba(16, 185, 129, 0.5)',
                    borderDash: [4, 4],
                    borderWidth: 1,
                    pointRadius: 0
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { labels: { color: '#94A3B8', font: { size: 10 } } } },
            scales: {
                x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748B', font: { size: 9 } } },
                y: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#64748B' } }
            }
        }
    });
}

function renderMonthlyHeatmap(monthlyData) {
    const container = document.getElementById('heatmapContainer');
    if (!monthlyData || Object.keys(monthlyData).length === 0) {
        container.innerHTML = '<p style="color: var(--text-muted); font-size: 0.8rem;">Aylık getiri verisi yok.</p>';
        return;
    }

    const months = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Ekim", "Kas", "Ara", "YTD"];
    let html = '<table class="heatmap-table"><thead><tr><th>Yıl</th>';
    months.forEach(m => html += `<th>${m}</th>`);
    html += '</tr></thead><tbody>';

    const years = Object.keys(monthlyData).sort((a, b) => b - a);
    years.forEach(yr => {
        html += `<tr><td><strong>${yr}</strong></td>`;
        for (let m = 1; m <= 13; m++) {
            const val = monthlyData[yr] ? monthlyData[yr][m] : null;
            if (val === null || val === undefined || isNaN(val)) {
                html += '<td class="heatmap-cell-empty">-</td>';
            } else {
                const cellClass = val >= 0 ? 'heatmap-cell-pos' : 'heatmap-cell-neg';
                const sign = val > 0 ? '+' : '';
                html += `<td class="${cellClass}">${sign}${val.toFixed(1)}%</td>`;
            }
        }
        html += '</tr>';
    });
    html += '</tbody></table>';
    container.innerHTML = html;
}

function renderBenchmarkTable(benchmarks) {
    const tbody = document.getElementById('bmTableBody');
    if (!benchmarks || benchmarks.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" style="color: var(--text-muted);">Benchmark kıyaslama verisi yok.</td></tr>';
        return;
    }

    let html = '';
    benchmarks.forEach(bm => {
        const alphaColor = bm.alpha >= 0 ? 'var(--accent-emerald)' : 'var(--danger)';
        const alphaStr = `${bm.alpha >= 0 ? '+' : ''}${(bm.alpha * 100).toFixed(2)}%`;
        html += `
            <tr>
                <td><strong>${bm.code}</strong> <small style="color: var(--text-muted);">(${bm.name})</small></td>
                <td>%${(bm.bm_return_pct || 0).toFixed(1)}</td>
                <td style="color: ${alphaColor}; font-weight: 700;">${alphaStr}</td>
                <td>${(bm.beta || 1.0).toFixed(2)}</td>
                <td>${(bm.r_squared || 0).toFixed(2)}</td>
                <td>${(bm.information_ratio || 0).toFixed(2)}</td>
            </tr>
        `;
    });
    tbody.innerHTML = html;
}

function renderDistributionStats(dist, tradeSum) {
    const body = document.getElementById('distStatsBody');
    if (!dist || Object.keys(dist).length === 0) {
        body.innerHTML = '<p style="color: var(--text-muted);">Dağılım istatistikleri mevcut değil.</p>';
        return;
    }

    body.innerHTML = `
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
            <div><b>Ortalama Günlük Getiri:</b> %${((dist.mean || 0) * 100).toFixed(3)}</div>
            <div><b>Günlük Volatilite (Std):</b> %${((dist.std || 0) * 100).toFixed(2)}</div>
            <div><b>Skewness (Basıklık):</b> ${dist.skewness || 0}</div>
            <div><b>Kurtosis (Sivrilik):</b> ${dist.kurtosis || 0}</div>
            <div><b>%5 Sol Kuyruk (Worst 5%):</b> %${((dist.p5 || 0) * 100).toFixed(2)}</div>
            <div><b>%95 Sağ Kuyruk (Best 5%):</b> %${((dist.p95 || 0) * 100).toFixed(2)}</div>
        </div>
        ${tradeSum ? `
            <div style="margin-top: 12px; border-top: 1px solid var(--card-border); padding-top: 8px;">
                <b>İşlem Bazlı Analiz:</b> En İyi Trade: <span style="color: var(--accent-emerald)">₺${tradeSum.best_trade_pnl || 0}</span> | En Kötü Trade: <span style="color: var(--danger)">₺${tradeSum.worst_trade_pnl || 0}</span>
            </div>
        ` : ''}
    `;
}

const toNum = (v, d = 0) => {
    if (v === null || v === undefined) return d;
    const num = Number(v);
    return isNaN(num) ? d : num;
};

function renderTradeTable(trades) {
    const tbody = document.getElementById('tradeTableBody');
    if (!trades || trades.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" style="color: var(--text-muted); text-align: center;">İşlem kaydı bulunmuyor.</td></tr>';
        return;
    }

    let html = '';
    trades.slice().reverse().forEach(t => {
        const badge = t.action === 'BUY' ? 'badge-buy' : 'badge-sell';
        const qty = toNum(t.quantity);
        const price = toNum(t.execution_price);
        const comm = toNum(t.commission);
        const stopaj = toNum(t.stopaj);
        const netProceeds = toNum(t.net_proceeds);

        let pnlStr = '-';
        let pnlStyle = '';
        if (t.pnl !== null && t.pnl !== undefined && !isNaN(Number(t.pnl))) {
            const pVal = toNum(t.pnl);
            pnlStr = `₺${pVal >= 0 ? '+' : ''}${pVal.toLocaleString('tr-TR', {minimumFractionDigits: 2})}`;
            pnlStyle = pVal >= 0 ? 'color: var(--accent-emerald); font-weight: 700;' : 'color: var(--danger); font-weight: 700;';
        }

        html += `
            <tr>
                <td>${t.trade_date || '-'}</td>
                <td>${t.settlement_date || '-'}</td>
                <td><strong>${t.asset_code || '-'}</strong></td>
                <td><span class="${badge}">${t.action || '-'}</span></td>
                <td>${qty.toLocaleString('tr-TR')}</td>
                <td>₺${price.toFixed(2)}</td>
                <td>₺${comm.toFixed(2)}</td>
                <td>₺${stopaj.toFixed(2)}</td>
                <td>₺${netProceeds.toLocaleString('tr-TR', {minimumFractionDigits: 2})}</td>
                <td style="${pnlStyle}">${pnlStr}</td>
            </tr>
        `;
    });
    tbody.innerHTML = html;
}

function filterTradeTable() {
    const q = document.getElementById('tradeSearchInput').value.toUpperCase();
    if (!currentTradeLogs) return;
    const filtered = currentTradeLogs.filter(t => 
        t.asset_code.toUpperCase().includes(q) || t.action.toUpperCase().includes(q) || t.trade_date.includes(q)
    );
    renderTradeTable(filtered);
}

async function loadHistoryList() {
    const container = document.getElementById('historyListContainer');
    try {
        const res = await fetchAPI('/api/backtest/history?limit=15');
        if (res && res.status === 'success') {
            savedHistoryList = res.results || [];
            if (savedHistoryList.length === 0) {
                container.innerHTML = '<div style="color: var(--text-muted); font-size: 0.75rem; text-align: center;">Geçmiş test bulunmuyor.</div>';
                return;
            }

            let html = '';
            savedHistoryList.forEach(item => {
                const retColor = item.total_return_pct >= 0 ? 'var(--accent-emerald)' : 'var(--danger)';
                html += `
                    <div class="history-item" onclick="loadSavedResult('${item.id}')">
                        <div>
                            <div style="font-weight: 600; font-size: 0.78rem; color: var(--text-main);">${item.id.substring(0, 22)}...</div>
                            <div class="meta-dates">${item.start_date} → ${item.end_date}</div>
                        </div>
                        <div style="text-align: right;">
                            <div class="meta-sharpe">SR ${item.sharpe_ratio.toFixed(2)}</div>
                            <div style="font-size: 0.72rem; color: ${retColor}; font-weight: 600;">%${item.total_return_pct.toFixed(1)}</div>
                        </div>
                    </div>
                `;
            });
            container.innerHTML = html;
            populateCompareDropdowns();
        }
    } catch (e) {
        console.error('History load failed', e);
        container.innerHTML = '<div style="color: var(--danger); font-size: 0.75rem;">Yükleme başarısız.</div>';
    }
}

async function loadSavedResult(resultId) {
    try {
        const res = await fetchAPI(`/api/backtest/result/${resultId}`);
        if (res && res.status === 'success' && res.result) {
            const r = res.result;
            // Map BacktestResult JSON to expected render dict format
            const mapped = {
                return_pct: toNum(r.total_return_pct),
                max_dd_pct: toNum(r.max_drawdown_pct),
                sharpe_ratio: toNum(r.sharpe_ratio),
                sortino_ratio: toNum(r.sortino_ratio),
                calmar_ratio: toNum(r.calmar_ratio),
                var_95: toNum(r.var_95),
                cvar_95: toNum(r.cvar_95),
                win_rate: toNum(r.win_rate),
                profit_factor: toNum(r.profit_factor),
                total_trades: toNum(r.total_trades_executed),
                daily_snapshots: r.daily_snapshots || [],
                rolling_sharpe: r.rolling_sharpe || [],
                rolling_drawdown: r.rolling_drawdown || [],
                monthly_returns: r.monthly_returns || {},
                return_distribution: r.return_distribution || {},
                trade_summary: r.trade_summary || {},
                trade_log: r.trade_log || [],
                benchmark_summary: Object.keys(r.benchmark_metrics || {}).map(k => ({
                    code: k,
                    name: k,
                    alpha: toNum(r.benchmark_metrics[k].alpha),
                    beta: toNum(r.benchmark_metrics[k].beta, 1.0),
                    r_squared: toNum(r.benchmark_metrics[k].r_squared),
                    bm_return_pct: toNum(r.benchmark_metrics[k].benchmark_return_pct)
                }))
            };
            renderDashboardResults(mapped);
        }
    } catch (e) {
        alert('Kayıtlı test yüklenemedi: ' + e.message);
    }
}

function openCompareModal() {
    populateCompareDropdowns();
    document.getElementById('compareModal').style.display = 'block';
}

function closeCompareModal() {
    document.getElementById('compareModal').style.display = 'none';
}

function populateCompareDropdowns() {
    const sel1 = document.getElementById('compareId1');
    const sel2 = document.getElementById('compareId2');
    if (!sel1 || !sel2) return;

    let opts = savedHistoryList.map(h => `<option value="${h.id}">${h.id} (SR ${h.sharpe_ratio.toFixed(2)}, %${h.total_return_pct.toFixed(1)})</option>`).join('');
    sel1.innerHTML = opts;
    sel2.innerHTML = opts;
    if (savedHistoryList.length > 1) sel2.selectedIndex = 1;
}

async function executeComparison() {
    const id1 = document.getElementById('compareId1').value;
    const id2 = document.getElementById('compareId2').value;
    const body = document.getElementById('compareResultsBody');

    if (id1 === id2) {
        alert('Lütfen iki farklı test seçin.');
        return;
    }

    try {
        const res = await fetchAPI(`/api/backtest/compare?id1=${id1}&id2=${id2}`);
        if (res && res.status === 'success' && res.comparison) {
            const cmp = res.comparison;
            const delta = cmp.delta;

            let html = `
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Metrik</th>
                            <th>Test 1 (${cmp.id_a.substring(0, 14)}...)</th>
                            <th>Test 2 (${cmp.id_b.substring(0, 14)}...)</th>
                            <th>Fark (Delta)</th>
                        </tr>
                    </thead>
                    <tbody>
            `;

            Object.keys(delta).forEach(k => {
                const valA = cmp.result_a[k] !== undefined ? cmp.result_a[k].toFixed(2) : '-';
                const valB = cmp.result_b[k] !== undefined ? cmp.result_b[k].toFixed(2) : '-';
                const dVal = delta[k];
                const dColor = dVal > 0 ? 'var(--accent-emerald)' : (dVal < 0 ? 'var(--danger)' : 'var(--text-main)');
                const dSign = dVal > 0 ? '+' : '';

                html += `
                    <tr>
                        <td><strong>${k}</strong></td>
                        <td>${valA}</td>
                        <td>${valB}</td>
                        <td style="color: ${dColor}; font-weight: 700;">${dSign}${dVal.toFixed(2)}</td>
                    </tr>
                `;
            });
            html += '</tbody></table>';
            body.innerHTML = html;
        }
    } catch (e) {
        alert('Karşılaştırma başarısız: ' + e.message);
    }
}

async function exportCurrentCSV() {
    if (!currentTradeLogs || currentTradeLogs.length === 0) {
        alert('Dışa aktarılacak işlem bulunmuyor.');
        return;
    }

    try {
        const res = await fetch('/api/backtest/export/csv', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ trades: currentTradeLogs })
        });
        if (res.ok) {
            const blob = await res.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'backtest_trades.csv';
            document.body.appendChild(a);
            a.click();
            a.remove();
        } else {
            alert('CSV indirme hatası.');
        }
    } catch (e) {
        console.error(e);
        alert('CSV dışa aktarma başarısız.');
    }
}
