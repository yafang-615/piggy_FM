import base64
import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError
from time import time

from coach.auth import (
    SupabaseAuthConfigurationError,
    verify_supabase_access_token,
)


class SupabaseAuthTests(unittest.TestCase):
    @staticmethod
    def _token(claims):
        header = base64.urlsafe_b64encode(b'{"alg":"none"}').decode("ascii").rstrip("=")
        payload = base64.urlsafe_b64encode(json.dumps(claims).encode("utf-8"))
        return f"{header}.{payload.decode('ascii').rstrip('=')}.signature"

    @patch("coach.auth.urlopen")
    def test_api_key_rejection_is_reported_as_configuration_error(self, urlopen):
        urlopen.side_effect = HTTPError(
            "https://example.supabase.co/auth/v1/user",
            401,
            "Unauthorized",
            None,
            BytesIO(json.dumps({"message": "Invalid API key"}).encode("utf-8")),
        )

        with self.assertRaises(SupabaseAuthConfigurationError) as context:
            verify_supabase_access_token(
                "https://example.supabase.co",
                "publishable-key",
                "access-token",
            )
        self.assertEqual(context.exception.reason, "publishable_key_rejected")

    @patch("coach.auth.urlopen")
    def test_invalid_access_token_is_still_reported_as_unauthenticated(self, urlopen):
        urlopen.side_effect = HTTPError(
            "https://example.supabase.co/auth/v1/user",
            401,
            "Unauthorized",
            None,
            BytesIO(json.dumps({"message": "JWT expired"}).encode("utf-8")),
        )

        self.assertIsNone(
            verify_supabase_access_token(
                "https://example.supabase.co",
                "publishable-key",
                "access-token",
            )
        )

    @patch("coach.auth.urlopen")
    def test_token_from_different_project_is_reported_as_configuration_error(
        self, urlopen
    ):
        urlopen.side_effect = HTTPError(
            "https://example.supabase.co/auth/v1/user",
            401,
            "Unauthorized",
            None,
            BytesIO(json.dumps({"message": "JWT is invalid"}).encode("utf-8")),
        )

        with self.assertRaises(SupabaseAuthConfigurationError) as context:
            verify_supabase_access_token(
                "https://example.supabase.co",
                "publishable-key",
                self._token(
                    {
                        "iss": "https://another-project.supabase.co/auth/v1",
                        "exp": time() + 3600,
                    }
                ),
            )
        self.assertEqual(context.exception.reason, "project_mismatch")
        self.assertEqual(context.exception.token_project_ref, "another-project")
        self.assertEqual(context.exception.expected_project_ref, "example")

    @patch("coach.auth.urlopen")
    def test_unexpired_token_rejection_is_not_reported_as_expired(self, urlopen):
        urlopen.side_effect = HTTPError(
            "https://example.supabase.co/auth/v1/user",
            401,
            "Unauthorized",
            None,
            BytesIO(json.dumps({"message": "JWT is invalid"}).encode("utf-8")),
        )

        with self.assertRaises(SupabaseAuthConfigurationError) as context:
            verify_supabase_access_token(
                "https://example.supabase.co",
                "publishable-key",
                self._token(
                    {
                        "iss": "https://example.supabase.co/auth/v1",
                        "exp": time() + 3600,
                    }
                ),
            )
        self.assertEqual(context.exception.reason, "unexpired_token_rejected")
