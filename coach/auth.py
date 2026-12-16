import base64
import binascii
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class SupabaseAuthUnavailable(Exception):
    pass


class SupabaseAuthConfigurationError(SupabaseAuthUnavailable):
    pass


def _read_error_body(error: HTTPError) -> dict[str, object]:
    try:
        body = json.loads(error.read().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return body if isinstance(body, dict) else {}


def _error_details(body: dict[str, object]) -> str:
    return " ".join(
        value
        for value in (
            body.get("message"),
            body.get("msg"),
            body.get("error_description"),
            body.get("code"),
        )
        if isinstance(value, str)
    ).lower()


def _token_claims(access_token: str) -> dict[str, object]:
    parts = access_token.split(".")
    if len(parts) != 3:
        return {}
    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        claims = json.loads(base64.urlsafe_b64decode(payload).decode("utf-8"))
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return claims if isinstance(claims, dict) else {}


def _raise_for_configuration_mismatch(
    body: dict[str, object],
    supabase_url: str,
    access_token: str,
) -> None:
    details = _error_details(body)
    if any(marker in details for marker in ("api key", "apikey", "invalid_api_key")):
        raise SupabaseAuthConfigurationError(
            "Supabase rejected the configured publishable key"
        ) from None

    # These unverified claims are only for diagnostics; Supabase still decides authentication.
    claims = _token_claims(access_token)
    issuer = claims.get("iss")
    expected_issuer = f"{supabase_url.rstrip('/')}/auth/v1"
    if isinstance(issuer, str) and issuer.rstrip("/") != expected_issuer:
        raise SupabaseAuthConfigurationError(
            "The Supabase token issuer does not match the configured project"
        ) from None

    if "expired" in details or "session_expired" in details:
        return

    expiration = claims.get("exp")
    if (
        issuer == expected_issuer
        and isinstance(expiration, (int, float))
        and not isinstance(expiration, bool)
        and expiration > time.time()
    ):
        raise SupabaseAuthConfigurationError(
            "Supabase rejected a token that is not expired"
        ) from None


def verify_supabase_access_token(
    supabase_url: str,
    publishable_key: str,
    access_token: str,
) -> str | None:
    if not supabase_url or not publishable_key:
        raise SupabaseAuthUnavailable("Supabase authentication is not configured")

    request = Request(
        f"{supabase_url.rstrip('/')}/auth/v1/user",
        headers={
            "apikey": publishable_key,
            "Authorization": f"Bearer {access_token}",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=5) as response:
            user = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        if error.code in (401, 403):
            _raise_for_configuration_mismatch(
                _read_error_body(error),
                supabase_url,
                access_token,
            )
            return None
        raise SupabaseAuthUnavailable("Supabase authentication failed") from None
    except (URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SupabaseAuthUnavailable("Supabase authentication is unavailable") from error

    user_id = user.get("id") if isinstance(user, dict) else None
    return user_id if isinstance(user_id, str) and user_id else None
