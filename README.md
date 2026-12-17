# 小豬理財小管家

以原生 HTML、CSS、JavaScript 製作的成人個人與家庭理財工具，使用 Flask 提供 AI 理財教練 API，並支援瀏覽器本機保存及 Supabase 帳號雲端同步。

## 功能

- 記錄日常收入與支出，並篩選收支紀錄
- 設定每週支出預算上限與查看必要／彈性支出分析
- 使用 50/30/20 原則規劃預算
- 設定個人儲蓄目標、估算緊急預備金並追蹤進度
- 可透過理財規劃 Skill 協助估算年度保費、稅費等已知不定期支出的每月預留額
- 可透過理財規劃 Skill 依發薪日與帳單到期日整理短期家庭現金流
- 使用零基預算模擬分配家庭收入與債務還款
- 使用 AI 理財教練練習家庭現金流、債務償還、儲蓄與一般理財知識
- 使用股票分析頁查看台股歷史 K 線、MA5／MA20、RSI(14) 與成交量；觀察區間含近 30、60、120、250 個交易日，可每 60 秒重新查詢並匯出 CSV
- 使用 ETF 分析頁查看台灣 ETF 歷史 K 線、MA5／MA20、RSI(14)、成交量（觀察區間含近 30、60、120、250 個交易日）；可每 60 秒重新查詢、匯出 CSV，並比較 2–3 檔 ETF（含自選代號）的標準化價格走勢、年化波動度與最大回檔
- ETF 比較的價格報酬不含配息、費用與稅，因此不是總報酬；所有歷史行情與技術指標僅供資訊參考，不構成買賣建議
- 可載入成人理財範例或清空重設瀏覽器資料
- 選用休閒小遊戲：用空白鍵或 ↑ 操作小豬跳躍跑酷、收集金幣並兌換服裝
- 啟動時可登入／建立帳號或先以訪客模式使用；登入後將資料同步到 Supabase，首次登入會匯入此瀏覽器的既有資料
- 訪客模式的收支資料保存在目前瀏覽器；之後可從「設定」登入，雲端同步與 AI 教練需登入

小遊戲的金幣與服裝收藏會隨帳號資料保存，和實際收入、支出完全分開。服裝價格為 10、20、30 枚遊戲幣；手機可使用畫面上的「跳！」按鈕。

網站以首頁總覽及可直接連結的功能頁呈現：首頁 `/`、預算規劃 `/#budget`、記帳明細 `/#ledger`、股票分析 `/#stocks`、ETF 分析 `/#etfs`、AI 教練 `/#coach`、小遊戲 `/#game`、設定 `/#settings`。

## Copilot 理財規劃 Skill

專案包含 [`personal-budget-planner`](./.github/skills/personal-budget-planner/SKILL.md)、[`debt-payoff-planner`](./.github/skills/debt-payoff-planner/SKILL.md)、[`emergency-fund-planner`](./.github/skills/emergency-fund-planner/SKILL.md)、[`cash-flow-calendar-planner`](./.github/skills/cash-flow-calendar-planner/SKILL.md) 與 [`sinking-fund-planner`](./.github/skills/sinking-fund-planner/SKILL.md)，涵蓋家庭預算、債務償還、緊急預備金、薪資週期現金流及年度不定期支出預留。Flask 後端只會載入 registry 白名單中的 skills；理財內容仍限一般教育資訊，不推薦個別投資商品，也不取代合格專業人士建議。

## 專案目錄

```text
.
├── app.py                  Flask 入口
├── coach/                  AI API、Agent、Skill registry 與 Gemini 整合
├── static/                 主頁、AI 教練、股票與 ETF 分析頁面及相關 JavaScript/CSS
├── tests/                  Python 單元測試
├── docs/                   架構、作業說明與引用來源
├── supabase/schema.sql     Supabase 資料表與額度函式
└── .github/skills/          Copilot 理財規劃 Skill
```

## 本機啟動與 AI 教練設定

在專案目錄安裝 Flask：

```powershell
python -m pip install -r requirements.txt
```

設定伺服器環境變數後啟動：

```powershell
$env:GEMINI_API_KEY = "你的 Gemini API key"
$env:GEMINI_MODEL = "gemini-3.5-flash-lite"
$env:SUPABASE_URL = "你的 Supabase project URL"
$env:SUPABASE_PUBLISHABLE_KEY = "你的 Supabase publishable key"
python app.py
```

開啟 `http://127.0.0.1:5000`。未設定 AI 服務時，原本的記帳功能仍可使用；AI 教練需要 Supabase 登入和伺服器端 Gemini 設定。不要把 Gemini API key 或 Supabase `service_role` key 放入 HTML、瀏覽器或版本控制。

Vercel 若已設定 `GEMINI_MODEL`，請設為 `gemini-3.5-flash-lite`；若未設定，Flask 會使用此預設模型。

## 部署與設定雲端同步

1. 在 Supabase SQL Editor 執行 [`supabase/schema.sql`](./supabase/schema.sql)，建立資料表、帳號隔離的 RLS 權限及 AI 教練每分鐘使用額度函式。
2. 在 Supabase Authentication 設定電子郵件登入，並將 Site URL 設為 `https://piggy-fm.vercel.app`。
3. 確認 Supabase Auth 的電子郵件確認連結會導回 `https://piggy-fm.vercel.app`。
4. 在 Vercel 專案設定 `GEMINI_API_KEY`、`SUPABASE_URL` 與 `SUPABASE_PUBLISHABLE_KEY` 環境變數，再部署 Flask app。
5. 開啟網站，使用電子郵件建立帳號並登入。若有啟用信箱確認，請先完成確認再登入。

網頁使用 Supabase Publishable key（公開前端金鑰）；資料表權限由 RLS 限制，每個帳號只能存取自己的資料。不要將 `service_role` 或資料庫密碼放入前端。

AI 教練僅供已登入帳號使用，伺服器會透過 Supabase 驗證登入 token，並以資料庫函式限制每個帳號每分鐘最多 10 次提問。使用者訊息與最近對話會送至 Google Gemini；記帳摘要預設不傳，只有勾選同意後才傳送月彙總，不含逐筆備註。對話記錄只保存在該帳號的目前瀏覽器，不會寫入伺服器或 Supabase。

## 資料保存

未登入時，資料只保存在目前瀏覽器的 LocalStorage。登入後，修改會自動同步到雲端；若離線修改，重新連線後再次修改或按「立即同步」即可同步。首次登入前請勿清除原本存有資料的瀏覽器網站資料。
