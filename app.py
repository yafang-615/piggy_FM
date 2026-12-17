import os
from collections.abc import Callable
from pathlib import Path

from flask import Flask, send_from_directory

from coach.auth import verify_supabase_access_token
from coach.api import coach_api
from coach.gemini import GeminiClient
from coach.orchestrator import FinanceCoach
from coach.quota import consume_supabase_quota


_PROJECT_ROOT = Path(__file__).resolve().parent


def create_app(
    test_config: dict[str, object] | None = None,
    finance_coach: FinanceCoach | None = None,
    token_verifier: Callable[[str], str | None] | None = None,
    quota_consumer: Callable[[str], bool] | None = None,
) -> Flask:
    app = Flask(__name__, static_folder="static")
    app.config.from_mapping(
        MAX_CONTENT_LENGTH=64 * 1024,
        GEMINI_API_KEY=os.environ.get("GEMINI_API_KEY", ""),
        GEMINI_MODEL=os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        SUPABASE_URL=os.environ.get("SUPABASE_URL", ""),
        SUPABASE_PUBLISHABLE_KEY=os.environ.get("SUPABASE_PUBLISHABLE_KEY", ""),
    )
    if test_config:
        app.config.update(test_config)

    if finance_coach is None:
        gemini_client = GeminiClient(
            app.config["GEMINI_API_KEY"],
            model=app.config["GEMINI_MODEL"],
        )
        finance_coach = FinanceCoach(gemini_client)
    app.extensions["finance_coach"] = finance_coach
    if token_verifier is None:
        token_verifier = lambda token: verify_supabase_access_token(
            app.config["SUPABASE_URL"],
            app.config["SUPABASE_PUBLISHABLE_KEY"],
            token,
        )
    app.extensions["supabase_token_verifier"] = token_verifier
    if quota_consumer is None:
        quota_consumer = lambda token: consume_supabase_quota(
            app.config["SUPABASE_URL"],
            app.config["SUPABASE_PUBLISHABLE_KEY"],
            token,
        )
    app.extensions["supabase_quota_consumer"] = quota_consumer
    app.register_blueprint(coach_api)

    @app.get("/")
    def index():
        return send_from_directory(_PROJECT_ROOT / "static", "index.html")

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
