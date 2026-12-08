# 小豬理財小管家｜GitHub Skill 融入作業

## 一、作品介紹
本作品以原有的「小豬理財小管家」單一 HTML Web App 為基礎，保留原本的日常記帳、每週預算提醒、需要／想要分類分析、存錢罐、收支紀錄篩選及 LocalStorage 資料保存功能，並參考 GitHub 上的個人理財 Skills，擴充預算規劃、儲蓄目標與收入分配功能。

## 二、參考的 GitHub Skills

### 1. Personal Budget Planner
- Repository：https://github.com/JayRHa/agent-skills
- Skill 目錄：https://github.com/JayRHa/agent-skills/tree/main/personal-budget-planner
- 功能概念：依據收入與支出建立個人或家庭預算，並可採用 50/30/20、零基預算或信封預算法等方法，安排支出與儲蓄目標。
- 本作品的應用：新增「50/30/20 預算規劃」，輸入每月可規劃收入後，自動計算必要支出、想要支出及儲蓄的建議金額。

### 2. Financial Goals
- Repository：https://github.com/openaccountant/skills
- Skill 目錄：https://github.com/openaccountant/skills/tree/main/personal/financial-goals
- 功能概念：設定並追蹤儲蓄目標，將目標與時間規劃結合。
- 本作品的應用：強化原有存錢罐，加入預計完成日期、目標完成率、剩餘金額及每月應存金額計算。

### 3. Zero-Based Budget
- Repository：https://github.com/openaccountant/skills
- Skill 目錄：https://github.com/openaccountant/skills/tree/main/personal/zero-based-budget
- 功能概念：將收入分配至不同用途，讓每一筆收入都有明確安排。
- 本作品的應用：新增「零基預算分配模擬器」，可將收入分配至生活、飲食、交通、娛樂及儲蓄等項目，並即時查看已分配、剩餘或超出預算的金額。

## 三、原有功能與新增功能

| 類別 | 功能 |
|---|---|
| 原有功能 | 日常收支記帳 |
| 原有功能 | 每週預算提醒 |
| 原有功能 | 需要／想要分類分析 |
| 原有功能 | 存錢罐與收支紀錄篩選 |
| 原有功能 | 使用 LocalStorage 保存資料 |
| 新增功能 | 50/30/20 預算規劃 |
| 新增功能 | 儲蓄目標與完成日期追蹤 |
| 新增功能 | 零基預算收入分配模擬器 |
| 新增功能 | 依據記帳資料產生理財學習提醒 |

## 四、使用方式
1. 解壓縮本作業資料包。
2. 使用 Chrome、Edge 或其他現代瀏覽器開啟 `小豬理財小管家_三大Skill整合版.html`。
3. 可先新增收入與支出，再使用預算規劃、儲蓄目標及收入分配功能。
4. 本作品以瀏覽器 LocalStorage 保存資料；若更換瀏覽器或清除網站資料，紀錄可能不會保留。

## 五、Skill 的使用與實作說明
本作業是參考上述 GitHub Skill 的功能概念與理財方法，將其轉化為適合本 Web App 的前端功能；並非將原始 Skill 套件直接安裝到網頁中。新增的計算與提醒目前由 JavaScript 規則及公式完成，沒有串接生成式 AI API，因此「理財學習提醒」不應描述為 AI 聊天機器人。

## 六、技術與測試
- 前端技術：HTML、CSS、JavaScript
- 資料保存：Browser LocalStorage
- 檢查紀錄：已進行 JavaScript 語法檢查；尚未完成所有瀏覽器情境的逐項人工測試。
