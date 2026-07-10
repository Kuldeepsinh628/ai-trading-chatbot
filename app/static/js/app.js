const API = '';
const state = {
  provider: 'yfinance', symbol: 'AAPL', interval: '1d', period: '3mo',
  chart: null, candleSeries: null, btChart: null, btLine: null, ws: null,
};

function $(id) { return document.getElementById(id); }
function fmt(n, d = 2) { return n === null || n === undefined || Number.isNaN(n) ? '--' : Number(n).toFixed(d); }
function fmtPct(n) { return fmt(n, 2) + '%'; }
function setText(id, text) { const el = $(id); if (el) el.textContent = text; }
function setHTML(id, html) { const el = $(id); if (el) el.innerHTML = html; }

async function getJSON(url, opts = {}) {
  const res = await fetch(API + url, opts);
  if (!res.ok) { const txt = await res.text(); throw new Error(txt || 'Network error'); }
  return res.json();
}

function switchTab(tabId) {
  document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
  document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
  $(tabId).classList.remove('hidden');
  document.querySelector(`.tab-btn[data-tab="${tabId}"]`).classList.add('active');
  if (tabId === 'realtime') { loadWatchlist(); if (!state.ws) connectWS(); }
  if (tabId === 'journal') loadJournal();
  if (tabId === 'plan') loadPlan();
  if (tabId === 'alerts') loadAlerts();
  if (tabId === 'scanner') loadScanner();
}

function initChart() {
  if (state.chart) return;
  const el = $('chart');
  state.chart = LightweightCharts.createChart(el, {
    layout: { background: { type: 'solid', color: '#ffffff' }, textColor: '#374151' },
    grid: { vertLines: { color: '#e5e7eb' }, horzLines: { color: '#e5e7eb' } },
    crosshair: { mode: LightweightCharts.CrosshairMode.Normal },
    timeScale: { timeVisible: true, secondsVisible: false },
    rightPriceScale: { borderVisible: true },
  });
  state.candleSeries = state.chart.addCandlestickSeries({
    upColor: '#10b981', downColor: '#ef4444', borderUpColor: '#10b981', borderDownColor: '#ef4444',
    wickUpColor: '#10b981', wickDownColor: '#ef4444',
  });
  window.addEventListener('resize', () => state.chart && state.chart.applyOptions({ width: el.clientWidth, height: el.clientHeight }));
}

async function loadChart() {
  initChart();
  try {
    const res = await getJSON(`/api/quote/${state.provider}/${state.symbol}?interval=${state.interval}&period=${state.period}`);
    const data = res.data.map(d => ({ time: d.time, open: d.open, high: d.high, low: d.low, close: d.close }));
    state.candleSeries.setData(data);
    state.chart.timeScale().fitContent();
  } catch (e) { console.error('chart', e); }
}

async function analyze() {
  state.symbol = $('symbol').value.trim().toUpperCase();
  state.provider = $('provider').value;
  state.interval = $('interval').value;
  state.period = $('period').value;
  if (!state.symbol) return;
  loadChart();
  try {
    const res = await getJSON(`/api/analyze/${state.symbol}?provider=${state.provider}&interval=${state.interval}&period=${state.period}`);
    renderDashboard(res);
  } catch (e) { alert('Analysis failed: ' + e.message); }
}

function scoreColor(score) {
  if (score >= 70) return 'text-emerald-600';
  if (score >= 40) return 'text-yellow-600';
  return 'text-red-600';
}

function renderDashboard(d) {
  setText('last-price', `${state.symbol} $${fmt(d.price)} ${fmt(d.change)} (${fmtPct(d.change_pct)})`);
  const score = d.score;
  setHTML('composite-score', `<span class="${scoreColor(score.composite_score)}">${fmt(score.composite_score, 1)}</span>`);
  setText('recommendation', score.recommendation);
  setHTML('score-breakdown', `
    <div class="flex justify-between"><span>Trend</span><span>${fmt(score.trend_score, 1)}</span></div>
    <div class="flex justify-between"><span>Momentum</span><span>${fmt(score.momentum_score, 1)}</span></div>
    <div class="flex justify-between"><span>Breakout</span><span>${fmt(score.breakout_score, 1)}</span></div>
    <div class="flex justify-between"><span>Growth</span><span>${fmt(score.growth_score, 1)}</span></div>
    <div class="flex justify-between"><span>Risk</span><span>${fmt(score.risk_score, 1)}</span></div>
    <div class="flex justify-between"><span>Sentiment</span><span>${fmt(score.sentiment_score, 1)}</span></div>
  `);
  const ind = d.indicators;
  setHTML('indicators', Object.entries(ind).map(([k, v]) => `<div class="bg-gray-50 p-2 rounded"><span class="text-gray-500">${k.replace(/_/g, ' ')}</span><div class="font-semibold">${fmt(v, 3)}</div></div>`).join(''));
  setHTML('regime', `
    <div class="font-semibold">${d.regime.regime}</div>
    <div class="text-gray-500">${d.regime.description}</div>
    <div class="flex justify-between"><span>Volatility</span><span class="capitalize">${d.regime.volatility_regime}</span></div>
    <div class="flex justify-between"><span>Trend Strength</span><span>${fmt(d.regime.trend_strength)}</span></div>
  `);
  const p = d.patterns;
  setHTML('patterns', `
    <div class="font-semibold">Last candle patterns: ${p.last.join(', ') || 'none'}</div>
    <div class="text-xs text-gray-500">Recent: ${p.recent.join(', ') || 'none'}</div>
    <div class="flex justify-between"><span class="text-emerald-600">Bullish: ${p.bullish_count}</span><span class="text-red-600">Bearish: ${p.bearish_count}</span></div>
  `);
  const a = d.advanced;
  setHTML('advanced', `
    <div><strong>Forecast:</strong> ${a.forecast.direction} to $${fmt(a.forecast.predicted_price)} (conf ${fmt(a.forecast.confidence, 1)}%)</div>
    <div><strong>Anomaly:</strong> ${a.anomaly.last_anomaly ? 'YES' : 'no'} (${fmt(a.anomaly.anomaly_count, 0)} anomalies)</div>
    <div><strong>Adaptive Size:</strong> ${fmt(a.adaptive_size.shares, 2)} shares ($${fmt(a.adaptive_size.position_value)})</div>
    <div><strong>Regime Cluster:</strong> ${a.regime.regime} (cluster ${a.regime.cluster})</div>
  `);
  setHTML('news', d.news.map(n => `
    <div class="flex justify-between items-start p-2 bg-gray-50 rounded">
      <a href="${n.url || '#'}" target="_blank" class="text-blue-600 hover:underline">${n.title}</a>
      <span class="text-xs whitespace-nowrap ${n.sentiment > 0 ? 'text-emerald-600' : n.sentiment < 0 ? 'text-red-600' : 'text-gray-500'}">${n.sentiment > 0 ? '+' : ''}${fmt(n.sentiment, 3)}</span>
    </div>`).join(''));
}

function connectWS() {
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  state.ws = new WebSocket(`${proto}//${window.location.host}/ws`);
  state.ws.onopen = () => { setText('connection-status', 'Connected'); };
  state.ws.onclose = () => { setText('connection-status', 'Offline'); state.ws = null; };
  state.ws.onerror = (e) => { console.error('ws', e); };
  state.ws.onmessage = (msg) => {
    const data = JSON.parse(msg.data);
    wsLog(data.type, data);
    if (data.type === 'price') renderPrice(data);
    if (data.type === 'alert') renderAlert(data);
  };
}

function wsLog(type, data) {
  const el = $('ws-log');
  const line = document.createElement('div');
  line.textContent = `${new Date().toLocaleTimeString()} ${type}: ${data.symbol || data.alert?.symbol || ''}`;
  el.prepend(line);
  if (el.children.length > 50) el.lastChild.remove();
}

function renderPrice(data) {
  const feed = $('rt-feed');
  const line = document.createElement('div');
  const color = (data.change || 0) >= 0 ? 'text-emerald-600' : 'text-red-600';
  line.innerHTML = `<span class="font-bold">${data.symbol}</span> $${fmt(data.price)} <span class="${color}">${fmt(data.change)} (${fmtPct(data.change_pct)})</span>`;
  feed.prepend(line);
  if (feed.children.length > 40) feed.lastChild.remove();
}

function renderAlert(data) {
  const feed = $('rt-feed');
  const line = document.createElement('div');
  line.className = 'text-yellow-700 font-bold';
  line.textContent = `ALERT: ${data.alert.symbol} ${data.alert.condition} $${data.alert.price} triggered at $${fmt(data.price)}`;
  feed.prepend(line);
}

function rtSubscribe() {
  if (!state.ws) connectWS();
  const symbol = $('rt-symbol').value.trim().toUpperCase();
  const provider = $('rt-provider').value;
  if (symbol && state.ws && state.ws.readyState === 1) {
    state.ws.send(JSON.stringify({ action: 'subscribe', symbol, provider }));
  }
}

function rtUnsubscribe() {
  const symbol = $('rt-symbol').value.trim().toUpperCase();
  const provider = $('rt-provider').value;
  if (state.ws && state.ws.readyState === 1) {
    state.ws.send(JSON.stringify({ action: 'unsubscribe', symbol, provider }));
  }
}

async function loadWatchlist() {
  try {
    const res = await getJSON('/api/watchlist');
    setHTML('watchlist', res.symbols.map(s => `
      <div class="flex justify-between p-2 bg-gray-50 rounded">
        <span class="font-semibold">${s}</span>
        <button class="text-red-500 text-sm" onclick="removeWatchlist('${s}')">x</button>
      </div>`).join(''));
  } catch (e) { console.error(e); }
}

async function addToWatchlist() {
  const s = state.symbol;
  if (!s) return;
  await getJSON('/api/watchlist', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ symbols: [s] }) });
  loadWatchlist();
}

async function removeWatchlist(symbol) {
  await getJSON(`/api/watchlist/${symbol}`, { method: 'DELETE' });
  loadWatchlist();
}

async function calculatePosition() {
  const payload = {
    account: Number($('ps-account').value),
    risk_pct: Number($('ps-risk').value),
    entry: Number($('ps-entry').value),
    stop: Number($('ps-stop').value),
    target: Number($('ps-target').value),
    method: $('ps-method').value,
    atr: $('ps-atr').value ? Number($('ps-atr').value) : undefined,
  };
  try {
    const res = await getJSON('/api/position-size', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    setHTML('ps-result', Object.entries(res).filter(([k]) => k !== 'notes').map(([k, v]) => `<div class="flex justify-between"><span class="text-gray-500">${k.replace(/_/g, ' ')}</span><span class="font-semibold">${fmt(v, v % 1 === 0 ? 0 : 2)}</span></div>`).join('') + `<div class="mt-2 text-gray-500 text-xs">${res.notes}</div>`);
  } catch (e) { alert(e.message); }
}

async function calculateRisk() {
  const payload = {
    account: Number($('rc-account').value),
    win_rate: Number($('rc-win').value),
    avg_win: Number($('rc-avg-win').value),
    avg_loss: Number($('rc-avg-loss').value),
    risk_per_trade: Number($('rc-risk').value),
  };
  try {
    const res = await getJSON('/api/risk-check', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    setHTML('rc-result', `
      <div class="flex justify-between"><span>Risk of Ruin</span><span class="font-semibold">${fmt(res.risk_of_ruin_pct)}%</span></div>
      <div class="flex justify-between"><span>Max Drawdown (sim)</span><span class="font-semibold">${fmt(res.max_drawdown_sim)}%</span></div>
      <div class="flex justify-between"><span>Kelly</span><span class="font-semibold">${fmt(res.kelly_pct)}%</span></div>
      <div class="flex justify-between"><span>Optimal F</span><span class="font-semibold">${fmt(res.optimal_f_pct)}%</span></div>
      <div class="flex justify-between"><span>Recommended Risk</span><span class="font-semibold">${fmt(res.recommended_risk_pct)}%</span></div>
    `);
  } catch (e) { alert(e.message); }
}

async function runBacktest() {
  const payload = {
    symbol: $('bt-symbol').value.trim().toUpperCase(),
    provider: $('bt-provider').value,
    strategy: $('bt-strategy').value,
    interval: $('bt-interval').value,
    period: $('bt-period').value,
    initial_cash: Number($('bt-cash').value),
    risk_pct: Number($('bt-risk').value),
    stop_loss_atr: Number($('bt-atr').value),
  };
  try {
    const res = await getJSON('/api/backtest', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    renderBacktest(res);
  } catch (e) { alert(e.message); }
}

function renderBacktest(res) {
  if (!state.btChart) {
    const el = $('bt-chart');
    state.btChart = LightweightCharts.createChart(el, {
      layout: { background: { type: 'solid', color: '#ffffff' }, textColor: '#374151' },
      grid: { vertLines: { color: '#e5e7eb' }, horzLines: { color: '#e5e7eb' } },
      timeScale: { timeVisible: true },
    });
    state.btLine = state.btChart.addLineSeries({ color: '#10b981' });
  }
  const equity = res.equity.map(e => ({ time: Date.parse(e.time) / 1000, value: e.equity }));
  state.btLine.setData(equity);
  state.btChart.timeScale().fitContent();

  const m = res.metrics;
  setHTML('bt-metrics', Object.entries(m).map(([k, v]) => `<div class="flex justify-between"><span class="text-gray-500">${k.replace(/_/g, ' ')}</span><span class="font-semibold">${fmt(v, v % 1 === 0 ? 0 : 2)}</span></div>`).join(''));
  setHTML('bt-trades', res.trades.map(t => `
    <tr><td>${t.entry_time.slice(0, 10)}</td><td>${t.exit_time.slice(0, 10)}</td><td>${t.side}</td>
    <td class="${t.pnl >= 0 ? 'text-emerald-600' : 'text-red-600'}">$${fmt(t.pnl, 2)}</td><td>${fmt(t.return_pct, 2)}%</td></tr>
  `).join(''));
}

async function loadJournal() {
  try {
    const res = await getJSON('/api/journal');
    renderJournal(res);
  } catch (e) { console.error(e); }
}

function renderJournal(res) {
  const s = res.stats;
  setHTML('j-stats', `
    <div class="flex justify-between"><span>Total trades</span><span class="font-semibold">${s.total_trades}</span></div>
    <div class="flex justify-between"><span>Win rate</span><span class="font-semibold">${fmt(s.win_rate)}%</span></div>
    <div class="flex justify-between"><span>Avg R</span><span class="font-semibold">${fmt(s.avg_r, 3)}</span></div>
    <div class="flex justify-between"><span>Net PnL</span><span class="font-semibold">$${fmt(s.net_pnl, 2)}</span></div>
    <div class="flex justify-between"><span>Expectancy</span><span class="font-semibold">${fmt(s.expectancy, 3)}</span></div>
    <div class="flex justify-between"><span>Discipline %</span><span class="font-semibold">${fmt(s.discipline_pct)}%</span></div>
  `);
  setHTML('j-entries', res.entries.map(e => `
    <tr>
      <td>${e.date.slice(0, 10)}</td><td>${e.symbol}</td><td>${e.direction}</td>
      <td>$${fmt(e.pnl, 2)}</td><td>${fmt(e.r_multiple, 2)}</td><td>${e.discipline_check ? '✓' : '✗'}</td>
      <td><button class="text-red-500 text-sm" onclick="deleteJournalEntry('${e.id}')">x</button></td>
    </tr>
  `).join(''));
}

async function addJournalEntry() {
  const payload = {
    symbol: $('j-symbol').value.trim().toUpperCase(),
    direction: $('j-direction').value,
    entry: Number($('j-entry').value) || 0,
    exit: $('j-exit').value ? Number($('j-exit').value) : undefined,
    stop: Number($('j-stop').value) || 0,
    target: Number($('j-target').value) || 0,
    quantity: Number($('j-qty').value) || 0,
    pnl: $('j-pnl').value ? Number($('j-pnl').value) : undefined,
    r_multiple: $('j-r').value ? Number($('j-r').value) : undefined,
    emotional_state: $('j-emotion').value,
    discipline_check: $('j-discipline').checked,
    lessons: $('j-lessons').value,
    setup: $('j-setup').value,
  };
  try {
    await getJSON('/api/journal', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    loadJournal();
  } catch (e) { alert(e.message); }
}

async function deleteJournalEntry(id) {
  await getJSON(`/api/journal/${id}`, { method: 'DELETE' });
  loadJournal();
}

async function loadPlan() {
  try {
    const p = await getJSON('/api/plan');
    $('p-risk').value = p.max_risk_per_trade;
    $('p-heat').value = p.max_portfolio_heat;
    $('p-positions').value = p.max_positions;
    $('p-daily').value = p.daily_loss_limit;
    $('p-weekly').value = p.weekly_loss_limit;
    $('p-goal').value = p.goal;
    $('p-rules').value = p.rules;
    $('p-strategies').value = p.strategies;
  } catch (e) { console.error(e); }
}

async function savePlan() {
  const payload = {
    max_risk_per_trade: Number($('p-risk').value),
    max_portfolio_heat: Number($('p-heat').value),
    max_positions: Number($('p-positions').value),
    daily_loss_limit: Number($('p-daily').value),
    weekly_loss_limit: Number($('p-weekly').value),
    goal: $('p-goal').value,
    rules: $('p-rules').value,
    strategies: $('p-strategies').value,
  };
  try {
    await getJSON('/api/plan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    alert('Plan saved');
  } catch (e) { alert(e.message); }
}

async function loadScanner() {
  const symbols = $('scan-symbols').value;
  const provider = $('scan-provider').value;
  try {
    const res = await getJSON(`/api/scan?symbols=${encodeURIComponent(symbols)}&provider=${provider}`);
    setHTML('scan-results', res.results.map(r => `
      <tr>
        <td class="font-semibold">${r.symbol}</td>
        <td>$${fmt(r.price)}</td>
        <td>${fmt(r.composite_score, 1)}</td>
        <td class="capitalize">${r.regime}</td>
        <td>${r.recommendation}</td>
      </tr>
    `).join(''));
  } catch (e) { alert(e.message); }
}

async function loadAlerts() {
  try {
    const res = await getJSON('/api/alerts');
    setHTML('alert-list', res.alerts.map(a => `
      <div class="flex justify-between p-2 bg-gray-50 rounded">
        <span>${a.symbol} ${a.condition} $${a.price} (${a.provider})</span>
        <button class="text-red-500 text-sm" onclick="deleteAlert('${a.id}')">x</button>
      </div>
    `).join(''));
  } catch (e) { console.error(e); }
}

async function addAlert() {
  const payload = {
    symbol: $('al-symbol').value.trim().toUpperCase(),
    provider: $('al-provider').value,
    condition: $('al-condition').value,
    price: Number($('al-price').value),
  };
  try {
    await getJSON('/api/alerts', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    loadAlerts();
  } catch (e) { alert(e.message); }
}

async function deleteAlert(id) {
  await getJSON(`/api/alerts/${id}`, { method: 'DELETE' });
  loadAlerts();
}

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => switchTab(btn.dataset.tab));
  });
  $('analyze-btn').addEventListener('click', analyze);
  $('add-watchlist-btn').addEventListener('click', addToWatchlist);
  $('rt-subscribe').addEventListener('click', rtSubscribe);
  $('rt-unsubscribe').addEventListener('click', rtUnsubscribe);
  $('ps-calc').addEventListener('click', calculatePosition);
  $('rc-calc').addEventListener('click', calculateRisk);
  $('bt-run').addEventListener('click', runBacktest);
  $('j-add').addEventListener('click', addJournalEntry);
  $('p-save').addEventListener('click', savePlan);
  $('scan-run').addEventListener('click', loadScanner);
  $('al-add').addEventListener('click', addAlert);
  switchTab('dashboard');
  analyze();
});



