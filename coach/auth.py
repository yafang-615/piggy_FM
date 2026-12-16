import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class SupabaseAuthUnavailable(Exception):
    pass


class SupabaseAuthConfigurationError(SupabaseAuthUnavailable):
    pass


def _is_api_key_rejection(error: HTTPError) -> bool:
    try:
        body = json.loads(error.read().decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return False
    if not isinstance(body, dict):
        return False

    details = " ".join(
        value
        for value in (body.get("message"), body.get("msg"), body.get("error_description"))
        if isinstance(value, str)
    ).lower()
    return "api key" in details or "apikey" in details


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
            if _is_api_key_rejection(error):
                raise SupabaseAuthConfigurationError(
                    "Supabase rejected the configured publishable key"
                ) from None
            return None
        raise SupabaseAuthUnavailable("Supabase authentication failed") from None
    except (URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SupabaseAuthUnavailable("Supabase authentication is unavailable") from error

    user_id = user.get("id") if isinstance(user, dict) else None
    return user_id if isinstance(user_id, str) and user_id else None
