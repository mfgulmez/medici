// Configuration
const API_BASE = '/api';
const REFRESH_INTERVAL = 60000;

// State
let portfolioData = null;
let performanceData = null;
let signalsData = null;
let marketData = null;

// Charts
let allocationChart = null;
let performanceChart = null;
let currentTradeMode = 'AMOUNT';

Chart.defaults.color = '#787b86';
Chart.defaults.font.family = "'Inter', sans-serif";

// Formatters
const formatMoney = (val) => new Intl.NumberFormat('tr-TR', { style: 'currency', currency: 'TRY' }).format(val);
const formatPct = (val) => new Intl.NumberFormat('en-US', { style: 'percent', minimumFractionDigits: 2 }).format(val);

// Fetchers
async function fetchAPI(endpoint, options = {}) {
    try {
        const res = await fetch(`${API_BASE}${endpoint}`, options);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return await res.json();
    } catch (err) {
        console.error(`Error fetching ${endpoint}:`, err);
        return null;
    }
}

async function refreshAll() {
    // 1. Fetch portfolio summary first for instant rendering
    const port = await fetchAPI('/portfolio');
    if (port) { portfolioData = port; renderPortfolioCards(port); renderAllocationChart(port); renderHoldings(port); }

    // 2. Fetch performance history, signals, and market overview asynchronously
    const [perf, sigs, mkt] = await Promise.all([
        fetchAPI('/performance?days=30'),
        fetchAPI('/signals'),
        fetchAPI('/market/all')
    ]);

    if (perf) { performanceData = perf; renderPerformanceChart(perf); }
    if (sigs) { signalsData = sigs; renderSignals(sigs); }
    if (mkt) { marketData = mkt; renderMarketOverview(); }
}


// Renderers
function renderPortfolioCards(data) {
    const elTotal = document.getElementById('totalValue');
    const elReturn = document.getElementById('totalReturn');
    const elReturnPct = document.getElementById('totalReturnPct');
    
    elTotal.classList.remove('skeleton');
    elReturn.classList.remove('skeleton');
    
    const totVal = parseFloat(data.total_value);
    const totRet = parseFloat(data.total_return);
    
    elTotal.textContent = formatMoney(totVal);
    
    elReturn.textContent = formatMoney(totRet);
    elReturn.className = `card-value ${totRet >= 0 ? 'text-success' : 'text-danger'}`;
    
    elReturnPct.textContent = formatPct(data.total_return_pct);
    elReturnPct.className = `card-subtitle ${data.total_return_pct >= 0 ? 'text-success' : 'text-danger'}`;
    
    const elCash = document.getElementById('cashBalance');
    if (elCash) {
        elCash.classList.remove('skeleton');
        const cashVal = parseFloat(data.cash_balance || '0');
        elCash.textContent = formatMoney(cashVal);
    }
}

function renderAllocationChart(data) {
    const ctx = document.getElementById('allocationChart').getContext('2d');
    const labels = Object.keys(data.allocation);
    const values = Object.values(data.allocation);
    
    if (allocationChart) allocationChart.destroy();
    
    allocationChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels,
            datasets: [{
                data: values,
                backgroundColor: ['#2962ff', '#089981', '#f23645', '#e2a514', '#9598a1'],
                borderWidth: 0,
                cutout: '75%'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'right', labels: { color: '#d1d4dc', usePointStyle: true, boxWidth: 8 } }
            }
        }
    });
}

function renderPerformanceChart(data) {
    const ctx = document.getElementById('performanceChart').getContext('2d');
    
    const labels = data.map(d => new Date(d.timestamp).toLocaleDateString('tr-TR'));
    const values = data.map(d => parseFloat(d.total_value));
    
    // Gradient
    const gradient = ctx.createLinearGradient(0, 0, 0, 400);
    gradient.addColorStop(0, 'rgba(41, 98, 255, 0.2)');
    gradient.addColorStop(1, 'rgba(41, 98, 255, 0.0)');

    if (performanceChart) performanceChart.destroy();
    
    performanceChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [{
                label: 'Portfolio Value',
                data: values,
                borderColor: '#2962ff',
                backgroundColor: gradient,
                borderWidth: 2,
                fill: true,
                tension: 0.4,
                pointRadius: 0,
                pointHitRadius: 10
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: { grid: { color: '#2a2e39' }, ticks: { font: { size: 10 } } },
                y: { grid: { color: '#2a2e39' }, beginAtZero: false, position: 'right', ticks: { font: { size: 10 } } }
            },
            plugins: { legend: { display: false } }
        }
    });
}

function renderSignals(signals) {
    const container = document.getElementById('signalsList');
    container.innerHTML = '';
    
    if (!signals || signals.length === 0) {
        container.innerHTML = '<div class="text-muted">No active signals.</div>';
        return;
    }
    
    // Group signals
    const rebalanceSignals = signals.filter(s => s.signal_type === 'REBALANCE' || s.message.includes('Hedef:'));
    const opportunitySignals = signals.filter(s => !rebalanceSignals.includes(s));
    
    const renderSignalCard = (sig) => {
        const actionCls = sig.action === 'BUY' ? 'BUY' : 'SELL';
        
        let amount = 0;
        const budgetMatch = sig.message.match(/~₺?([0-9.,]+)/);
        if (budgetMatch) {
            amount = budgetMatch[1].replace(/,/g, '');
        } else {
            let match = sig.message.match(/([0-9.,]+)/);
            if (match) amount = match[1].replace(/,/g, '');
        }
        
        const dateStr = new Date(sig.created_at).toLocaleString('tr-TR', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });

        const isIpo = sig.signal_type === 'IPO_ALERT';
        const isKap = sig.signal_type === 'KAP_ALERT';
        
        let displayMsg = sig.message;
        if (isIpo) {
            if (budgetMatch) {
                displayMsg = `<span style="color: var(--success); font-weight: 600;">~ ${budgetMatch[1]} ₺ Alım Önerisi</span>. Detaylar ve haberler için tıklayın.`;
            } else {
                displayMsg = "Aktif Halka Arz. Detaylar ve haberler için tıklayın.";
            }
        } else if (isKap) {
            displayMsg = "KAP Bildirimi Analizi. Detaylar ve haberler için tıklayın.";
        }

        const isClickable = isIpo || isKap;
        const cardClickAttr = isClickable ? `onclick="openIpoDetailModal('${sig.asset_code}')" style="cursor: pointer;"` : '';
        const btnStyle = actionCls === 'BUY' ? 'btn-success' : 'btn-danger';
        return `
            <div class="signal-item ${actionCls}" ${cardClickAttr}>
                <div class="signal-header">
                    <div style="display: flex; flex-direction: column;">
                        <span style="font-weight: 600; font-size: 14px; color: var(--text-main);">${sig.asset_code}</span>
                        <span style="font-size: 0.72rem; color: var(--text-muted); margin-top: 2px;">Sinyal: ${dateStr}</span>
                    </div>
                    <span class="badge ${actionCls}">${sig.action}</span>
                </div>
                <div class="signal-msg" style="margin-top: 8px;">${displayMsg}</div>
                <button class="btn ${btnStyle} btn-sm w-100" style="margin-top: 10px;" 
                    onclick="event.stopPropagation(); quickLogTrade('${sig.asset_code}', '${sig.action}', '${amount}')">
                    ${sig.action}
                </button>
            </div>
        `;
    };
    
    let html = '';
    
    if (rebalanceSignals.length > 0) {
        html += `<h4 style="margin: 0 0 10px 0; padding-bottom: 5px; border-bottom: 1px solid rgba(255,255,255,0.1); color: var(--danger);"><span style="margin-right: 5px;">🚨</span> Portfolio Rebalancing</h4>`;
        html += `<div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 15px; align-items: start; margin-bottom: 20px;">`;
        rebalanceSignals.forEach(sig => { html += renderSignalCard(sig); });
        html += `</div>`;
    }
    
    if (opportunitySignals.length > 0) {
        html += `<h4 style="margin: 0 0 10px 0; padding-bottom: 5px; border-bottom: 1px solid rgba(255,255,255,0.1); color: var(--accent-blue);"><span style="margin-right: 5px;">💡</span> Market Opportunities</h4>`;
        html += `<div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 15px; align-items: start;">`;
        opportunitySignals.forEach(sig => { html += renderSignalCard(sig); });
        html += `</div>`;
    }
    
    // We already use CSS grid for `.signals-list`, so we should remove the class from the container to avoid double-grid
    container.className = "";
    container.innerHTML = html;
}

function renderHoldings(data) {
    const tbody = document.getElementById('holdingsTableBody');
    tbody.innerHTML = '';
    
    data.holdings.forEach(h => {
        const pnl = parseFloat(h.pnl);
        const pnlClass = pnl >= 0 ? 'text-success' : 'text-danger';
        
        const isIpoOrStock = h.asset_type === 'IPO' || h.asset_code.length > 3;
        const clickHandler = isIpoOrStock 
            ? `openIpoDetailModal('${h.asset_code}')` 
            : `openFundDetailModal('${h.asset_code}')`;

        const valorBadge = (h.buy_valor_days !== undefined && h.sell_valor_days !== undefined && h.asset_type !== 'GOLD' && h.asset_type !== 'CURRENCY' && !isIpoOrStock) 
            ? `<span style="font-size: 0.7rem; padding: 2px 6px; border-radius: 4px; background: rgba(41,98,255,0.15); color: var(--accent-blue); margin-left: 6px; cursor: pointer;" onclick="openFundDetailModal('${h.asset_code}')">T+${h.buy_valor_days}/T+${h.sell_valor_days}</span>`
            : '';
        
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td><strong style="cursor: pointer;" onclick="${clickHandler}">${h.asset_code}</strong>${valorBadge}</td>
            <td>${h.asset_type}</td>
            <td>${parseFloat(h.quantity).toLocaleString()}</td>
            <td>${parseFloat(h.cost_basis).toFixed(4)}</td>
            <td>${parseFloat(h.current_price).toFixed(4)}</td>
            <td>${formatMoney(parseFloat(h.current_value))}</td>
            <td class="${pnlClass}">${formatMoney(pnl)} (${formatPct(h.pnl_pct)})</td>
        `;
        tbody.appendChild(tr);
    });
}

let currentMarketTab = 'currencies'; // 'currencies' or 'funds' or 'ipos'
let currentIpoTab = 'ACTIVE';
let currentFundSubTab = 'FEATURED'; // 'FEATURED' or 'ALL'
let marketSearchTerm = '';

function setIpoTab(tab) {
    currentIpoTab = tab;
    renderMarketOverview();
}

function setFundSubTab(tab) {
    currentFundSubTab = tab;
    renderMarketOverview();
}


function renderMarketOverview() {
    const container = document.getElementById('marketDataList');
    const countDisplay = document.getElementById('marketCount');
    if (!container || !marketData) return;
    
    let html = '';
    let count = 0;
    const term = marketSearchTerm.toLowerCase();
    
    if (currentMarketTab === 'currencies') {
        const { currencies, policy_rate, gold } = marketData;
        
        // Add Policy Rate
        if ('policy rate'.includes(term) || 'tcmb'.includes(term)) {
            html += `
                <div class="market-item">
                    <div class="market-item-top">
                        <span class="market-item-code">TCMB Policy Rate</span>
                        <span class="market-item-value rate" style="color: var(--warning);">${parseFloat(policy_rate).toFixed(2)}%</span>
                    </div>
                    <div class="market-item-name">Central Bank Policy Rate</div>
                </div>
            `;
            count++;
        }
        
        // Add Gold
        if ('gold'.includes(term) || 'altin'.includes(term)) {
            html += `
                <div class="market-item">
                    <div class="market-item-top">
                        <span class="market-item-code">Gold (Gram)</span>
                        <span class="market-item-value">${parseFloat(gold).toLocaleString('tr-TR', {minimumFractionDigits: 2, maximumFractionDigits: 2})} ₺</span>
                    </div>
                    <div class="market-item-name">Gram Gold Price (TRY)</div>
                </div>
            `;
            count++;
        }
        
        // Add Currencies
        for (const [code, rate] of Object.entries(currencies)) {
            if (code.toLowerCase().includes(term)) {
                html += `
                    <div class="market-item">
                        <div class="market-item-top">
                            <span class="market-item-code">${code}/TRY</span>
                            <span class="market-item-value">${parseFloat(rate).toLocaleString('tr-TR', {minimumFractionDigits: 4, maximumFractionDigits: 4})} ₺</span>
                        </div>
                        <div class="market-item-name">TCMB Exchange Rate</div>
                    </div>
                `;
                count++;
            }
        }
    } else if (currentMarketTab === 'funds') {
        const funds = marketData.funds || {};
        const featuredCodes = ['TIV', 'TIE', 'IPB', 'TI1', 'TTE', 'YAY', 'AFA', 'IPV', 'GLD', 'ACC', 'MAC', 'YAS', 'HKH', 'IDF', 'IIH', 'AAS', 'AAJ', 'AAL', 'AAV', 'ABE'];
        
        html += `
            <div class="market-tabs" style="grid-column: 1 / -1; margin-bottom: 12px; margin-top: 5px; border-bottom: none; gap: 4px; padding-bottom: 0;">
                <button class="market-tab ${currentFundSubTab==='FEATURED'?'active':''}" style="font-size: 0.75rem; padding: 0.3rem 0.6rem;" onclick="setFundSubTab('FEATURED')">Öne Çıkan & Portföy (${featuredCodes.length})</button>
                <button class="market-tab ${currentFundSubTab==='ALL'?'active':''}" style="font-size: 0.75rem; padding: 0.3rem 0.6rem;" onclick="setFundSubTab('ALL')">Tüm TEFAS Fonları (${Object.keys(funds).length})</button>
            </div>
        `;

        const sortedFunds = Object.entries(funds).sort((a, b) => a[0].localeCompare(b[0]));
        
        for (const [code, info] of sortedFunds) {
            const name = info.name || '';
            const buyVal = info.buy_valor_days !== undefined ? info.buy_valor_days : 1;
            const sellVal = info.sell_valor_days !== undefined ? info.sell_valor_days : 2;

            // If term is provided, filter across all funds regardless of tab
            const isMatch = code.toLowerCase().includes(term) || name.toLowerCase().includes(term);
            const inTab = (currentFundSubTab === 'ALL') || (currentFundSubTab === 'FEATURED' && featuredCodes.includes(code));

            if (isMatch && (term.length > 0 || inTab)) {
                html += `
                    <div class="market-item" onclick="openFundDetailModal('${code}')" style="cursor: pointer;">
                        <div class="market-item-top">
                            <span class="market-item-code">${code}</span>
                            <span class="market-item-value">${parseFloat(info.price).toFixed(6)}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 4px; gap: 6px;">
                            <span class="market-item-name" title="${name}" style="flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 0.72rem; color: var(--text-muted);">${name}</span>
                            <span style="font-size: 0.65rem; font-weight: 600; padding: 1px 5px; border-radius: 4px; background: rgba(41,98,255,0.15); color: var(--accent-blue); flex-shrink: 0;">T+${buyVal}/T+${sellVal}</span>
                        </div>
                    </div>
                `;
                count++;
            }

        }
    }

 else if (currentMarketTab === 'ipos') {
        const ipos = marketData.ipos || [];
        const groups = { ACTIVE: [], UPCOMING: [], DRAFT: [], COMPLETED: [], CANCELLED: [] };
        
        for (const ipo of ipos) {
            const code = ipo.asset_code || '';
            const company = ipo.company || '';
            if (code.toLowerCase().includes(term) || company.toLowerCase().includes(term)) {
                const status = ipo.status || 'COMPLETED';
                if (groups[status]) groups[status].push(ipo);
                else groups['COMPLETED'].push(ipo);
                count++;
            }
        }
        
        html += `
            <div class="market-tabs" style="grid-column: 1 / -1; margin-bottom: 12px; margin-top: 5px; border-bottom: none; gap: 4px; padding-bottom: 0;">
                <button class="market-tab ${currentIpoTab==='ACTIVE'?'active':''}" style="font-size: 0.75rem; padding: 0.3rem 0.6rem;" onclick="setIpoTab('ACTIVE')">Talep Toplanan (${groups.ACTIVE.length})</button>
                <button class="market-tab ${currentIpoTab==='UPCOMING'?'active':''}" style="font-size: 0.75rem; padding: 0.3rem 0.6rem;" onclick="setIpoTab('UPCOMING')">Onaylı (${groups.UPCOMING.length})</button>
                <button class="market-tab ${currentIpoTab==='DRAFT'?'active':''}" style="font-size: 0.75rem; padding: 0.3rem 0.6rem;" onclick="setIpoTab('DRAFT')">Taslak (${groups.DRAFT.length})</button>
                <button class="market-tab ${currentIpoTab==='COMPLETED'?'active':''}" style="font-size: 0.75rem; padding: 0.3rem 0.6rem;" onclick="setIpoTab('COMPLETED')">Biten (${groups.COMPLETED.length})</button>
            </div>
        `;
        
        const groupMapping = {
            'ACTIVE': { list: groups.ACTIVE, color: '#089981', label: 'AKTİF' },
            'UPCOMING': { list: groups.UPCOMING, color: '#2962ff', label: 'YAKINDA' },
            'DRAFT': { list: groups.DRAFT, color: '#e2a514', label: 'TASLAK' },
            'COMPLETED': { list: groups.COMPLETED, color: '#787b86', label: 'BİTTİ' }
        };
        
        const activeGroup = groupMapping[currentIpoTab];
        if (activeGroup && activeGroup.list.length > 0) {
            for (const ipo of activeGroup.list) {
                html += `
                    <div class="market-item" onclick="openIpoDetailModal('${ipo.asset_code}')" style="cursor: pointer; border-left: 2px solid ${activeGroup.color};">
                        <div class="market-item-top">
                            <span class="market-item-code">${ipo.asset_code}</span>
                            <span class="market-item-value" style="color: ${activeGroup.color}; font-size: 0.75rem; font-weight: 600;">${activeGroup.label}</span>
                        </div>
                        <div class="market-item-name" title="${ipo.company}">${ipo.company}</div>
                        <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 4px;">🗓 ${ipo.book_building_dates}</div>
                    </div>
                `;
            }
        } else {
             html += `<div style="grid-column: 1 / -1; padding: 1rem; text-align: center; color: var(--text-muted); font-size: 0.85rem;">Bu kategoride IPO bulunmuyor.</div>`;
        }
    }
    
    if (count === 0) {
        html = '<div class="text-muted" style="padding: 1rem; text-align: center; font-size: 0.85rem;">No results found.</div>';
    }
    
    container.innerHTML = html;
    if (countDisplay) {
        countDisplay.textContent = `Showing ${count} items`;
    }
}

function switchMarketTab(tabName) {
    currentMarketTab = tabName;
    
    // Update active tab styling
    document.querySelectorAll('.market-tab').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Quick hack since we know the order
    const tabs = document.querySelectorAll('.market-tab');
    if (tabName === 'currencies' && tabs.length > 0) tabs[0].classList.add('active');
    if (tabName === 'funds' && tabs.length > 1) tabs[1].classList.add('active');
    if (tabName === 'ipos' && tabs.length > 2) tabs[2].classList.add('active');
    
    // Reset search when switching tabs for better UX
    document.getElementById('marketSearch').value = '';
    marketSearchTerm = '';
    
    renderMarketOverview();
}

function filterMarketOverview() {
    marketSearchTerm = document.getElementById('marketSearch').value;
    renderMarketOverview();
}

// Modal handling
function openTradeModal() {
    document.getElementById('tradeError').style.display = 'none';
    document.getElementById('tradeError').textContent = '';
    
    // Clear trade inputs & helpers to avoid stale values
    document.getElementById('tradePrice').value = '';
    document.getElementById('tradeTotalAmount').value = '';
    document.getElementById('tradeQuantity').value = '';
    document.getElementById('currentPriceHelper').textContent = '';
    document.getElementById('helperAmount').textContent = '';
    document.getElementById('helperQuantity').textContent = '';
    
    // Set current date by default (YYYY-MM-DD)
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('tradeDate').value = today;
    
    document.getElementById('tradeModal').classList.add('active');
}

function closeTradeModal() {
    document.getElementById('tradeError').style.display = 'none';
    document.getElementById('tradeModal').classList.remove('active');
}

function quickLogTrade(assetCode, action, amount) {
    openTradeModal();
    switchTradeMode('AMOUNT');
    
    const select = document.getElementById('tradeAssetSelect');
    const option = Array.from(select.options).find(opt => opt.value === assetCode);
    
    if (option) {
        select.value = assetCode;
        handleAssetChange();
    } else {
        select.value = 'CUSTOM';
        handleAssetChange();
        const codeInput = document.getElementById('tradeAssetCode');
        codeInput.value = assetCode;
        handleCustomAssetChange();
    }
    
    document.getElementById('tradeAction').value = action;
    if (amount && amount > 0) {
        document.getElementById('tradeTotalAmount').value = parseFloat(amount).toFixed(2);
        updateHelperMath();
    }
}


function handleAssetChange() {
    const select = document.getElementById('tradeAssetSelect');
    const customInputs = document.getElementById('customAssetInputs');
    const val = select.value;
    
    if (val === 'CUSTOM') {
        customInputs.style.display = 'block';
        document.getElementById('tradeAssetCode').required = true;
        document.getElementById('tradePrice').value = '';
        updateHelperMath();
    } else {
        customInputs.style.display = 'none';
        document.getElementById('tradeAssetCode').required = false;
        
        const dateVal = document.getElementById('tradeDate').value;
        if (dateVal) {
            checkHistoricalPrice();
            return;
        }
        
        // Auto-fill price
        let priceToFill = null;
        if (marketData) {
            if (marketData.funds && marketData.funds[val]) {
                priceToFill = marketData.funds[val].price;
            } else if (marketData.currencies && marketData.currencies[val]) {
                priceToFill = marketData.currencies[val];
            }
        }
        
        if (priceToFill) {
            document.getElementById('tradePrice').value = parseFloat(priceToFill).toFixed(6);
            document.getElementById('currentPriceHelper').textContent = `Current NAV: ${parseFloat(priceToFill).toFixed(6)}`;
            updateHelperMath();
        } else {
            document.getElementById('tradePrice').value = '';
            document.getElementById('currentPriceHelper').textContent = '';
        }
        
        // Check if we need to fetch historical price
        checkHistoricalPrice();
    }
}

function handleCustomAssetChange() {
    const input = document.getElementById('tradeAssetCode');
    const val = input.value.trim().toUpperCase(); // TEFAS and TCMB codes are uppercase
    
    if (val === '') {
        document.getElementById('tradePrice').value = '';
        updateHelperMath();
        return;
    }
    const dateVal = document.getElementById('tradeDate').value;
    
    let priceToFill = null;
    let kindToFill = null;
    if (marketData) {
        if (val === 'GLD' && marketData.gold) {
            priceToFill = marketData.gold;
            kindToFill = 'GOLD';
        } else if (marketData.funds && marketData.funds[val]) {
            priceToFill = marketData.funds[val].price;
            kindToFill = 'MUTUAL_FUND';
        } else if (marketData.currencies && marketData.currencies[val]) {
            priceToFill = marketData.currencies[val];
            kindToFill = 'CURRENCY';
        } else if (marketData.ipos && marketData.ipos.find(ipo => ipo.asset_code === val)) {
            // We don't have the price locally, but we know it's an IPO so we can set the type
            kindToFill = 'IPO';
        }
    }
    
    if (priceToFill || kindToFill === 'IPO') {
        if (priceToFill) {
            document.getElementById('tradePrice').value = parseFloat(priceToFill).toFixed(6);
            document.getElementById('currentPriceHelper').textContent = `Current NAV: ${parseFloat(priceToFill).toFixed(6)}`;
        }
        
        // Auto-select asset type if it's a known type
        const typeSelect = document.getElementById('tradeAssetType');
        if (kindToFill === 'CURRENCY') {
            typeSelect.value = 'CURRENCY';
        } else if (kindToFill === 'MUTUAL_FUND') {
            typeSelect.value = 'EQUITY'; 
        } else if (kindToFill === 'GOLD') {
            typeSelect.value = 'GOLD';
        } else if (kindToFill === 'IPO') {
            typeSelect.value = 'EQUITY';
        }
        
        updateHelperMath();
        
        if (dateVal) checkHistoricalPrice();
    } else {
        document.getElementById('tradePrice').value = '';
        document.getElementById('currentPriceHelper').textContent = '';
        updateHelperMath();
        
        checkHistoricalPrice(true);
    }
}

async function checkHistoricalPrice(forceCheck = false) {
    let dateVal = document.getElementById('tradeDate').value;
    
    let assetCode = document.getElementById('tradeAssetSelect').value;
    if (assetCode === 'CUSTOM') {
        assetCode = document.getElementById('tradeAssetCode').value.trim().toUpperCase();
    }
    
    if (!assetCode) return;
    if (!dateVal && !forceCheck) return;
    
    if (!dateVal) {
        dateVal = new Date().toISOString().split('T')[0];
    }
    
    try {
        const res = await fetchAPI(`/market/historical?asset_code=${assetCode}&date=${dateVal}`);
        if (res && res.price && parseFloat(res.price) > 0) {
            const priceFmt = parseFloat(res.price).toFixed(6);
            document.getElementById('tradePrice').value = priceFmt;
            document.getElementById('currentPriceHelper').textContent = `NAV: ${priceFmt}`;
            updateHelperMath();
        }
    } catch (e) {
        console.error("Failed to fetch historical price", e);
    }
}


document.getElementById('tradeDate').addEventListener('change', checkHistoricalPrice);
document.getElementById('tradeDate').addEventListener('input', checkHistoricalPrice);


function parseLocalizedFloat(str) {
    if (typeof str !== 'string') return parseFloat(str);
    str = str.trim();
    if (!str) return NaN;
    
    // Check if it has a comma
    if (str.includes(',')) {
        // If there's no dot, or comma comes after dot (e.g. 1.234,56)
        if (!str.includes('.') || str.lastIndexOf(',') > str.lastIndexOf('.')) {
            str = str.replace(/\./g, '').replace(',', '.');
        } else {
            // Comma comes before dot (e.g. 1,234.56), US format
            str = str.replace(/,/g, '');
        }
    }
    return parseFloat(str);
}

function updateHelperMath() {
    const price = parseLocalizedFloat(document.getElementById('tradePrice').value);
    const helperAmount = document.getElementById('helperAmount');
    const helperQuantity = document.getElementById('helperQuantity');
    
    helperAmount.textContent = '';
    helperQuantity.textContent = '';
    
    if (!price || isNaN(price) || price <= 0) return;
    
    if (currentTradeMode === 'AMOUNT') {
        const amount = parseLocalizedFloat(document.getElementById('tradeTotalAmount').value);
        if (!isNaN(amount) && amount >= 0) {
            const qty = amount / price;
            helperAmount.textContent = `~ ${qty.toFixed(6)} Adet`;
        }
    } else {
        const qty = parseLocalizedFloat(document.getElementById('tradeQuantity').value);
        if (!isNaN(qty) && qty >= 0) {
            const amount = qty * price;
            helperQuantity.textContent = `~ ${amount.toFixed(2)} TRY`;
        }
    }
}

function switchTradeMode(mode) {
    currentTradeMode = mode;
    
    // Toggle active classes
    document.getElementById('btnModeAmount').classList.toggle('active', mode === 'AMOUNT');
    document.getElementById('btnModeQuantity').classList.toggle('active', mode === 'QUANTITY');
    
    // Toggle visibility
    document.getElementById('groupAmount').style.display = mode === 'AMOUNT' ? 'block' : 'none';
    document.getElementById('groupQuantity').style.display = mode === 'QUANTITY' ? 'block' : 'none';
    
    // Manage required attributes
    document.getElementById('tradeTotalAmount').required = (mode === 'AMOUNT');
    document.getElementById('tradeQuantity').required = (mode === 'QUANTITY');
    
    updateHelperMath();
}




async function submitTrade(e) {
    e.preventDefault();
    
    const select = document.getElementById('tradeAssetSelect');
    let assetCode = select.value;
    let assetType = '';
    
    if (assetCode === 'CUSTOM') {
        assetCode = document.getElementById('tradeAssetCode').value;
        assetType = document.getElementById('tradeAssetType').value;
    } else {
        assetType = select.options[select.selectedIndex].getAttribute('data-type');
    }
    
    const priceVal = parseLocalizedFloat(document.getElementById('tradePrice').value);
    let finalQuantity = 0;
    
    if (currentTradeMode === 'AMOUNT') {
        const amountVal = parseLocalizedFloat(document.getElementById('tradeTotalAmount').value);
        finalQuantity = amountVal / priceVal;
    } else {
        finalQuantity = parseLocalizedFloat(document.getElementById('tradeQuantity').value);
    }
    
    const errorDiv = document.getElementById('tradeError');
    errorDiv.style.display = 'none';
    errorDiv.textContent = '';
    
    if (isNaN(priceVal) || isNaN(finalQuantity) || priceVal <= 0 || finalQuantity <= 0) {
        errorDiv.textContent = "Lütfen geçerli bir fiyat ve miktar/tutar girin.";
        errorDiv.style.display = 'block';
        return;
    }
    
    const payload = {
        asset_code: assetCode,
        asset_type: assetType,
        action: document.getElementById('tradeAction').value,
        quantity: finalQuantity.toFixed(6),
        price: priceVal.toFixed(6),
        notes: '',
        timestamp: document.getElementById('tradeDate').value
    };

    
    // Disable submit button visually if possible
    const submitBtn = e.target.querySelector('button[type="submit"]');
    if (submitBtn) submitBtn.disabled = true;
    
    try {
        const res = await fetch(`${API_BASE}/trades`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        
        if (res.ok) {
            closeTradeModal();
            refreshAll();
            e.target.reset();
        } else {
            const errData = await res.json().catch(() => ({}));
            // Provide a user-friendly error
            let errMsg = errData.detail || res.statusText || 'Bilinmeyen bir hata oluştu.';
            // Map common backend errors
            if (errMsg.includes('Insufficient quantity')) {
                errMsg = 'Yetersiz bakiye: Bu varlıktan satmak istediğiniz kadar elinizde bulunmuyor.';
            } else if (errMsg.includes('Holding not found')) {
                errMsg = 'Hata: Portföyünüzde bu varlıktan bulunmuyor, bu yüzden satış yapamazsınız.';
            }
            errorDiv.textContent = errMsg;
            errorDiv.style.display = 'block';
        }
    } catch (err) {
        console.error(err);
        errorDiv.textContent = 'Sunucuyla bağlantı kurulamadı.';
        errorDiv.style.display = 'block';
    } finally {
        if (submitBtn) submitBtn.disabled = false;
    }
}

// --- Balance Modal Functions ---
function openBalanceModal() {
    const elCash = document.getElementById('cashBalance');
    const currentCashText = elCash ? elCash.textContent : '---';
    document.getElementById('balanceModalCurrent').textContent = currentCashText;
    document.getElementById('balanceInput').value = '';
    document.getElementById('balanceError').style.display = 'none';
    document.getElementById('balanceModal').classList.add('active');
}

function closeBalanceModal() {
    document.getElementById('balanceModal').classList.remove('active');
}

async function submitBalance() {
    const inputVal = document.getElementById('balanceInput').value;
    const amount = parseLocalizedFloat(inputVal);
    const errorDiv = document.getElementById('balanceError');
    errorDiv.style.display = 'none';
    
    if (isNaN(amount) || amount < 0) {
        errorDiv.textContent = 'Lütfen geçerli pozitif bir tutar girin.';
        errorDiv.style.display = 'block';
        return;
    }
    
    try {
        const res = await fetch(`${API_BASE}/balance`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ amount: amount.toString() })
        });
        
        if (res.ok) {
            closeBalanceModal();
            refreshAll();
        } else {
            const errData = await res.json().catch(() => ({}));
            errorDiv.textContent = errData.detail || 'Bakiye güncellenemedi.';
            errorDiv.style.display = 'block';
        }
    } catch (err) {
        console.error(err);
        errorDiv.textContent = 'Sunucuyla bağlantı kurulamadı.';
        errorDiv.style.display = 'block';
    }
}

async function openFundDetailModal(assetCode) {
    const modal = document.getElementById('fundDetailModal');
    const title = document.getElementById('fundModalTitle');
    const body = document.getElementById('fundModalBody');
    const actionBtn = document.getElementById('fundModalActionBtn');

    title.textContent = `Fon Detayı — ${assetCode}`;
    body.innerHTML = '<div style="color: var(--text-muted); padding: 1rem; text-align: center;">Yükleniyor...</div>';
    modal.classList.add('active');

    if (assetCode === 'GLD') {
        title.textContent = `Değerli Metal Detayı — Altın (GLD)`;
        const price = marketData && marketData.gold ? parseFloat(marketData.gold) : 0;
        const priceFmt = price > 0 ? price.toFixed(2) + ' ₺' : '---';
        
        body.innerHTML = `
            <div style="background: rgba(0,0,0,0.2); padding: 12px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.06);">
                <div style="font-size: 0.8rem; color: var(--text-muted);">Gram Altın Fiyatı (TCMB)</div>
                <div style="font-size: 1.4rem; font-weight: 700; color: var(--warning); margin-top: 2px;">${priceFmt}</div>
            </div>

            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                <div style="background: rgba(0,0,0,0.2); padding: 10px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.06);">
                    <div style="font-size: 0.75rem; color: var(--text-muted);">Vergi / Stopaj</div>
                    <div style="font-size: 1rem; font-weight: 600; color: var(--success); margin-top: 2px;">%0 (Muaf)</div>
                </div>
                <div style="background: rgba(0,0,0,0.2); padding: 10px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.06);">
                    <div style="font-size: 0.75rem; color: var(--text-muted);">Kambiyo Vergisi</div>
                    <div style="font-size: 1rem; font-weight: 600; color: var(--text-main); margin-top: 2px;">%0.2 (Banka)</div>
                </div>
            </div>
            
            <div style="font-size: 0.75rem; color: var(--text-muted); line-height: 1.3; margin-top: 4px;">
                * Fiziki altın veya banka altın hesabı alımlarında %0.2 kambiyo vergisi uygulanabilir.
            </div>
        `;

        actionBtn.onclick = () => {
            closeFundDetailModal();
            quickLogTrade('GLD', 'BUY', 0);
        };
        return;
    }

    try {
        const detail = await fetchAPI(`/market/fund_detail?code=${assetCode}`);
        if (!detail) {
            body.innerHTML = '<div style="color: var(--danger); padding: 1rem;">Fon detayları alınamadı.</div>';
            return;
        }

        const buyVal = detail.buy_valor_days !== undefined ? detail.buy_valor_days : 1;
        const sellVal = detail.sell_valor_days !== undefined ? detail.sell_valor_days : 2;
        const stopajPct = (detail.stopaj_rate * 100).toFixed(1);
        const priceFmt = parseFloat(detail.price) > 0 ? parseFloat(detail.price).toFixed(6) + ' ₺' : '---';

        body.innerHTML = `
            <div style="background: rgba(0,0,0,0.2); padding: 12px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.06);">
                <div style="font-size: 0.8rem; color: var(--text-muted);">Güncel NAV Fiyatı</div>
                <div style="font-size: 1.4rem; font-weight: 700; color: var(--accent-blue); margin-top: 2px;">${priceFmt}</div>
            </div>

            <div style="background: rgba(41,98,255,0.08); padding: 14px; border-radius: 8px; border: 1px solid rgba(41,98,255,0.2);">
                <div style="font-size: 0.85rem; font-weight: 600; color: var(--accent-blue); margin-bottom: 8px;">⏳ Valör Tipi (Takas Süresi)</div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 6px; font-size: 0.9rem;">
                    <span>Alış Valörü (T+X):</span>
                    <strong style="color: var(--text-main);">T+${buyVal} ${buyVal === 0 ? '(Aynı Gün)' : `(${buyVal} İş Günü)`}</strong>
                </div>
                <div style="display: flex; justify-content: space-between; font-size: 0.9rem;">
                    <span>Satış Valörü (T+Y):</span>
                    <strong style="color: var(--text-main);">T+${sellVal} ${sellVal === 0 ? '(Aynı Gün)' : `(${sellVal} İş Günü)`}</strong>
                </div>
            </div>

            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                <div style="background: rgba(0,0,0,0.2); padding: 10px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.06);">
                    <div style="font-size: 0.75rem; color: var(--text-muted);">Stopaj Oranı</div>
                    <div style="font-size: 1rem; font-weight: 600; color: ${detail.stopaj_rate === 0 ? 'var(--success)' : 'var(--text-main)'}; margin-top: 2px;">%${stopajPct} ${detail.stopaj_rate === 0 ? '(Muaf)' : ''}</div>
                </div>
                <div style="background: rgba(0,0,0,0.2); padding: 10px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.06);">
                    <div style="font-size: 0.75rem; color: var(--text-muted);">İşCep Son Emir</div>
                    <div style="font-size: 1rem; font-weight: 600; color: var(--warning); margin-top: 2px;">13:30</div>
                </div>
            </div>
            
            <div style="font-size: 0.75rem; color: var(--text-muted); line-height: 1.3; margin-top: 4px;">
                * 13:30'dan sonra verilen İşCep emirleri 1 sonraki iş gününün valörüne tabi olur.
            </div>
        `;

        actionBtn.onclick = () => {
            closeFundDetailModal();
            quickLogTrade(assetCode, 'BUY', 0);
        };
    } catch (e) {
        console.error(e);
        body.innerHTML = '<div style="color: var(--danger); padding: 1rem;">Hata oluştu.</div>';
    }
}

function closeFundDetailModal() {
    document.getElementById('fundDetailModal').classList.remove('active');
}

async function openIpoDetailModal(assetCode) {
    const modal = document.getElementById('ipoDetailModal');
    const title = document.getElementById('ipoModalTitle');
    const body = document.getElementById('ipoModalBody');
    const kapList = document.getElementById('ipoKapList');

    if (!modal || !title || !body || !kapList) {
        console.error("IPO Detail Modal elements not found. index.html might be cached. Please press Ctrl+F5 to hard-reload.");
        alert("Lütfen tarayıcınızı yenileyin (Ctrl + F5 veya Cmd + Shift + R). Yeni eklenen arayüz bileşenleri tarayıcı önbelleğinden dolayı henüz yüklenemedi.");
        return;
    }

    title.textContent = `Şirket Detayı — ${assetCode}`;
    body.innerHTML = '<div style="color: var(--text-muted); padding: 1rem; text-align: center;">Yükleniyor...</div>';
    kapList.innerHTML = '<div style="color: var(--text-muted); padding: 1rem; text-align: center;">KAP Haberleri Yükleniyor...</div>';
    
    modal.classList.add('active');

    const ipo = marketData.ipos ? marketData.ipos.find(i => i.asset_code === assetCode) : null;
    let companyName = ipo ? ipo.company : '';
    let bookBuildingDates = ipo ? ipo.book_building_dates : '';
    let statusLabel = ipo ? ipo.status : 'BIST';

    const ipoSignal = signalsData ? signalsData.find(s => s.asset_code === assetCode && s.signal_type === 'IPO_ALERT') : null;
    let budgetText = '';
    if (ipoSignal) {
        const match = ipoSignal.message.match(/~₺?([0-9.,]+)\s*(?:alım önerisi|TRY|₺)/i);
        if (match) {
            budgetText = `~ ${match[1]} ₺`;
        }
    }

    let priceText = '---';
    try {
        const detail = await fetchAPI(`/market/fund_detail?code=${assetCode}`);
        if (detail && parseFloat(detail.price) > 0) {
            priceText = parseFloat(detail.price).toFixed(2) + ' ₺';
        }
    } catch (e) {
        console.error("Could not fetch price", e);
    }

    try {
        const disclosures = await fetchAPI('/kap/disclosures?limit=100');
        const matched = disclosures ? disclosures.filter(d => d.stock_code.toUpperCase() === assetCode.toUpperCase()) : [];

        if (!companyName && matched.length > 0) {
            companyName = matched[0].company_name;
        }

        body.innerHTML = `
            <div style="background: rgba(0,0,0,0.2); padding: 12px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.06); display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <div style="font-size: 0.8rem; color: var(--text-muted);">Güncel Fiyat</div>
                    <div style="font-size: 1.4rem; font-weight: 700; color: var(--accent-blue); margin-top: 2px;">${priceText}</div>
                </div>
                ${budgetText ? `
                <div style="text-align: center;">
                    <div style="font-size: 0.8rem; color: var(--text-muted);">Önerilen Alım Tutarı</div>
                    <div style="font-size: 1.3rem; font-weight: 700; color: var(--success); margin-top: 2px;">${budgetText}</div>
                </div>
                ` : ''}
                <div style="text-align: right;">
                    <span style="font-size: 0.75rem; font-weight: 600; padding: 4px 10px; border-radius: 12px; background: ${statusLabel === 'ACTIVE' ? 'rgba(8,153,129,0.15)' : 'rgba(255,255,255,0.08)'}; color: ${statusLabel === 'ACTIVE' ? '#089981' : 'var(--text-muted)'};">
                        ${statusLabel}
                    </span>
                </div>
            </div>

            <div style="display: flex; flex-direction: column; gap: 8px;">
                <div style="font-size: 0.95rem; line-height: 1.4;"><strong>Şirket Unvanı:</strong> <span style="color: var(--text-main); font-weight: 500;">${companyName || assetCode}</span></div>
                ${(bookBuildingDates && statusLabel !== 'COMPLETED') ? `<div style="font-size: 0.95rem; line-height: 1.4;"><strong>Talep Toplama Tarihleri:</strong> <span style="color: var(--text-main); font-weight: 500;">${bookBuildingDates}</span></div>` : ''}
            </div>
        `;

        const actionBtn = document.getElementById('ipoModalActionBtn');
        if (actionBtn) {
            if (statusLabel === 'COMPLETED') {
                actionBtn.textContent = 'Hızlı İşlem Logla';
                actionBtn.className = 'btn btn-primary';
                actionBtn.onclick = () => {
                    closeIpoDetailModal();
                    quickLogTrade(assetCode, 'BUY', 0);
                };
            } else {
                actionBtn.textContent = 'Hızlı Alım Logla (Halka Arz)';
                actionBtn.className = 'btn btn-success';
                let numericAmount = 0;
                if (budgetText) {
                    const cleanAmountStr = budgetText.replace(/[^0-9.]/g, '');
                    numericAmount = parseFloat(cleanAmountStr) || 0;
                }
                actionBtn.onclick = () => {
                    closeIpoDetailModal();
                    quickLogTrade(assetCode, 'BUY', numericAmount);
                };
            }
        }

        if (matched.length === 0) {
            kapList.innerHTML = '<div style="color: var(--text-muted); text-align: center; padding: 15px; font-size: 0.9rem;">Bu şirkete ait kaydedilmiş KAP analizi bulunamadı.</div>';
        } else {
            let kapHtml = '';
            matched.forEach(d => {
                const sentimentColor = d.sentiment === 'BULLISH' ? '#089981' : (d.sentiment === 'BEARISH' ? 'var(--danger)' : '#787b86');
                const sentimentLabel = d.sentiment === 'BULLISH' ? '🟢 OLUMLU (BULLISH)' : (d.sentiment === 'BEARISH' ? '🔴 OLUMSUZ (BEARISH)' : '⚪️ NÖTR');
                
                const formattedDate = new Date(d.publish_date).toLocaleString('tr-TR', {
                    day: '2-digit',
                    month: '2-digit',
                    year: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit'
                });

                const urgencyLabel = d.urgency === 'HIGH' ? '🔴 Yüksek' : (d.urgency === 'MEDIUM' ? '🟡 Orta' : '🟢 Düşük');

                kapHtml += `
                    <div style="background: rgba(255,255,255,0.02); border: 1px solid rgba(255,255,255,0.05); padding: 14px; border-radius: 8px; display: flex; flex-direction: column; gap: 8px; border-left: 4px solid ${sentimentColor};">
                        
                        <!-- Top Row: Title & Sentiment -->
                        <div style="display: flex; justify-content: space-between; align-items: start; gap: 10px;">
                            <div style="font-size: 0.9rem; font-weight: 700; color: var(--text-main);">${d.subject}</div>
                            <span style="font-size: 0.72rem; font-weight: 700; padding: 2px 8px; border-radius: 4px; background: ${sentimentColor}20; color: ${sentimentColor}; white-space: nowrap;">
                                ${sentimentLabel}
                            </span>
                        </div>

                        <!-- Parameters Badges Grid -->
                        <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; background: rgba(0,0,0,0.15); padding: 8px 12px; border-radius: 6px; font-size: 0.75rem;">
                            <div style="color: var(--text-muted);">🗓 Bildirim Tarihi: <strong style="color: var(--text-main); font-weight: 500;">${formattedDate}</strong></div>
                            <div style="color: var(--text-muted);">⚡️ Etki Derecesi: <strong style="color: var(--text-main); font-weight: 500;">${d.impact_score.toFixed(2)}</strong></div>
                            <div style="color: var(--text-muted);">📌 Olay Tipi: <strong style="color: var(--text-main); font-weight: 500; text-transform: uppercase;">${d.event_type || 'Diğer'}</strong></div>
                            <div style="color: var(--text-muted);">⚠️ Aciliyet: <strong style="color: var(--text-main); font-weight: 500;">${urgencyLabel}</strong></div>
                        </div>

                        <!-- Summary Block -->
                        <div style="font-size: 0.85rem; color: var(--text-secondary); line-height: 1.45; background: rgba(255,255,255,0.01); padding: 10px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.03);">
                            ${d.summary_tr}
                        </div>

                        <!-- Footer: Links -->
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 2px; font-size: 0.75rem;">
                            <span style="color: var(--text-muted);">KAP No: #${d.disclosure_index}</span>
                            <a href="https://www.kap.org.tr/tr/Bildirim/${d.disclosure_index}" target="_blank" style="color: var(--accent-blue); text-decoration: none; font-weight: 600;">Orijinal KAP Bildirimi Aç ↗</a>
                        </div>
                    </div>
                `;
            });
            kapList.innerHTML = kapHtml;
        }
    } catch (e) {
        console.error("Failed to load disclosures", e);
        kapList.innerHTML = '<div style="color: var(--danger); text-align: center; padding: 15px;">KAP haberleri yüklenirken hata oluştu.</div>';
    }
}

function closeIpoDetailModal() {
    document.getElementById('ipoDetailModal').classList.remove('active');
}

// --- Sync Subsystem Functions ---
function openSyncModal() {
    document.getElementById('syncModal').classList.add('active');
    loadSyncStatus();
    loadPendingTrades();
    loadSyncHistory();
    switchSyncTab('pending');
}

function closeSyncModal() {
    document.getElementById('syncModal').classList.remove('active');
}

function switchSyncTab(tab) {
    document.getElementById('tabPendingTrades').classList.remove('active');
    document.getElementById('tabSyncSettings').classList.remove('active');
    document.getElementById('tabSyncHistory').classList.remove('active');
    
    let btnId = 'tabPendingTrades';
    if (tab === 'settings') btnId = 'tabSyncSettings';
    if (tab === 'history') {
        btnId = 'tabSyncHistory';
        loadSyncHistory();
    }
    
    document.getElementById(btnId).classList.add('active');
    
    document.getElementById('syncContentPending').style.display = tab === 'pending' ? 'block' : 'none';
    document.getElementById('syncContentSettings').style.display = tab === 'settings' ? 'block' : 'none';
    document.getElementById('syncContentHistory').style.display = tab === 'history' ? 'block' : 'none';
}

async function loadSyncHistory() {
    const logs = await fetchAPI('/sync/history');
    const container = document.getElementById('syncLogsList');
    if (!container) return;
    
    container.innerHTML = '';
    
    if (!logs || logs.length === 0) {
        container.innerHTML = '<div style="padding: 20px; text-align: center; color: var(--text-muted);">Hiç senkronizasyon geçmişi bulunamadı.</div>';
        return;
    }
    
    logs.forEach(log => {
        const card = document.createElement('div');
        card.className = 'sync-log-card';
        card.style.background = 'rgba(255,255,255,0.02)';
        card.style.border = '1px solid rgba(255,255,255,0.05)';
        card.style.padding = '10px';
        card.style.borderRadius = '6px';
        card.style.marginBottom = '8px';
        
        const d = new Date(log.started_at);
        const dateFmt = `${d.toLocaleDateString('tr-TR')} ${d.toLocaleTimeString('tr-TR')}`;
        
        let statusColor = '#2ecc71';
        if (log.status === 'error') statusColor = 'var(--danger)';
        if (log.status === 'partial') statusColor = '#f1c40f';
        
        card.innerHTML = `
            <div class="sync-log-card-header" style="display: flex; justify-content: space-between; margin-bottom: 6px; font-size: 0.85rem;">
                <span style="color: var(--text-muted);">${dateFmt} (${log.source.toUpperCase()})</span>
                <strong style="color: ${statusColor}; text-transform: uppercase;">${log.status}</strong>
            </div>
            <div style="font-size: 0.9rem; color: var(--text-main); line-height: 1.4;">${log.summary || 'Açıklama yok.'}</div>
            ${log.error_detail ? `<div style="font-size: 0.75rem; color: var(--danger); margin-top: 6px; font-family: monospace; white-space: pre-wrap; background: rgba(242,54,69,0.05); padding: 6px; border-radius: 4px;">${log.error_detail}</div>` : ''}
        `;
        container.appendChild(card);
    });
}


async function loadSyncStatus() {
    const data = await fetchAPI('/sync/status');
    if (!data) return;
    
    const timeEl = document.getElementById('syncLastTime');
    if (data.last_run) {
        const d = new Date(data.last_run.completed_at);
        timeEl.textContent = `${d.toLocaleDateString('tr-TR')} ${d.toLocaleTimeString('tr-TR')} (${data.last_run.status.toUpperCase()})`;
        timeEl.style.color = data.last_run.status === 'success' ? '#2ecc71' : '#f1c40f';
    } else {
        timeEl.textContent = "Hiç senkronize edilmedi.";
        timeEl.style.color = 'var(--text-muted)';
    }
    
    document.getElementById('syncImapHost').value = data.config.imap_host || '';
    document.getElementById('syncImapPort').value = data.config.imap_port || 993;
    document.getElementById('syncImapUsername').value = data.config.imap_username || '';
    document.getElementById('syncImapPassword').value = data.config.imap_password || '';
    document.getElementById('syncInterval').value = data.config.email_sync_interval_minutes || 60;
    document.getElementById('syncAutoApply').checked = data.config.auto_apply_trades || false;
}

async function loadPendingTrades() {
    const trades = await fetchAPI('/sync/pending');
    if (!trades) return;
    
    const countEl = document.getElementById('pendingCount');
    countEl.textContent = trades.length;
    
    const noTradesEl = document.getElementById('noPendingTrades');
    const tableEl = document.getElementById('pendingTradesTable');
    const tbody = document.getElementById('pendingTradesBody');
    
    tbody.innerHTML = '';
    
    if (trades.length === 0) {
        noTradesEl.style.display = 'block';
        tableEl.style.display = 'none';
        return;
    }
    
    noTradesEl.style.display = 'none';
    tableEl.style.display = 'table';
    
    trades.forEach(t => {
        const tr = document.createElement('tr');
        const d = new Date(t.date);
        const dateFmt = d.toLocaleDateString('tr-TR');
        const qtyFmt = parseFloat(t.quantity).toLocaleString('tr-TR', { minimumFractionDigits: 4 });
        const priceFmt = parseFloat(t.price).toLocaleString('tr-TR', { minimumFractionDigits: 6 }) + ' ₺';
        const totalFmt = (parseFloat(t.quantity) * parseFloat(t.price)).toLocaleString('tr-TR', { minimumFractionDigits: 2 }) + ' ₺';
        
        tr.innerHTML = `
            <td>${dateFmt}</td>
            <td><span class="badge badge-${t.action.toLowerCase()}">${t.action === 'BUY' ? 'Alış' : 'Satış'}</span></td>
            <td><strong>${t.asset_code}</strong></td>
            <td>${qtyFmt}</td>
            <td>${priceFmt}</td>
            <td>${totalFmt}</td>
            <td>
                <div style="display: flex; gap: 6px;">
                    <button class="btn btn-primary btn-sm" onclick="approvePending('${t.id}')">Onayla</button>
                    <button class="btn btn-danger btn-sm" onclick="rejectPending('${t.id}')">Yoksay</button>
                </div>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

async function triggerSync() {
    const btn = document.getElementById('btnRunSync');
    const originalText = btn.innerHTML;
    btn.innerHTML = '🔄 Senkronize ediliyor...';
    btn.disabled = true;
    
    try {
        const result = await fetchAPI('/sync/email', { method: 'POST' });
        if (result) {
            alert(`Senkronizasyon tamamlandı!\nDurum: ${result.status.toUpperCase()}\nÖzet: ${result.report ? result.report.unmatched_trades.length : 0} bekleyen işlem bulundu.`);
            loadSyncStatus();
            loadPendingTrades();
            loadSyncHistory();
            refreshAll();
        } else {
            alert('Senkronizasyon başarısız oldu. Lütfen bağlantı ayarlarınızı kontrol edin.');
        }
    } catch (e) {
        console.error(e);
        alert('Hata oluştu.');
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}

async function approvePending(id) {
    if (!confirm('Bu işlemi portföyünüze kaydetmek istediğinize emin misiniz?')) return;
    try {
        const res = await fetchAPI(`/sync/pending/${id}/approve`, { method: 'POST' });
        if (res && res.status === 'success') {
            loadPendingTrades();
            refreshAll();
        } else {
            alert('İşlem onaylanamadı.');
        }
    } catch (e) {
        console.error(e);
    }
}

async function rejectPending(id) {
    if (!confirm('Bu işlemi yoksaymak/reddetmek istediğinize emin misiniz?')) return;
    try {
        const res = await fetchAPI(`/sync/pending/${id}/reject`, { method: 'POST' });
        if (res && res.status === 'success') {
            loadPendingTrades();
        } else {
            alert('İşlem reddedilemedi.');
        }
    } catch (e) {
        console.error(e);
    }
}

async function saveSyncSettings(event) {
    event.preventDefault();
    const msgEl = document.getElementById('syncSettingsMessage');
    msgEl.style.display = 'none';
    
    const payload = {
        imap_host: document.getElementById('syncImapHost').value,
        imap_port: parseInt(document.getElementById('syncImapPort').value),
        imap_username: document.getElementById('syncImapUsername').value,
        imap_password: document.getElementById('syncImapPassword').value,
        auto_apply_trades: document.getElementById('syncAutoApply').checked,
        email_sync_interval_minutes: parseInt(document.getElementById('syncInterval').value)
    };
    
    try {
        const res = await fetchAPI('/sync/config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
        });
        
        if (res && res.status === 'success') {
            msgEl.textContent = 'Bağlantı ayarları başarıyla kaydedildi.';
            msgEl.style.color = '#2ecc71';
            msgEl.style.background = 'rgba(46, 204, 113, 0.1)';
            msgEl.style.border = '1px solid #2ecc71';
            msgEl.style.display = 'block';
            loadSyncStatus();
        } else {
            msgEl.textContent = 'Ayarlar kaydedilemedi.';
            msgEl.style.color = 'var(--danger)';
            msgEl.style.background = 'rgba(242, 54, 69, 0.1)';
            msgEl.style.border = '1px solid var(--danger)';
            msgEl.style.display = 'block';
        }
    } catch (e) {
        console.error(e);
        msgEl.textContent = 'Bağlantı hatası.';
        msgEl.style.display = 'block';
    }
}



document.addEventListener('DOMContentLoaded', () => {
    refreshAll();
    setInterval(refreshAll, REFRESH_INTERVAL);
});
