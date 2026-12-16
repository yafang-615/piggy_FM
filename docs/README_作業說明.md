# 小豬理財小管家｜GitHub Skill 融入作業

## 一、作品介紹
本作品以原有的「小豬理財小管家」Web App 為基礎，面向成人個人與家庭財務管理；保留日常記帳、每週支出預算、必要／彈性支出分析、儲蓄目標與收支篩選功能，並擴充家庭預算、債務償還、緊急預備金與 AI 理財教練。休閒小遊戲仍保留為選用功能。前端使用原生 HTML/CSS/JavaScript，Flask 提供 AI API；資料可保存在瀏覽器 LocalStorage，登入 Supabase 後也可同步至雲端。

## 二、參考的 GitHub Skills

### 1. Personal Budget Planner
- Repository：https://github.com/JayRHa/agent-skills
- Skill 目錄：https://github.com/JayRHa/agent-skills/tree/main/personal-budget-planner
- 功能概念：依據收入與支出建立個人或家庭預算，並可採用 50/30/20、零基預算或信封預算法等方法，安排支出與儲蓄目標。
- 本作品的應用：新增「50/30/20 預算規劃」，輸入每月可規劃收入後，自動計算必要支出、彈性支出及儲蓄／額外還款的參考金額。

### 2. Financial Goals
- Repository：https://github.com/openaccountant/skills
- Skill 目錄：https://github.com/openaccountant/skills/tree/main/personal/financial-goals
- 功能概念：設定並追蹤儲蓄目標，將目標與時間規劃結合。
- 本作品的應用：強化原有儲蓄目標功能，加入預計完成日期、目標完成率、剩餘金額及每月應存金額計算。

### 3. Zero-Based Budget
- Repository：https://github.com/openaccountant/skills
- Skill 目錄：https://github.com/openaccountant/skills/tree/main/personal/zero-based-budget
- 功能概念：將收入分配至不同用途，讓每一筆收入都有明確安排。
- 本作品的應用：新增「零基預算分配模擬器」，可將收入分配至住房、日常支出、彈性支出、儲蓄與債務還款，並即時查看已分配、剩餘或超出預算的金額。

## 三、原有功能與新增功能

| 類別 | 功能 |
|---|---|
| 原有功能 | 日常收支記帳 |
| 原有功能 | 每週預算提醒 |
| 原有功能 | 必要／彈性支出分類分析 |
| 原有功能 | 儲蓄目標與收支紀錄篩選 |
| 原有功能 | 使用 LocalStorage 保存資料 |
| 新增功能 | Supabase 電子郵件登入與雲端資料同步 |
| 新增功能 | 首次登入自動匯入目前瀏覽器的既有資料 |
| 新增功能 | 以 Row Level Security 限制帳號只能存取自己的資料 |
| 新增功能 | 50/30/20 預算規劃 |
| 新增功能 | 儲蓄目標與完成日期追蹤 |
| 新增功能 | 依必要生活支出估算緊急預備金目標 |
| 新增功能 | 比較債務雪球法與利率優先法的還款順序 |
| 新增功能 | 依發薪日與帳單到期日規劃短期現金流 |
| 新增功能 | 估算年度保費、稅費等不定期支出的每期預留金額 |
| 新增功能 | 零基預算收入分配模擬器 |
| 新增功能 | 依據記帳資料產生理財學習提醒 |
| 新增功能 | 以 Flask、Gemini 與 Agent/Skill 路由提供理財教育對話 |
| 新增功能 | 經登入驗證及 Supabase 資料庫函式限制 AI 使用額度 |
| 新增功能 | 記帳摘要採使用者明確同意後才送至 Gemini；聊天紀錄僅存在瀏覽器 |
| 原有功能（選用） | 跳躍跑酷收集遊戲金幣並兌換服裝 |

## 四、使用方式
1. 安裝根目錄 `requirements.txt` 中的 Python 套件，依 [`../README.md`](../README.md) 設定伺服器環境變數並執行 `python app.py`。
2. 使用 Chrome、Edge 或其他現代瀏覽器開啟 `http://127.0.0.1:5000`。
3. 若要雲端同步或使用 AI 教練，先依 [`../README.md`](../README.md) 在 Supabase 建立資料表、函式及帳號。
4. 首次登入會匯入該瀏覽器的既有資料；未登入時資料仍只儲存在本機。使用 AI 教練必須登入；附上記帳摘要則需另外勾選同意。
5. 在「皮皮豬金幣大冒險」中按空白鍵或向上鍵跳躍，躲開障礙、收集遊戲幣，再到服裝小舖兌換造型；遊戲幣不計入真實收支。

## 五、Skill 的使用與實作說明
本作業參考上述 GitHub Skill 的功能概念與理財方法，並加入專用的債務償還、緊急預備金、薪資週期現金流及不定期支出預留 skills；Flask 後端只載入 registry 白名單中的技能。網頁規劃工具以 JavaScript 規則及公式計算；AI 理財教練由 Flask API、Agent 路由、參考資料檢索與 Gemini Adapter 組成。AI 回覆僅供一般理財教育參考，不提供個別投資商品、稅務或法律建議。

## 六、技術與測試
- 前端技術：HTML、CSS、JavaScript；後端：Python、Flask
- AI 模型：Google Gemini（伺服器端 API key）
- 資料保存：Browser LocalStorage、Supabase（登入後）；AI 對話紀錄不送入 Supabase
- 檢查方式：Python 單元測試、JavaScript 語法檢查及本機 API smoke test；瀏覽器人工驗收仍需另行執行。
