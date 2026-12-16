from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_SKILL_PATHS = {
    "personal-budget-planner": (
        _PROJECT_ROOT
        / ".github"
        / "skills"
        / "personal-budget-planner"
        / "SKILL.md"
    ),
    "debt-payoff-planner": (
        _PROJECT_ROOT / ".github" / "skills" / "debt-payoff-planner" / "SKILL.md"
    ),
    "emergency-fund-planner": (
        _PROJECT_ROOT / ".github" / "skills" / "emergency-fund-planner" / "SKILL.md"
    ),
    "cash-flow-calendar-planner": (
        _PROJECT_ROOT / ".github" / "skills" / "cash-flow-calendar-planner" / "SKILL.md"
    ),
    "sinking-fund-planner": (
        _PROJECT_ROOT / ".github" / "skills" / "sinking-fund-planner" / "SKILL.md"
    ),
}


_SINKING_FUND_TERMS = (
    "不定期支出",
    "年度支出",
    "年度費用",
    "年度保費",
    "年繳保費",
    "年繳",
    "預留支出",
    "預留金",
    "每月預留",
    "房屋稅",
    "地價稅",
    "牌照稅",
    "車輛保養",
    "汽車保養",
    "房屋修繕",
    "節慶支出",
    "紅包",
    "旅遊基金",
    "sinking fund",
    "irregular expense",
    "annual expense",
    "annual bill",
)


_CASH_FLOW_TERMS = (
    "現金流",
    "現金周轉",
    "發薪日",
    "發薪",
    "發薪前",
    "薪資日",
    "薪水日",
    "薪水入帳",
    "薪資週期",
    "薪水週期",
    "帳單日",
    "帳單日期",
    "到期日",
    "帳單到期",
    "繳款日",
    "繳費日",
    "繳費日期",
    "payday",
    "cash flow",
    "cashflow",
    "bill due",
    "pay cycle",
    "due date",
)


def is_sinking_fund_message(message: str) -> bool:
    normalized = message.casefold()
    return any(term in normalized for term in _SINKING_FUND_TERMS)


def is_cash_flow_message(message: str) -> bool:
    normalized = message.casefold()
    return any(term in normalized for term in _CASH_FLOW_TERMS)


def skill_for_message(message: str) -> str:
    normalized = message.casefold()
    if is_sinking_fund_message(normalized):
        return "sinking-fund-planner"
    if is_cash_flow_message(normalized):
        return "cash-flow-calendar-planner"
    if any(term in normalized for term in ("債務", "負債", "還債", "還款", "信用卡", "貸款")):
        return "debt-payoff-planner"
    if any(term in normalized for term in ("緊急預備金", "緊急基金", "預備金", "應急金")):
        return "emergency-fund-planner"
    return "personal-budget-planner"


class SkillRegistry:
    def get(self, name: str) -> str:
        path = _SKILL_PATHS.get(name)
        if path is None:
            raise KeyError(f"Unknown finance skill: {name}")

        resolved_path = path.resolve()
        skills_root = (_PROJECT_ROOT / ".github" / "skills").resolve()
        if not resolved_path.is_relative_to(skills_root):
            raise ValueError("Skill path escaped the allowlisted directory")

        content = resolved_path.read_text(encoding="utf-8")
        if not content.startswith("---\n"):
            raise ValueError(f"Skill {name} is missing YAML frontmatter")

        _, frontmatter, body = content.split("---", 2)
        if f"name: {name}" not in frontmatter:
            raise ValueError(f"Skill metadata does not match {name}")
        return body.strip()
