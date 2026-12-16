import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class SupabaseQuotaUnavailable(Exception):
    pass


def consume_supabase_quota(
    supabase_url: str,
    publishable_key: str,
    access_token: str,
) -> bool:
    if not supabase_url or not publishable_key:
        raise SupabaseQuotaUnavailable("Supabase quota service is not configured")

    request = Request(
        f"{supabase_url.rstrip('/')}/rest/v1/rpc/consume_finance_coach_quota",
        data=json.dumps({}).encode("utf-8"),
        headers={
            "apikey": publishable_key,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        raise SupabaseQuotaUnavailable("Supabase quota request failed") from error

    if not isinstance(result, bool):
        raise SupabaseQuotaUnavailable("Supabase returned an invalid quota response")
    return result
