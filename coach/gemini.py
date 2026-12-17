import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class GeminiUnavailableError(Exception):
    pass


class GeminiRequestError(Exception):
    def __init__(self, message: str, *, status_code: int | None = None):
        self.status_code = status_code
        super().__init__(message)


class GeminiClient:
    def __init__(
        self,
        api_key: str | None,
        model: str = "gemini-3.5-flash-lite",
        timeout: float = 20,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    def generate(
        self,
        system_instruction: str,
        history: list[dict[str, str]],
        message: str,
    ) -> str:
        if not self._api_key:
            raise GeminiUnavailableError("Gemini API key is not configured")

        contents = [
            {
                "role": "model" if item["role"] == "assistant" else "user",
                "parts": [{"text": item["text"]}],
            }
            for item in history
        ]
        contents.append({"role": "user", "parts": [{"text": message}]})

        body = json.dumps(
            {
                "systemInstruction": {"parts": [{"text": system_instruction}]},
                "contents": contents,
                "generationConfig": {
                    "temperature": 0.4,
                    "maxOutputTokens": 900,
                },
            }
        ).encode("utf-8")
        request = Request(
            "https://generativelanguage.googleapis.com/v1beta/"
            f"models/{self._model}:generateContent",
            data=body,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self._api_key,
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=self._timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            if error.code == 429:
                raise GeminiRequestError(
                    "Gemini rate limit reached",
                    status_code=error.code,
                ) from None
            raise GeminiRequestError(
                f"Gemini returned HTTP {error.code}",
                status_code=error.code,
            ) from None
        except (
            URLError,
            TimeoutError,
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as error:
            raise GeminiRequestError("Gemini request failed") from error

        candidates = result.get("candidates", [])
        if not isinstance(candidates, list) or not candidates:
            raise GeminiRequestError("Gemini returned no response")
        candidate = candidates[0]
        if not isinstance(candidate, dict):
            raise GeminiRequestError("Gemini returned an invalid response")
        content = candidate.get("content")
        if not isinstance(content, dict):
            raise GeminiRequestError("Gemini returned an invalid response")
        parts = content.get("parts", [])
        if not isinstance(parts, list):
            raise GeminiRequestError("Gemini returned an invalid response")
        text = "\n".join(
            part["text"].strip()
            for part in parts
            if isinstance(part, dict)
            and isinstance(part.get("text"), str)
            and part["text"].strip()
        )
        if not text:
            raise GeminiRequestError("Gemini returned an empty response")
        return text
