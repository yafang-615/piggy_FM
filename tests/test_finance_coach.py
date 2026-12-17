import json
import unittest
from unittest.mock import patch

from app import create_app
from coach.agents import route_agent
from coach.auth import SupabaseAuthConfigurationError
from coach.gemini import GeminiClient, GeminiRequestError
from coach.guardrail import requires_professional_redirect
from coach.orchestrator import FinanceCoach
from coach.registry import SkillRegistry, skill_for_message
from coach.retrieval import FinanceKnowledgeBase


class FakeCoach:
    def __init__(self, answer="測試回覆"):
        self.answer = answer
        self.calls = []

    def respond(self, message, history, finance_summary=None):
        self.calls.append((message, history, finance_summary))
        return self.answer


class FakeGeminiResponse:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return json.dumps(
            {"candidates": [{"content": {"parts": [{"text": "已接收問題"}]}}]}
        ).encode("utf-8")


class FinanceCoachTests(unittest.TestCase):
    def test_homepage_exposes_separate_app_views(self):
        client = create_app(
            {"TESTING": True},
            finance_coach=FakeCoach(),
            token_verifier=lambda token: "user-1",
            quota_consumer=lambda token: True,
        ).test_client()

        with client.get("/") as response:
            self.assertEqual(response.status_code, 200)
            for page in (b"home", b"budget", b"ledger", b"stocks", b"coach", b"game", b"settings"):
                self.assertIn(b'data-app-page="' + page + b'"', response.data)
            self.assertIn(b'href="#budget"', response.data)
            self.assertIn(b'href="#stocks"', response.data)
            self.assertIn(b'href="#settings"', response.data)
            self.assertIn(b'<body class="login-gate-active">', response.data)
            self.assertIn(b'id="continueWithoutLogin"', response.data)

    def test_routes_budget_and_savings_questions_to_specialists(self):
        self.assertEqual(route_agent("怎麼規劃每月預算？").name, "budget-planner")
        self.assertEqual(route_agent("我想開始存錢").name, "savings-coach")
        self.assertEqual(
            route_agent("信用卡帳單在發薪日前到期，怎麼安排現金流？").name,
            "cash-flow-planner",
        )
        self.assertEqual(
            route_agent("明年房屋稅每月要預留多少？").name,
            "sinking-fund-planner",
        )
        self.assertEqual(route_agent("信用卡債要怎麼還？").name, "debt-payoff-coach")
        self.assertEqual(route_agent("什麼是複利？").name, "finance-educator")
        self.assertEqual(skill_for_message("請整理家庭月預算"), "personal-budget-planner")
        self.assertEqual(skill_for_message("如何建立緊急預備金？"), "emergency-fund-planner")
        self.assertEqual(skill_for_message("信用卡債如何排序還款？"), "debt-payoff-planner")
        self.assertEqual(
            skill_for_message("信用卡帳單在發薪日前到期，怎麼安排現金流？"),
            "cash-flow-calendar-planner",
        )
        self.assertEqual(
            skill_for_message("明年房屋稅每月要預留多少？"),
            "sinking-fund-planner",
        )

    def test_high_risk_product_recommendation_is_redirected(self):
        self.assertTrue(requires_professional_redirect("推薦哪一支股票給我"))
        self.assertFalse(requires_professional_redirect("如何設定每月預算"))

    def test_skill_registry_only_loads_allowlisted_skill(self):
        skill_text = SkillRegistry().get("personal-budget-planner")
        self.assertIn("When to use vs. not", skill_text)
        self.assertIn("Debt Payoff Planner", SkillRegistry().get("debt-payoff-planner"))
        self.assertIn("Emergency Fund Planner", SkillRegistry().get("emergency-fund-planner"))
        self.assertIn(
            "Cash Flow Calendar Planner",
            SkillRegistry().get("cash-flow-calendar-planner"),
        )
        self.assertIn(
            "Sinking Fund Planner",
            SkillRegistry().get("sinking-fund-planner"),
        )
        with self.assertRaises(KeyError):
            SkillRegistry().get("../../README")

    def test_retrieval_returns_relevant_budget_material(self):
        results = FinanceKnowledgeBase().retrieve("如何安排 50/30/20 預算？")
        self.assertTrue(results)
        self.assertEqual(results[0][0], "references/methods.md")

    def test_gemini_key_is_sent_in_a_header_not_the_url(self):
        client = GeminiClient(api_key="server-secret")
        with patch("coach.gemini.urlopen", return_value=FakeGeminiResponse()) as request:
            answer = client.generate(
                "請用繁體中文回答。",
                [{"role": "assistant", "text": "你好"}],
                "如何設定預算？",
            )

        model_request = request.call_args.args[0]
        self.assertEqual(answer, "已接收問題")
        self.assertIn(
            "/models/gemini-3.5-flash-lite:generateContent",
            model_request.full_url,
        )
        self.assertNotIn("server-secret", model_request.full_url)
        self.assertEqual(model_request.get_header("X-goog-api-key"), "server-secret")

    def test_chat_does_not_send_unconsented_finance_summary(self):
        fake_coach = FakeCoach()
        client = create_app(
            {
                "TESTING": True,
                "GEMINI_API_KEY": "configured",
                "SUPABASE_URL": "https://example.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "public",
            },
            fake_coach,
            token_verifier=lambda token: "user-1",
            quota_consumer=lambda token: True,
        ).test_client()

        response = client.post(
            "/api/coach/chat",
            json={
                "message": "幫我規劃預算",
                "finance_summary": {"income": 1234},
                "include_finance_summary": False,
            },
            headers={"Authorization": "Bearer valid"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(fake_coach.calls, [])

    def test_chat_passes_valid_summary_only_after_opt_in(self):
        fake_coach = FakeCoach()
        client = create_app(
            {
                "TESTING": True,
                "GEMINI_API_KEY": "configured",
                "SUPABASE_URL": "https://example.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "public",
            },
            fake_coach,
            token_verifier=lambda token: "user-1",
            quota_consumer=lambda token: True,
        ).test_client()
        summary = {
            "month": "2026-12",
            "currency": "TWD",
            "income": 30000,
            "expenses": 12000,
            "needs": 7000,
            "wants": 5000,
            "weekly_budget": 3000,
            "savings_goal": {"target": 5000, "saved": 1000},
        }

        response = client.post(
            "/api/coach/chat",
            json={
                "message": "幫我檢視預算",
                "include_finance_summary": True,
                "finance_summary": summary,
            },
            headers={"Authorization": "Bearer valid"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(fake_coach.calls[0][2], summary)

    def test_chat_omits_finance_summary_by_default(self):
        fake_coach = FakeCoach()
        client = create_app(
            {
                "TESTING": True,
                "GEMINI_API_KEY": "configured",
                "SUPABASE_URL": "https://example.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "public",
            },
            fake_coach,
            token_verifier=lambda token: "user-1",
            quota_consumer=lambda token: True,
        ).test_client()

        response = client.post(
            "/api/coach/chat",
            json={"message": "幫我規劃預算"},
            headers={"Authorization": "Bearer valid"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(fake_coach.calls[0][2])

    def test_chat_rejects_oversized_messages(self):
        fake_coach = FakeCoach()
        client = create_app(
            {
                "TESTING": True,
                "GEMINI_API_KEY": "configured",
                "SUPABASE_URL": "https://example.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "public",
            },
            fake_coach,
            token_verifier=lambda token: "user-1",
            quota_consumer=lambda token: True,
        ).test_client()

        response = client.post(
            "/api/coach/chat",
            json={"message": "x" * 2001},
            headers={"Authorization": "Bearer valid"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(fake_coach.calls, [])

    def test_chat_reports_missing_server_key(self):
        client = create_app(
            {
                "TESTING": True,
                "GEMINI_API_KEY": "",
                "SUPABASE_URL": "",
                "SUPABASE_PUBLISHABLE_KEY": "",
            },
            FinanceCoach(gemini=GeminiClient(api_key="")),
        ).test_client()

        response = client.post("/api/coach/chat", json={"message": "什麼是預算？"})

        self.assertEqual(response.status_code, 503)

    def test_chat_requires_a_valid_supabase_session(self):
        fake_coach = FakeCoach()
        client = create_app(
            {
                "TESTING": True,
                "GEMINI_API_KEY": "configured",
                "SUPABASE_URL": "https://example.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "public",
            },
            fake_coach,
            token_verifier=lambda token: None,
            quota_consumer=lambda token: True,
        ).test_client()

        response = client.post(
            "/api/coach/chat",
            json={"message": "請協助我規劃預算"},
            headers={"Authorization": "Bearer invalid"},
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(fake_coach.calls, [])

    def test_chat_reports_invalid_supabase_server_key_as_configuration_error(self):
        def reject_server_key(token):
            raise SupabaseAuthConfigurationError("publishable_key_rejected")

        client = create_app(
            {
                "TESTING": True,
                "GEMINI_API_KEY": "configured",
                "SUPABASE_URL": "https://example.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "public",
            },
            FakeCoach(),
            token_verifier=reject_server_key,
            quota_consumer=lambda token: True,
        ).test_client()

        response = client.post(
            "/api/coach/chat",
            json={"message": "請協助我規劃預算"},
            headers={"Authorization": "Bearer valid"},
        )

        self.assertEqual(response.status_code, 503)
        self.assertIn(
            "Supabase 拒絕伺服器的 Publishable key",
            response.get_json()["error"],
        )

    def test_chat_identifies_projects_when_supabase_token_project_mismatches(self):
        def reject_token_from_other_project(token):
            raise SupabaseAuthConfigurationError(
                "project_mismatch",
                token_project_ref="old-project",
                expected_project_ref="current-project",
            )

        client = create_app(
            {
                "TESTING": True,
                "GEMINI_API_KEY": "configured",
                "SUPABASE_URL": "https://current-project.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "public",
            },
            FakeCoach(),
            token_verifier=reject_token_from_other_project,
            quota_consumer=lambda token: True,
        ).test_client()

        response = client.post(
            "/api/coach/chat",
            json={"message": "請協助我規劃預算"},
            headers={"Authorization": "Bearer valid"},
        )

        self.assertEqual(response.status_code, 503)
        error = response.get_json()["error"]
        self.assertIn("old-project", error)
        self.assertIn("current-project", error)

    def test_chat_enforces_supabase_account_quota(self):
        fake_coach = FakeCoach()
        client = create_app(
            {
                "TESTING": True,
                "GEMINI_API_KEY": "configured",
                "SUPABASE_URL": "https://example.supabase.co",
                "SUPABASE_PUBLISHABLE_KEY": "public",
            },
            fake_coach,
            token_verifier=lambda token: "user-1",
            quota_consumer=lambda token: False,
        ).test_client()

        response = client.post(
            "/api/coach/chat",
            json={"message": "請協助我規劃預算"},
            headers={"Authorization": "Bearer valid"},
        )

        self.assertEqual(response.status_code, 429)
        self.assertEqual(fake_coach.calls, [])

    def test_chat_reports_actionable_gemini_errors_without_provider_details(self):
        expected_errors = (
            (403, "確認 Vercel 的 GEMINI_API_KEY"),
            (404, "確認 Vercel 的 GEMINI_MODEL"),
            (429, "使用額度或速率限制"),
        )
        for status_code, expected_message in expected_errors:
            with self.subTest(status_code=status_code):
                class FailingCoach:
                    def respond(self, message, history, finance_summary=None):
                        raise GeminiRequestError(
                            f"Gemini returned HTTP {status_code}",
                            status_code=status_code,
                        )

                client = create_app(
                    {
                        "TESTING": True,
                        "GEMINI_API_KEY": "configured",
                        "SUPABASE_URL": "https://example.supabase.co",
                        "SUPABASE_PUBLISHABLE_KEY": "public",
                    },
                    FailingCoach(),
                    token_verifier=lambda token: "user-1",
                    quota_consumer=lambda token: True,
                ).test_client()

                response = client.post(
                    "/api/coach/chat",
                    json={"message": "什麼是預算？"},
                    headers={"Authorization": "Bearer valid"},
                )

                self.assertEqual(response.status_code, 502)
                self.assertIn(expected_message, response.get_json()["error"])
                self.assertNotIn("Gemini returned HTTP", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
