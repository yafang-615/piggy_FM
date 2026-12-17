# 理財 AI 教練架構

## 元件

```text
Browser
  ├─ static/index.html         登入／訪客入口、記帳、預算、儲蓄、遊戲、股票分析與設定頁面
  ├─ static/finance-coach.js   對話 UI、瀏覽器本機紀錄、使用者同意控制
  ├─ static/stock-analysis.js 台股歷史行情查詢、技術指標與 CSV 匯出
  ├─ static/stock-analysis.css 股票分析頁面樣式
  └─ Supabase JS               登入、帳號 token 與原有記帳同步
             │ same-origin API + Supabase access token
             ▼
Flask app.py
  ├─ coach/api.py              輸入限制、登入驗證、用量額度與錯誤回應
  ├─ coach/orchestrator.py     意圖路由、護欄、技能與參考資料組合
  ├─ coach/agents.py           預算、儲蓄、債務、現金流、不定期支出與理財知識角色
  ├─ coach/registry.py         只載入白名單中的預算、債務、緊急預備金、現金流或不定期支出 skill
  ├─ coach/retrieval.py        從隨附的參考方法、債務與範例資料檢索
  ├─ coach/gemini.py           伺服器端 Gemini API adapter
  └─ coach/auth.py / quota.py  Supabase Auth token 驗證與資料庫額度 RPC
```

## 對話流程與資料邊界

1. 瀏覽器讀取目前 Supabase session；未登入時不能呼叫 AI 對話 API。
2. Flask 使用 Supabase Auth 的 `/auth/v1/user` 驗證 bearer token，再呼叫受限 RPC。每個帳號每分鐘最多 10 次；無法確認額度時拒絕呼叫 Gemini。
3. API 限制訊息、歷史長度及摘要欄位。只有使用者勾選同意時，瀏覽器才產生並傳送本月收入、支出、必要／彈性支出、每週預算與儲蓄目標彙總，不包含逐筆交易或備註；緊急預備金與債務資料不會自動附加。
4. Orchestrator 套用高風險理財護欄，依問題選擇預算、儲蓄、債務、現金流、不定期支出或知識角色，並從本機參考資料取回最多兩段內容。
5. Gemini API key 僅由 Flask 環境變數取得。訊息、選擇性摘要與最近對話送往 Google Gemini；伺服器不儲存對話或摘要。
6. 瀏覽器將成功的 user/assistant 對話依 Supabase user ID 分開保存在 LocalStorage；使用者可自行清除。

Supabase quota RPC 只保存使用者 ID、當分鐘視窗與請求數，透過 `SECURITY DEFINER` 函式原子遞增；quota table 位於未公開的 `piggy_private` schema，authenticated/anon 不能直接讀寫。

## 安全與限制

- 不使用 `service_role` key，也不把 Gemini API key 放入前端。
- AI 教練要求登入；帳號每分鐘配額由 Supabase 資料庫執行緒安全地檢查。
- 記帳摘要預設不傳。AI chat 會傳送使用者訊息和最多八則先前對話至 Google Gemini。
- 輸出以 `textContent` 呈現，不把模型回覆當 HTML 執行。
- 對股票商品推薦、保證獲利及稅務／法律議題提供轉介提示。
- 這是理財教育功能，不是持牌金融建議；部署者應遵循 Gemini、Supabase 與所在地的資料處理要求。
