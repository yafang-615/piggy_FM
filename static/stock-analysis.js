const analysisConfigs = [
  {
    prefix: 'stock',
    route: '#stocks',
    kind: '股票',
    fallbackName: '台股',
    names: {
      '2330': '台積電',
      '2454': '聯發科',
      '2317': '鴻海',
      '0050': '元大台灣50',
      '2881': '富邦金'
    }
  },
  {
    prefix: 'etf',
    route: '#etfs',
    kind: 'ETF',
    fallbackName: 'ETF',
    names: {
      '0050': '元大台灣50',
      '0056': '元大高股息',
      '006208': '富邦台50',
      '00878': '國泰永續高股息',
      '00919': '群益台灣精選高息'
    }
  }
];

analysisConfigs.forEach(initializeAnalysis);

function initializeAnalysis(config) {
  const getElement = suffix => document.getElementById(`${config.prefix}${suffix}`);
  const form = getElement('AnalysisForm');
  const tickerSelect = getElement('TickerSelect');
  const customTickerField = getElement('CustomTickerField');
  const customTickerInput = getElement('CustomTicker');
  const daysSelect = getElement('DaysSelect');
  const refreshButton = getElement('RefreshButton');
  const exportButton = getElement('ExportButton');
  const autoRefreshToggle = getElement('AutoRefresh');
  const statusElement = getElement('Status');
  const tableBody = getElement('TableBody');
  const chartElements = [
    getElement('CandlestickChart'),
    getElement('VolumeChart'),
    getElement('RsiChart')
  ];

  if (!form || !tickerSelect || !statusElement || !tableBody) return;

  const marketNames = config.names;
  const charts = [];
  let marketData = [];
  let activeTicker = '';
  let requestInProgress = false;
  let hasLoaded = false;
  let autoRefreshTimer = null;

  function setStatus(message, state = 'info') {
    statusElement.textContent = message;
    statusElement.dataset.state = state;
  }

  function formatNumber(value, digits = 2) {
    return Number(value).toLocaleString('zh-TW', {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits
    });
  }

  function getTicker() {
    if (tickerSelect.value !== 'CUSTOM') return tickerSelect.value;
    return customTickerInput.value.trim();
  }

  function localDateString(date) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  }

  async function fetchMarketData(ticker, targetDays) {
    const calendarDays = Math.ceil(targetDays * 1.6) + 45;
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - calendarDays);

    const query = new URLSearchParams({
      dataset: 'TaiwanStockPrice',
      data_id: ticker,
      start_date: localDateString(startDate)
    });
    const response = await fetch(`https://api.finmindtrade.com/api/v4/data?${query}`, {
      headers: { Accept: 'application/json' },
      cache: 'no-store'
    });
    if (!response.ok) {
      throw new Error(`行情來源暫時無法回應（HTTP ${response.status}）。`);
    }

    const payload = await response.json();
    if (payload.msg !== 'success' || !Array.isArray(payload.data) || !payload.data.length) {
      throw new Error('查無此代號的歷史行情，或行情來源目前無法提供資料。');
    }

    const rows = payload.data.map(item => ({
      date: item.date,
      open: Number(item.open),
      high: Number(item.max),
      low: Number(item.min),
      close: Number(item.close),
      volume: Math.round(Number(item.Trading_Volume) / 1000)
    })).filter(row =>
      typeof row.date === 'string' &&
      [row.open, row.high, row.low, row.close, row.volume].every(Number.isFinite) &&
      row.open > 0 &&
      row.high > 0 &&
      row.low > 0 &&
      row.close > 0 &&
      row.volume >= 0
    ).sort((left, right) => left.date.localeCompare(right.date));

    if (rows.length < 15) {
      throw new Error('可用交易日不足，無法計算所需技術指標。');
    }
    return calculateIndicators(rows).slice(-targetDays);
  }

  function calculateIndicators(rows) {
    return rows.map((row, index) => {
      const previousClose = index > 0 ? rows[index - 1].close : row.close;
      const result = {
        ...row,
        changePct: index > 0 ? ((row.close - previousClose) / previousClose) * 100 : 0,
        ma5: null,
        ma20: null,
        rsi: null
      };

      if (index >= 4) {
        const recent = rows.slice(index - 4, index + 1);
        result.ma5 = recent.reduce((sum, item) => sum + item.close, 0) / 5;
      }
      if (index >= 19) {
        const recent = rows.slice(index - 19, index + 1);
        result.ma20 = recent.reduce((sum, item) => sum + item.close, 0) / 20;
      }
      if (index >= 14) {
        let gains = 0;
        let losses = 0;
        for (let offset = 0; offset < 14; offset += 1) {
          const change = rows[index - offset].close - rows[index - offset - 1].close;
          if (change > 0) gains += change;
          else losses -= change;
        }
        const averageGain = gains / 14;
        const averageLoss = losses / 14;
        result.rsi = averageLoss === 0
          ? 100
          : 100 - (100 / (1 + averageGain / averageLoss));
      }
      return result;
    });
  }

  function renderSummary(data) {
    const latest = data[data.length - 1];
    const high = Math.max(...data.map(row => row.high));
    const low = Math.min(...data.map(row => row.low));
    const averageVolume = data.slice(-20).reduce((sum, row) => sum + row.volume, 0) /
      Math.min(20, data.length);

    getElement('LatestClose').textContent = `NT$ ${formatNumber(latest.close)}`;
    getElement('LatestDate').textContent = latest.date;
    const dailyChange = getElement('DailyChange');
    dailyChange.textContent = `${latest.changePct > 0 ? '+' : ''}${formatNumber(latest.changePct)}%`;
    dailyChange.dataset.change = latest.changePct > 0 ? 'up' : latest.changePct < 0 ? 'down' : '';
    getElement('Range').textContent =
      `${formatNumber(high)} / ${formatNumber(low)}`;
    getElement('MovingAverages').textContent =
      `${latest.ma5 === null ? '—' : formatNumber(latest.ma5)} / ${latest.ma20 === null ? '—' : formatNumber(latest.ma20)}`;
    getElement('Rsi').textContent =
      latest.rsi === null ? '—' : formatNumber(latest.rsi, 1);
    getElement('Volume').textContent =
      `${latest.volume.toLocaleString('zh-TW')} / ${Math.round(averageVolume).toLocaleString('zh-TW')}`;
  }

  function appendCell(row, value, className = '') {
    const cell = document.createElement('td');
    cell.textContent = value;
    if (className) cell.className = className;
    row.appendChild(cell);
  }

  function renderTable(data) {
    tableBody.replaceChildren();
    [...data].reverse().slice(0, 10).forEach(item => {
      const row = document.createElement('tr');
      const changeClass = item.changePct > 0 ? 'stock-up' : item.changePct < 0 ? 'stock-down' : '';
      appendCell(row, item.date);
      appendCell(row, formatNumber(item.open));
      appendCell(row, formatNumber(item.high));
      appendCell(row, formatNumber(item.low));
      appendCell(row, formatNumber(item.close));
      appendCell(row, `${item.changePct > 0 ? '+' : ''}${formatNumber(item.changePct)}%`, changeClass);
      appendCell(row, item.ma5 === null ? '—' : formatNumber(item.ma5));
      appendCell(row, item.ma20 === null ? '—' : formatNumber(item.ma20));
      appendCell(row, item.rsi === null ? '—' : formatNumber(item.rsi, 1));
      appendCell(row, item.volume.toLocaleString('zh-TW'));
      tableBody.appendChild(row);
    });
    if (!data.length) {
      const row = document.createElement('tr');
      const cell = document.createElement('td');
      cell.className = 'stock-empty-cell';
      cell.colSpan = 10;
      cell.textContent = '尚無行情資料。';
      row.appendChild(cell);
      tableBody.appendChild(row);
    }
  }

  function chartDate(date) {
    return new Date(`${date}T00:00:00`).getTime();
  }

  async function renderCharts(data) {
    if (!window.ApexCharts) {
      throw new Error('圖表元件載入失敗；請確認網路連線後重試。');
    }
    charts.splice(0).forEach(chart => chart.destroy());

    const dates = data.map(row => chartDate(row.date));
    const sharedChartOptions = {
      chart: {
        background: 'transparent',
        foreColor: '#8C6239',
        fontFamily: "'Noto Sans TC', 'Microsoft JhengHei', sans-serif",
        toolbar: { show: true, tools: { download: false } },
        animations: { enabled: false }
      },
      grid: { borderColor: '#E6D5C3', strokeDashArray: 4 },
      xaxis: {
        type: 'datetime',
        labels: { datetimeUTC: false, style: { colors: '#8C6239' } },
        axisBorder: { color: '#E6D5C3' },
        axisTicks: { color: '#E6D5C3' }
      },
      tooltip: { theme: 'light', x: { format: 'yyyy-MM-dd' } },
      noData: { text: '查詢行情後顯示圖表' }
    };

    const candleChart = new ApexCharts(chartElements[0], {
      ...sharedChartOptions,
      series: [
        {
          name: 'K 線',
          type: 'candlestick',
          data: data.map(row => ({
            x: chartDate(row.date),
            y: [row.open, row.high, row.low, row.close]
          }))
        },
        { name: 'MA5', type: 'line', data: data.map(row => ({ x: chartDate(row.date), y: row.ma5 })) },
        { name: 'MA20', type: 'line', data: data.map(row => ({ x: chartDate(row.date), y: row.ma20 })) }
      ],
      chart: { ...sharedChartOptions.chart, type: 'line', height: 350, toolbar: { show: true, tools: { download: false } } },
      colors: ['#D96B52', '#E09F5A', '#6B9E78'],
      stroke: { width: [1, 2, 2], curve: 'straight' },
      plotOptions: {
        candlestick: {
          colors: { upward: '#D96B52', downward: '#6B9E78' },
          wick: { useFillColor: true }
        }
      },
      yaxis: { tooltip: { enabled: true }, labels: { formatter: value => formatNumber(value, 1) } },
      legend: { show: true, position: 'top' }
    });
    const volumeChart = new ApexCharts(chartElements[1], {
      ...sharedChartOptions,
      series: [{
        name: '成交量（張）',
        data: data.map(row => ({
          x: chartDate(row.date),
          y: row.volume,
          fillColor: row.close >= row.open ? '#D96B52' : '#6B9E78'
        }))
      }],
      chart: { ...sharedChartOptions.chart, type: 'bar', height: 190, toolbar: { show: false } },
      plotOptions: { bar: { columnWidth: '65%' } },
      dataLabels: { enabled: false },
      yaxis: { labels: { formatter: value => Math.round(value).toLocaleString('zh-TW') } }
    });
    const rsiChart = new ApexCharts(chartElements[2], {
      ...sharedChartOptions,
      series: [{ name: 'RSI(14)', data: data.map(row => ({ x: chartDate(row.date), y: row.rsi })) }],
      chart: { ...sharedChartOptions.chart, type: 'line', height: 210, toolbar: { show: false } },
      colors: ['#8C6239'],
      stroke: { width: 2, curve: 'straight' },
      annotations: {
        yaxis: [
          { y: 70, borderColor: '#D96B52', strokeDashArray: 4, label: { text: '70', style: { color: '#fff', background: '#D96B52' } } },
          { y: 30, borderColor: '#6B9E78', strokeDashArray: 4, label: { text: '30', style: { color: '#fff', background: '#6B9E78' } } }
        ]
      },
      yaxis: { min: 0, max: 100, tickAmount: 4 }
    });

    charts.push(candleChart, volumeChart, rsiChart);
    await Promise.all(charts.map(chart => chart.render()));
  }

  function clearMarketData() {
    marketData = [];
    activeTicker = '';
    exportButton.disabled = true;
    renderTable([]);
    charts.splice(0).forEach(chart => chart.destroy());
    getElement('LatestClose').textContent = '—';
    getElement('LatestDate').textContent = '等待查詢';
    getElement('DailyChange').textContent = '—';
    getElement('DailyChange').dataset.change = '';
    getElement('Range').textContent = '—';
    getElement('MovingAverages').textContent = '—';
    getElement('Rsi').textContent = '—';
    getElement('Volume').textContent = '—';
  }

  async function loadMarketData(silent = false) {
    if (requestInProgress) return;
    const ticker = getTicker();
    if (!/^\d{4,6}$/.test(ticker)) {
      customTickerInput.setCustomValidity(`請輸入 4–6 位數字的${config.kind}代號。`);
      customTickerInput.reportValidity();
      return;
    }
    customTickerInput.setCustomValidity('');

    requestInProgress = true;
    refreshButton.disabled = true;
    setStatus(`正在查詢 ${ticker} 的歷史行情…`, 'loading');
    try {
      const data = await fetchMarketData(ticker, Number(daysSelect.value));
      marketData = data;
      activeTicker = ticker;
      renderSummary(data);
      renderTable(data);
      exportButton.disabled = false;

      let chartError = '';
      try {
        await renderCharts(data);
      } catch {
        chartError = '圖表元件載入失敗；行情明細仍可查看或匯出。';
      }

      const latest = data[data.length - 1];
      const name = marketNames[ticker] || `${config.fallbackName} ${ticker}`;
      const message = `${name}歷史資料已載入：${data[0].date} 至 ${latest.date}。資料來源：FinMind；非即時行情。`;
      setStatus(chartError ? `${chartError} ${message}` : message, chartError ? 'error' : 'success');
    } catch (error) {
      clearMarketData();
      setStatus(
        `${error instanceof Error ? error.message : '查詢失敗。'} 請確認代號、網路連線或稍後重試；本頁不會以模擬資料代替行情。`,
        'error'
      );
    } finally {
      requestInProgress = false;
      refreshButton.disabled = false;
      hasLoaded = true;
      if (!silent) refreshButton.focus({ preventScroll: true });
    }
  }

  function exportCsv() {
    if (!marketData.length || !activeTicker) return;
    const headers = [
      'Date,Open,High,Low,Close,ChangePct,MA5,MA20,RSI14,Volume_Lots'
    ];
    const rows = marketData.map(row => [
      row.date,
      row.open,
      row.high,
      row.low,
      row.close,
      row.changePct.toFixed(2),
      row.ma5 === null ? '' : row.ma5.toFixed(2),
      row.ma20 === null ? '' : row.ma20.toFixed(2),
      row.rsi === null ? '' : row.rsi.toFixed(2),
      row.volume
    ].join(','));
    const blob = new Blob([`\uFEFF${[...headers, ...rows].join('\n')}`], {
      type: 'text/csv;charset=utf-8;'
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${activeTicker}_${config.prefix}_analysis.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }

  function updateCustomTickerVisibility() {
    const isCustom = tickerSelect.value === 'CUSTOM';
    customTickerField.hidden = !isCustom;
    customTickerInput.required = isCustom;
    if (isCustom) customTickerInput.focus();
  }

  function initializeEtfComparison() {
    const compareForm = getElement('CompareForm');
    const compareTickerSelects = [
      getElement('CompareTicker1'),
      getElement('CompareTicker2'),
      getElement('CompareTicker3')
    ];
    const compareCustomFields = [
      getElement('CompareCustomTicker1Field'),
      getElement('CompareCustomTicker2Field'),
      getElement('CompareCustomTicker3Field')
    ];
    const compareCustomInputs = [
      getElement('CompareCustomTicker1'),
      getElement('CompareCustomTicker2'),
      getElement('CompareCustomTicker3')
    ];
    const compareDaysSelect = getElement('CompareDaysSelect');
    const compareButton = getElement('CompareButton');
    const compareStatus = getElement('CompareStatus');
    const compareChartElement = getElement('CompareChart');
    const compareSummaryBody = getElement('CompareSummaryBody');
    if (
      !compareForm ||
      compareTickerSelects.some(select => !select) ||
      compareCustomFields.some(field => !field) ||
      compareCustomInputs.some(input => !input) ||
      !compareDaysSelect ||
      !compareButton ||
      !compareStatus ||
      !compareChartElement ||
      !compareSummaryBody
    ) return;

    let compareChart = null;
    function clearComparison() {
      if (compareChart) compareChart.destroy();
      compareChart = null;
      compareChartElement.replaceChildren();
      compareSummaryBody.replaceChildren();
      const row = document.createElement('tr');
      const cell = document.createElement('td');
      cell.className = 'stock-empty-cell';
      cell.colSpan = 4;
      cell.textContent = '比較結果會顯示在這裡。';
      row.appendChild(cell);
      compareSummaryBody.appendChild(row);
    }

    function setCompareStatus(message, state) {
      compareStatus.textContent = message;
      compareStatus.dataset.state = state;
    }

    function updateCompareCustomVisibility() {
      compareTickerSelects.forEach((select, index) => {
        compareCustomFields[index].hidden = select.value !== 'CUSTOM';
        compareCustomInputs[index].setCustomValidity('');
      });
    }

    function calculateComparison(ticker, prices, dates) {
      const firstPrice = prices[0];
      const indexedPrices = prices.map(price => (price / firstPrice) * 100);
      const dailyReturns = prices.slice(1).map((price, index) =>
        (price / prices[index]) - 1
      );
      const averageDailyReturn = dailyReturns.reduce((sum, value) => sum + value, 0) /
        dailyReturns.length;
      const variance = dailyReturns.reduce((sum, value) =>
        sum + ((value - averageDailyReturn) ** 2), 0
      ) / dailyReturns.length;
      let peak = indexedPrices[0];
      let maxDrawdown = 0;
      indexedPrices.forEach(value => {
        peak = Math.max(peak, value);
        maxDrawdown = Math.min(maxDrawdown, (value / peak) - 1);
      });

      return {
        ticker,
        name: marketNames[ticker] || '自選 ETF',
        totalReturn: ((prices[prices.length - 1] / firstPrice) - 1) * 100,
        annualizedVolatility: Math.sqrt(variance * 252) * 100,
        maxDrawdown: maxDrawdown * 100,
        indexedPrices: dates.map((date, index) => ({
          x: chartDate(date),
          y: indexedPrices[index]
        }))
      };
    }

    compareForm.addEventListener('submit', async event => {
      event.preventDefault();
      clearComparison();
      const tickers = [];
      for (let index = 0; index < compareTickerSelects.length; index += 1) {
        const select = compareTickerSelects[index];
        if (!select.value) continue;
        if (select.value === 'CUSTOM') {
          const input = compareCustomInputs[index];
          const ticker = input.value.trim();
          if (!/^\d{4,6}$/.test(ticker)) {
            const message = '自選 ETF 代號須為 4–6 位數字。';
            input.setCustomValidity(message);
            input.reportValidity();
            setCompareStatus(message, 'error');
            return;
          }
          input.setCustomValidity('');
          tickers.push(ticker);
        } else {
          tickers.push(select.value);
        }
      }
      if (tickers.length < 2 || new Set(tickers).size !== tickers.length) {
        setCompareStatus('請選擇至少兩檔不同的 ETF；代號不可重複。', 'error');
        return;
      }

      compareButton.disabled = true;
      setCompareStatus('正在取得所選 ETF 的歷史行情…', 'loading');
      try {
        const targetDays = Number(compareDaysSelect.value);
        const fetched = await Promise.all(tickers.map(async ticker => ({
          ticker,
          rows: await fetchMarketData(ticker, targetDays)
        })));
        const pricesByTicker = fetched.map(({ rows }) =>
          new Map(rows.map(row => [row.date, row.close]))
        );
        const commonDates = fetched[0].rows
          .map(row => row.date)
          .filter(date => pricesByTicker.every(prices => prices.has(date)));

        if (commonDates.length < 15) {
          throw new Error('所選 ETF 的共同交易日不足 15 日，無法可靠比較。');
        }

        const comparisons = fetched.map(({ ticker }, index) =>
          calculateComparison(
            ticker,
            commonDates.map(date => pricesByTicker[index].get(date)),
            commonDates
          )
        );
        let chartError = '';
        try {
          if (!window.ApexCharts) {
            throw new Error('圖表元件載入失敗。');
          }
          compareChart = new ApexCharts(compareChartElement, {
            chart: {
              type: 'line',
              height: 340,
              background: 'transparent',
              foreColor: '#8C6239',
              fontFamily: "'Noto Sans TC', 'Microsoft JhengHei', sans-serif",
              toolbar: { show: true, tools: { download: false } },
              animations: { enabled: false }
            },
            series: comparisons.map(item => ({
              name: `${item.ticker} ${item.name}`,
              data: item.indexedPrices
            })),
            colors: ['#D96B52', '#6B9E78', '#8C6239'],
            stroke: { width: 2, curve: 'straight' },
            grid: { borderColor: '#E6D5C3', strokeDashArray: 4 },
            xaxis: {
              type: 'datetime',
              labels: { datetimeUTC: false, style: { colors: '#8C6239' } },
              axisBorder: { color: '#E6D5C3' },
              axisTicks: { color: '#E6D5C3' }
            },
            yaxis: {
              title: { text: '標準化價格（起點 = 100）' },
              labels: { formatter: value => formatNumber(value, 1) }
            },
            tooltip: {
              theme: 'light',
              x: { format: 'yyyy-MM-dd' },
              y: { formatter: value => formatNumber(value) }
            },
            legend: { show: true, position: 'top' }
          });
          await compareChart.render();
        } catch (error) {
          if (compareChart) compareChart.destroy();
          compareChart = null;
          chartError = error instanceof Error ? error.message : '圖表元件載入失敗。';
        }

        compareSummaryBody.replaceChildren();
        comparisons.forEach(item => {
          const row = document.createElement('tr');
          const returnClass = item.totalReturn > 0
            ? 'stock-up'
            : item.totalReturn < 0
              ? 'stock-down'
              : '';
          appendCell(row, `${item.ticker} ${item.name}`);
          appendCell(
            row,
            `${item.totalReturn > 0 ? '+' : ''}${formatNumber(item.totalReturn)}%`,
            returnClass
          );
          appendCell(row, `${formatNumber(item.annualizedVolatility)}%`);
          appendCell(row, `${formatNumber(item.maxDrawdown)}%`);
          compareSummaryBody.appendChild(row);
        });

        const message = `已比較 ${comparisons.length} 檔 ETF，共同區間：${commonDates[0]} 至 ${commonDates[commonDates.length - 1]}。價格報酬不含配息。`;
        setCompareStatus(
          chartError ? `${chartError} 比較數字仍可查看。${message}` : message,
          chartError ? 'error' : 'success'
        );
      } catch (error) {
        clearComparison();
        setCompareStatus(
          `${error instanceof Error ? error.message : '比較失敗。'} 請確認代號、網路連線或稍後重試。`,
          'error'
        );
      } finally {
        compareButton.disabled = false;
      }
    });
    compareTickerSelects.forEach((select, index) => {
      select.addEventListener('change', () => {
        updateCompareCustomVisibility();
        if (select.value === 'CUSTOM') compareCustomInputs[index].focus();
      });
      compareCustomInputs[index].addEventListener('input', () => {
        compareCustomInputs[index].setCustomValidity('');
      });
    });
    updateCompareCustomVisibility();
  }

  function updateAutoRefresh() {
    if (autoRefreshTimer) {
      window.clearInterval(autoRefreshTimer);
      autoRefreshTimer = null;
    }
    if (autoRefreshToggle.checked) {
      autoRefreshTimer = window.setInterval(() => {
        if (!document.hidden && window.location.hash === config.route) loadMarketData(true);
      }, 60000);
    }
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    loadMarketData();
  });
  tickerSelect.addEventListener('change', () => {
    updateCustomTickerVisibility();
    if (tickerSelect.value !== 'CUSTOM') loadMarketData();
  });
  daysSelect.addEventListener('change', () => loadMarketData());
  exportButton.addEventListener('click', exportCsv);
  autoRefreshToggle.addEventListener('change', updateAutoRefresh);
  function loadForCurrentRoute() {
    if (
      !document.body.classList.contains('login-gate-active') &&
      window.location.hash === config.route &&
      !hasLoaded
    ) {
      loadMarketData();
    }
  }
  window.addEventListener('app:access-granted', loadForCurrentRoute);
  window.addEventListener('hashchange', loadForCurrentRoute);

  if (config.prefix === 'etf') initializeEtfComparison();
  updateCustomTickerVisibility();
  loadForCurrentRoute();
}
