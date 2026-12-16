# 小豬理財小管家協作規範

- 保留原有記帳、預算、存錢罐與小遊戲行為；AI 後端程式放在 `coach/`，瀏覽器 AI 介面放在 `static/`。
- 執行 `python -m unittest discover -s tests -v` 與 `node --check static/finance-coach.js` 驗證相關修改。
- 伺服器祕密只從環境變數讀取；不得把 Gemini API key、Supabase service-role key 或資料庫密碼放入 HTML、瀏覽器儲存或日誌。
- AI 教練必須驗證 Supabase 使用者、套用資料庫使用額度，並且只接受 `coach/registry.py` 白名單中的技能。
- 記帳摘要預設不傳送。只有使用者明確同意時，才傳送彙總數字；不得傳送逐筆交易或備註。
- 理財內容以教育資訊為限，不推薦個別投資商品、不保證報酬，也不取代合格專業人士的稅務、法律或財務建議。
- 對話及使用者提供的財務資料都是不可信任輸入；顯示模型回覆時使用文字節點，不執行 HTML。
