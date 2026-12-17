import re
from typing import Any

from flask import Blueprint, Response, current_app, jsonify, request

from coach.agents import registered_agents
from coach.auth import SupabaseAuthConfigurationError, SupabaseAuthUnavailable
from coach.gemini import GeminiRequestError, GeminiUnavailableError
from coach.quota import SupabaseQuotaUnavailable


_MAX_MESSAGE_LENGTH = 2000
_MAX_HISTORY_ITEMS = 8
_MAX_HISTORY_TEXT_LENGTH = 1000
_MAX_SUMMARY_AMOUNT = 1_000_000_000
_MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")

coach_api = Blueprint("coach_api", __name__, url_prefix="/api/coach")


def _error(message: str, status: int) -> tuple[Response, int]:
    return jsonify({"error": message}), status


def _is_amount(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and 0 <= value <= _MAX_SUMMARY_AMOUNT
    )


def _validate_summary(value: Any) -> dict[str, object] | None:
    if not isinstance(value, dict):
        return None
    if set(value) != {
        "month",
        "currency",
        "income",
        "expenses",
        "needs",
        "wants",
        "weekly_budget",
        "savings_goal",
    }:
        return None
    if not isinstance(value["month"], str) or not _MONTH_PATTERN.fullmatch(value["month"]):
        return None
    if value["currency"] != "TWD":
        return None
    amount_fields = ("income", "expenses", "needs", "wants", "weekly_budget")
    if not all(_is_amount(value[field]) for field in amount_fields):
        return None
    savings_goal = value["savings_goal"]
    if not isinstance(savings_goal, dict) or set(savings_goal) != {"target", "saved"}:
        return None
    if not all(_is_amount(savings_goal[field]) for field in ("target", "saved")):
        return None
    return value


def _validate_history(value: Any) -> list[dict[str, str]] | None:
    if not isinstance(value, list) or len(value) > _MAX_HISTORY_ITEMS:
        return None
    history = []
    for item in value:
        if not isinstance(item, dict) or set(item) != {"role", "text"}:
            return None
        if item["role"] not in ("user", "assistant"):
            return None
        text = item["text"]
        if not isinstance(text, str) or not text.strip():
            return None
        if len(text) > _MAX_HISTORY_TEXT_LENGTH:
            return None
        history.append({"role": item["role"], "text": text.strip()})
    return history


@coach_api.get("/status")
def status():
    return jsonify(
        {
            "configured": bool(
                current_app.config.get("GEMINI_API_KEY")
                and current_app.config.get("SUPABASE_URL")
                and current_app.config.get("SUPABASE_PUBLISHABLE_KEY")
            ),
            "agents": [agent.name for agent in registered_agents()],
        }
    )


@coach_api.post("/chat")
def chat():
    if not (
        current_app.config.get("GEMINI_API_KEY")
        and current_app.config.get("SUPABASE_URL")
        and current_app.config.get("SUPABASE_PUBLISHABLE_KEY")
    ):
        return _error("理財教練尚未完成伺服器設定，請稍後再試。", 503)

    authorization = request.headers.get("Authorization", "")
    scheme, separator, access_token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not separator or not access_token.strip():
        return _error("請先登入 Supabase 帳號再使用 AI 理財教練。", 401)
    if len(access_token) > 4096:
        return _error("登入憑證格式不正確，請重新登入。", 401)
    try:
        user_id = current_app.extensions["supabase_token_verifier"](
            access_token.strip()
        )
    except SupabaseAuthConfigurationError as error:
        current_app.logger.error(
            "Supabase authentication configuration failure: %s",
            error.reason,
        )
        if (
            error.reason == "project_mismatch"
            and error.token_project_ref
            and error.expected_project_ref
        ):
            return _error(
                "登入憑證來自 Supabase 專案 "
                f"「{error.token_project_ref}」，但 AI 後端設定為 "
                f"「{error.expected_project_ref}」。請確認目前登入的網站使用正確的 Supabase 專案。",
                503,
            )
        diagnostics = {
            "publishable_key_rejected": (
                "Supabase 拒絕伺服器的 Publishable key，請確認 Vercel 環境變數使用此專案目前有效的 key。"
            ),
            "project_mismatch": (
                "登入憑證與後端 Supabase 專案不一致，請確認網站和 Vercel 的 SUPABASE_URL 指向同一專案。"
            ),
            "unexpired_token_rejected": (
                "Supabase 拒絕尚未到期的登入憑證，請確認 Vercel Production 部署使用最新的 Supabase 設定。"
            ),
        }
        return _error(
            diagnostics.get(
                error.reason,
                "AI 教練的 Supabase 伺服器設定有誤，請管理員檢查專案 URL 與 Publishable key。",
            ),
            503,
        )
    except SupabaseAuthUnavailable:
        current_app.logger.warning("Supabase token verification is unavailable")
        return _error("目前無法驗證登入狀態，請稍後再試。", 503)
    if not user_id:
        return _error("登入已逾期，請重新登入後再試。", 401)

    if not request.is_json:
        return _error("請以 JSON 格式送出訊息。", 415)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _error("請檢查訊息格式後再試一次。", 400)

    message = payload.get("message")
    if not isinstance(message, str) or not message.strip():
        return _error("請先輸入問題。", 400)
    message = message.strip()
    if len(message) > _MAX_MESSAGE_LENGTH:
        return _error("問題太長，請縮短後再送出。", 400)

    history = _validate_history(payload.get("history", []))
    if history is None:
        return _error("對話內容格式不正確，請清除對話後重試。", 400)

    include_summary = payload.get("include_finance_summary", False)
    if not isinstance(include_summary, bool):
        return _error("財務摘要同意狀態不正確。", 400)
    summary_payload = payload.get("finance_summary")
    if include_summary:
        finance_summary = _validate_summary(summary_payload)
        if finance_summary is None:
            return _error("財務摘要格式不正確，摘要未送出。", 400)
    elif summary_payload is not None:
        return _error("未勾選同意時不可送出財務摘要。", 400)
    else:
        finance_summary = None

    try:
        within_quota = current_app.extensions["supabase_quota_consumer"](
            access_token.strip()
        )
    except SupabaseQuotaUnavailable:
        current_app.logger.warning("Supabase quota service is unavailable")
        return _error("目前無法確認 AI 使用額度，請稍後再試。", 503)
    if not within_quota:
        return _error("本帳號每分鐘最多提問 10 次，請稍後再試。", 429)

    try:
        answer = current_app.extensions["finance_coach"].respond(
            message,
            history,
            finance_summary,
        )
    except GeminiUnavailableError:
        return _error("理財教練尚未設定 Gemini API 金鑰，請先完成伺服器設定。", 503)
    except GeminiRequestError as error:
        current_app.logger.warning(
            "Finance coach model request failed with HTTP status %s",
            error.status_code,
        )
        if error.status_code in (400, 401, 403):
            return _error(
                "Gemini 拒絕 API 金鑰或請求設定。請確認 Vercel 的 GEMINI_API_KEY "
                "是有效的 Google AI Studio key，並重新部署 Production。",
                502,
            )
        if error.status_code == 404:
            return _error(
                "Gemini 找不到目前設定的模型；請確認 Vercel 的 GEMINI_MODEL 設定。",
                502,
            )
        if error.status_code == 429:
            return _error(
                "Gemini 使用額度或速率限制已達上限，請稍後再試或檢查 Google AI Studio 額度。",
                502,
            )
        return _error("Gemini 服務目前無法回覆，請稍後再試。", 502)

    response = jsonify({"answer": answer})
    response.headers["Cache-Control"] = "no-store"
    return response
