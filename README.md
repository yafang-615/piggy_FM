# 小豬理財小管家

以單一 HTML 檔案製作的個人理財小工具，支援瀏覽器本機保存及 Supabase 帳號雲端同步。

## 功能

- 記錄日常收入與支出，並篩選收支紀錄
- 設定每週預算上限與查看需要／想要分析
- 使用 50/30/20 原則規劃預算
- 設定儲蓄目標、完成日期並追蹤進度
- 使用零基預算模擬分配收入
- 登入後將資料同步到 Supabase；首次登入會匯入此瀏覽器的既有資料

## 部署與設定雲端同步

1. 在 Supabase SQL Editor 執行 [`supabase-schema.sql`](./supabase-schema.sql)，建立資料表及帳號隔離的 RLS 權限。
2. 在 Supabase Authentication 設定電子郵件登入，並將 Site URL 設為 `https://piggy-fm.vercel.app`。
3. 確認 Supabase Auth 的電子郵件確認連結會導回 `https://piggy-fm.vercel.app`。
4. 開啟網站，使用電子郵件建立帳號並登入。若有啟用信箱確認，請先完成確認再登入。

網頁使用 Supabase Publishable key（公開前端金鑰）；資料表權限由 RLS 限制，每個帳號只能存取自己的資料。不要將 `service_role` 或資料庫密碼放入前端。

## 資料保存

未登入時，資料只保存在目前瀏覽器的 LocalStorage。登入後，修改會自動同步到雲端；若離線修改，重新連線後再次修改或按「立即同步」即可同步。首次登入前請勿清除原本存有資料的瀏覽器網站資料。
