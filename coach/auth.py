import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class SupabaseAuthUnavailable(Exception):
    pass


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
            return None
        raise SupabaseAuthUnavailable("Supabase authentication failed") from None
    except (URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SupabaseAuthUnavailable("Supabase authentication is unavailable") from error

    user_id = user.get("id") if isinstance(user, dict) else None
    return user_id if isinstance(user_id, str) and user_id else None
