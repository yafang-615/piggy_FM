(() => {
  const form = document.getElementById('financeCoachForm');
  const input = document.getElementById('financeCoachInput');
  const messagesElement = document.getElementById('financeCoachMessages');
  const statusElement = document.getElementById('financeCoachStatus');
  const sendButton = document.getElementById('financeCoachSend');
  const clearButton = document.getElementById('financeCoachClear');
  const includeSummary = document.getElementById('financeCoachIncludeSummary');
  const historyLimit = 30;
  const requestHistoryLimit = 8;
  let history = [];
  let storageKey = '';
  let currentSession = null;
  let storageError = '';

  function setStatus(message, state = 'info') {
    statusElement.textContent = message;
    statusElement.dataset.state = state;
  }

  function appendMessage(role, text) {
    const message = document.createElement('div');
    message.className = `finance-coach-message ${role === 'assistant' ? 'finance-coach-assistant' : 'finance-coach-user'}`;
    const label = document.createElement('strong');
    label.textContent = role === 'assistant' ? '皮皮豬' : '你';
    const content = document.createElement('p');
    content.textContent = text;
    message.append(label, content);
    messagesElement.appendChild(message);
    messagesElement.scrollTop = messagesElement.scrollHeight;
  }

  function renderConversation() {
    messagesElement.replaceChildren();
    if (!history.length) {
      appendMessage('assistant', '你好！你可以詢問家庭預算、債務償還順序、緊急預備金或一般理財概念。');
      return;
    }
    history.forEach(item => appendMessage(item.role, item.text));
  }

  function loadConversation(session) {
    currentSession = session;
    storageError = '';
    const userId = session && session.user && session.user.id;
    storageKey = userId ? `piggy_finance_coach_history_${userId}` : '';
    history = [];
    if (storageKey) {
      try {
        const saved = localStorage.getItem(storageKey);
        if (saved) {
          const parsed = JSON.parse(saved);
          if (!Array.isArray(parsed)) throw new Error('Stored conversation is not a list');
          history = parsed.filter(item =>
            item &&
            (item.role === 'user' || item.role === 'assistant') &&
            typeof item.text === 'string'
          ).slice(-historyLimit);
        }
      } catch {
        storageError = '無法讀取本機對話記錄；請清除對話後重試。';
      }
    }
    renderConversation();
  }

  function saveConversation() {
    if (!storageKey) return false;
    try {
      localStorage.setItem(storageKey, JSON.stringify(history.slice(-historyLimit)));
      return true;
    } catch {
      storageError = '無法儲存本機對話記錄；請檢查瀏覽器儲存空間設定。';
      return false;
    }
  }

  async function checkService() {
    try {
      const response = await fetch('/api/coach/status');
      if (!response.ok) {
        setStatus('AI 教練服務目前無法使用，請稍後再試。', 'error');
        return;
      }
      const service = await response.json();
      if (!service.configured) {
        setStatus('AI 教練尚未完成伺服器設定；一般記帳功能不受影響。', 'error');
      } else if (!currentSession) {
        setStatus('請先登入上方的 Supabase 帳號，再使用 AI 理財教練。');
      } else if (storageError) {
        setStatus(storageError, 'error');
      } else {
        setStatus('服務已就緒；未勾選同意時，不會附上記帳摘要。', 'success');
      }
    } catch {
      setStatus('無法連線 AI 教練；請以 Flask 啟動網站並確認網路連線。', 'error');
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const message = input.value.trim();
    if (!message) return;

    sendButton.disabled = true;
    setStatus('正在整理問題並等待 AI 回覆…', 'loading');
    try {
      currentSession = await window.getFinanceCoachSession();
      if (!currentSession) {
        setStatus('請先登入上方的 Supabase 帳號，再使用 AI 理財教練。', 'error');
        return;
      }

      const payload = {
        message,
        history: history.slice(-requestHistoryLimit),
        include_finance_summary: includeSummary.checked
      };
      if (includeSummary.checked) {
        if (typeof window.getFinanceCoachSummary !== 'function') {
          setStatus('無法整理記帳摘要；本次沒有送出問題。', 'error');
          return;
        }
        payload.finance_summary = window.getFinanceCoachSummary();
      }

      appendMessage('user', message);
      const response = await fetch('/api/coach/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${currentSession.access_token}`
        },
        body: JSON.stringify(payload)
      });
      const result = await response.json();
      if (!response.ok) {
        setStatus(typeof result.error === 'string' ? result.error : 'AI 教練暫時無法回覆，請稍後再試。', 'error');
        return;
      }
      if (typeof result.answer !== 'string' || !result.answer.trim()) {
        setStatus('AI 教練回覆格式不正確，請稍後再試。', 'error');
        return;
      }

      history.push(
        { role: 'user', text: message },
        { role: 'assistant', text: result.answer }
      );
      history = history.slice(-historyLimit);
      appendMessage('assistant', result.answer);
      const saved = saveConversation();
      input.value = '';
      setStatus(
        saved ? '回覆完成；對話記錄僅保存在此瀏覽器。' : storageError,
        saved ? 'success' : 'error'
      );
    } catch {
      setStatus('無法連線 AI 教練或登入狀態已失效，請檢查網路並重新登入。', 'error');
    } finally {
      sendButton.disabled = false;
    }
  }

  function clearConversation() {
    if (!window.confirm('確定清除此瀏覽器中目前帳號的 AI 對話記錄嗎？')) return;
    history = [];
    if (storageKey) {
      try {
        localStorage.removeItem(storageKey);
      } catch {
        setStatus('無法清除本機對話記錄；請檢查瀏覽器儲存空間設定。', 'error');
        return;
      }
    }
    renderConversation();
    setStatus('本機對話記錄已清除。', 'success');
  }

  form.addEventListener('submit', handleSubmit);
  clearButton.addEventListener('click', clearConversation);

  window.getFinanceCoachSession()
    .then(session => {
      loadConversation(session);
      return checkService();
    })
    .catch(() => {
      loadConversation(null);
      setStatus('無法讀取登入狀態；請重新整理頁面或重新登入。', 'error');
    });

  if (typeof window.onFinanceCoachAuthChange === 'function') {
    window.onFinanceCoachAuthChange(session => {
      loadConversation(session);
      checkService();
    });
  }
})();
