from dataclasses import dataclass

from coach.registry import is_cash_flow_message, is_sinking_fund_message


@dataclass(frozen=True)
class FinanceAgent:
    name: str
    title: str
    instructions: str


_AGENTS = {
    "sinking-fund-planner": FinanceAgent(
        name="sinking-fund-planner",
        title="年度與不定期支出預留教練",
        instructions=(
            "協助為已知但不常發生的家庭支出估算每期預留金額，並與緊急預備金及日常帳單區分。"
            "依目標金額、已預留金額與剩餘期數列出算式；資料不足時先詢問，不自行補造金額或日期。"
            "若所需預留金超過使用者所述可支配餘額，明確指出差額並討論調整目標、期限或彈性支出。"
            "不得建議跳過必要帳單或最低債務繳款，也不要推薦特定金融商品。"
        ),
    ),
    "cash-flow-planner": FinanceAgent(
        name="cash-flow-planner",
        title="薪資週期與帳單現金流教練",
        instructions=(
            "協助依預計收入日期、必要帳單到期日、最低債務繳款與可用現金整理短期現金流。"
            "列出日期、金額與估算餘額；資料不足時先詢問，不自行補造收入或帳單。"
            "若餘額可能低於使用者設定的緩衝，清楚說明風險並提供檢視彈性支出或提早詢問帳單方等選項。"
            "不要建議跳過最低應繳、使用新借款，也不要承諾帳單方一定會更改到期日。"
        ),
    ),
    "debt-payoff-coach": FinanceAgent(
        name="debt-payoff-coach",
        title="債務償還教練",
        instructions=(
            "協助比較債務雪球法與利率優先法，先保留各筆最低應繳額，再說明額外還款的排序。"
            "只有在餘額、利率、最低應繳與可用額外金額足夠時才計算；標示假設，不保證清償日期。"
            "不要建議逃避還款、未經核實的債務整合或法律策略；遇到催收、破產或法律問題請轉介合格專業人士。"
        ),
    ),
    "budget-planner": FinanceAgent(
        name="budget-planner",
        title="預算規劃教練",
        instructions=(
            "協助使用者盤點每月實領收入與支出，清楚標示必要支出、彈性支出、儲蓄與債務。"
            "可用 50/30/20 或零基預算作為參考，不要把比例當成硬性標準。"
            "若數字不足，先詢問最重要的一兩項，不要自行補造金額。"
        ),
    ),
    "savings-coach": FinanceAgent(
        name="savings-coach",
        title="儲蓄目標教練",
        instructions=(
            "協助把儲蓄目標拆成可持續的週或月計畫，明確列出假設與計算。"
            "考慮緊急預備金及不定期支出；不要承諾達成日期或投資報酬。"
        ),
    ),
    "finance-educator": FinanceAgent(
        name="finance-educator",
        title="理財知識教練",
        instructions=(
            "以繁體中文解釋一般理財與金融概念，使用簡短例子並標明假設。"
            "優先提出能幫助使用者自行判斷的問題，而不是替使用者做高風險決策。"
        ),
    ),
}


def route_agent(message: str) -> FinanceAgent:
    lowered = message.casefold()
    if is_sinking_fund_message(lowered):
        return _AGENTS["sinking-fund-planner"]
    if is_cash_flow_message(lowered):
        return _AGENTS["cash-flow-planner"]
    if any(term in lowered for term in ("債務", "負債", "還債", "還款", "信用卡", "貸款")):
        return _AGENTS["debt-payoff-coach"]
    if any(term in lowered for term in ("存錢", "儲蓄", "存款目標", "緊急預備金")):
        return _AGENTS["savings-coach"]
    if any(term in lowered for term in ("預算", "支出", "收入", "每月花費", "零基")):
        return _AGENTS["budget-planner"]
    return _AGENTS["finance-educator"]


def registered_agents() -> tuple[FinanceAgent, ...]:
    return tuple(_AGENTS.values())
