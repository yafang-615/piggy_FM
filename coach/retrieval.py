from pathlib import Path


_SKILL_ROOT = (
    Path(__file__).resolve().parents[1]
    / ".github"
    / "skills"
    / "personal-budget-planner"
)
_SOURCES = {
    "references/methods.md": ("預算", "50/30/20", "零基", "信封", "分配"),
    "references/debt-payoff.md": (
        "債務",
        "還款",
        "信用卡",
        "緊急預備金",
        "債",
    ),
    "examples/monthly-budget.md": ("範例", "月預算", "案例"),
}
_MAX_CHARS = 1800


class FinanceKnowledgeBase:
    def retrieve(self, query: str, limit: int = 2) -> list[tuple[str, str]]:
        normalized_query = query.casefold()
        scored_sources = []
        for relative_path, terms in _SOURCES.items():
            score = sum(term.casefold() in normalized_query for term in terms)
            if score:
                scored_sources.append((score, relative_path))

        scored_sources.sort(key=lambda item: (-item[0], item[1]))
        results = []
        for _, relative_path in scored_sources[:limit]:
            content = (_SKILL_ROOT / relative_path).read_text(encoding="utf-8")
            results.append((relative_path, content[:_MAX_CHARS]))
        return results
