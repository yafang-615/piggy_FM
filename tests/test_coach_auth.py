import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError

from coach.auth import (
    SupabaseAuthConfigurationError,
    verify_supabase_access_token,
)


class SupabaseAuthTests(unittest.TestCase):
    @patch("coach.auth.urlopen")
    def test_api_key_rejection_is_reported_as_configuration_error(self, urlopen):
        urlopen.side_effect = HTTPError(
            "https://example.supabase.co/auth/v1/user",
            401,
            "Unauthorized",
            None,
            BytesIO(json.dumps({"message": "Invalid API key"}).encode("utf-8")),
        )

        with self.assertRaises(SupabaseAuthConfigurationError):
            verify_supabase_access_token(
                "https://example.supabase.co",
                "publishable-key",
                "access-token",
            )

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
