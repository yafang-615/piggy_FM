import re


_HIGH_RISK_PATTERNS = (
    re.compile(r"(推薦|買|賣|選哪|該不該).{0,12}(股票|ETF|基金|個股|加密貨幣)"),
    re.compile(r"(哪支|哪檔|哪一檔).{0,8}(股票|ETF|基金)"),
    re.compile(r"(保證|穩賺|穩定).{0,8}(獲利|報酬|賺錢)"),
    re.compile(r"(逃稅|報稅|節稅|破產|法律訴訟)"),
)


def requires_professional_redirect(message: str) -> bool:
    return any(pattern.search(message) for pattern in _HIGH_RISK_PATTERNS)


def professional_redirect() -> str:
    return (
        "我可以協助整理預算、儲蓄與一般金融知識，但不能替你挑選投資商品，"
        "也不能提供稅務、法律或保證獲利建議。這類決策請諮詢合格的專業人士；"
        "若你願意，我可以改為說明如何比較費用、風險與官方資料來源。"
    )
