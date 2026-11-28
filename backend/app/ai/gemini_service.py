import asyncio
import logging
import os
from typing import Any, Dict, List, Optional

from app.core.config import settings

logger = logging.getLogger("scis.gemini")

try:
    from google import genai
    from google.genai import types
    GENAI_SDK_AVAILABLE = True
except ImportError:
    genai = None
    types = None
    GENAI_SDK_AVAILABLE = False


class GeminiServiceError(Exception):
    """Structured error raised when Gemini API cannot fulfill a request."""

    def __init__(self, code: str, message: str, http_status: int = 503):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status


def _get_api_key() -> str:
    return (settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY", "")).strip()


def _get_model_name() -> str:
    return (settings.GEMINI_MODEL or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")).strip()


def _sanitize_error_message(raw_msg: str) -> str:
    """Ensure API key never appears in any error string or log."""
    key = _get_api_key()
    msg = str(raw_msg or "")
    if key and key in msg:
        msg = msg.replace(key, "[REDACTED]")
    return msg


def _classify_api_error(exc: Exception) -> GeminiServiceError:
    msg = _sanitize_error_message(str(exc))
    lower = msg.lower()
    code_attr = getattr(exc, "code", None)

    if code_attr in (401, 403) or "api_key_invalid" in lower or "api key not valid" in lower or "invalid api key" in lower or "permission_denied" in lower:
        return GeminiServiceError(
            code="invalid_api_key",
            message="Gemini API key is invalid or unauthorized. Please verify GEMINI_API_KEY in backend/.env.",
            http_status=401,
        )
    if code_attr == 429 or "resource_exhausted" in lower or "quota" in lower or "rate limit" in lower:
        return GeminiServiceError(
            code="quota_exceeded",
            message="Gemini API quota or rate limit exceeded. Please retry later or check your Google AI Studio quota.",
            http_status=429,
        )
    if code_attr == 404 or "not found" in lower:
        return GeminiServiceError(
            code="model_not_found",
            message=f"Configured Gemini model '{_get_model_name()}' was not found or is unavailable.",
            http_status=400,
        )
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)) or "timeout" in lower or "timed out" in lower:
        return GeminiServiceError(
            code="timeout",
            message="Gemini API request timed out. Using local SCIS analytics fallback.",
            http_status=504,
        )
    return GeminiServiceError(
        code="service_unavailable",
        message="Gemini AI service is temporarily unavailable. Using local SCIS analytics fallback.",
        http_status=503,
    )


def get_gemini_status(verify_connectivity: bool = False) -> Dict[str, Any]:
    """Return Gemini configuration & readiness without leaking any secrets."""
    cfg = settings.validate_gemini_config()
    model = _get_model_name()

    if not GENAI_SDK_AVAILABLE:
        return {
            "configured": False,
            "sdk_installed": False,
            "provider": "google-genai",
            "model": model,
            "status": "sdk_missing",
            "message": "google-genai Python SDK is not installed.",
        }

    if not cfg["configured"]:
        return {
            "configured": False,
            "sdk_installed": True,
            "provider": "google-genai",
            "model": model,
            "status": cfg["status"],
            "message": cfg["message"],
        }

    if verify_connectivity:
        try:
            client = genai.Client(api_key=_get_api_key())
            client.models.get(model=model)
            return {
                "configured": True,
                "sdk_installed": True,
                "provider": "google-genai",
                "model": model,
                "status": "connected",
                "message": f"Connected to Google Gemini ({model}).",
            }
        except Exception as exc:
            err = _classify_api_error(exc)
            return {
                "configured": True,
                "sdk_installed": True,
                "provider": "google-genai",
                "model": model,
                "status": err.code,
                "message": err.message,
            }

    return {
        "configured": True,
        "sdk_installed": True,
        "provider": "google-genai",
        "model": model,
        "status": "ready",
        "message": f"Google Gemini ({model}) is configured and ready.",
    }


SYSTEM_INSTRUCTION = """You are the AI City Intelligence Commander for the Smart City Intelligence System (SCIS).
Your job is to assist authorized municipal operators and administrators using ONLY the real database telemetry provided in the context.

STRICT GROUNDING RULES:
1. NEVER invent or fabricate live sensor readings, AQI numbers, traffic counts, utility figures, or emergency incidents.
2. Only cite metrics, zone names, timestamps, and counts present in the provided SCIS DATABASE CONTEXT. If a metric is missing or has no records, state that clearly.
3. ALWAYS distinguish between SIMULATED sensor/telemetry data (marked [SIMULATED] or is_simulated=True) and REAL connected sensor data. Never present simulated data as live physical hardware telemetry.
4. Provide clear, structured Markdown with bullet points, comparison tables where helpful, and actionable municipal recommendations.
5. Keep responses concise, authoritative, and directly relevant to city operations."""


async def generate_city_response(
    prompt: str,
    db_context: str,
    history: Optional[List[Dict[str, str]]] = None,
    mode: str = "chat",
) -> Dict[str, Any]:
    """Call Google Gemini API with grounded SCIS database context and conversation history."""
    cfg = settings.validate_gemini_config()
    if not GENAI_SDK_AVAILABLE:
        raise GeminiServiceError("sdk_missing", "google-genai SDK is not installed.", 503)
    if not cfg["configured"]:
        raise GeminiServiceError(cfg["status"], cfg["message"], 503)

    api_key = _get_api_key()
    model_name = _get_model_name()
    timeout_s = float(getattr(settings, "GEMINI_TIMEOUT_SECONDS", 20.0) or 20.0)

    history_block = ""
    if history:
        recent = history[-6:]
        lines = []
        for msg in recent:
            role_label = "Operator" if msg.get("role") == "user" else "SCIS AI"
            content_preview = (msg.get("content") or "")[:500]
            lines.append(f"{role_label}: {content_preview}")
        history_block = "\nRECENT CONVERSATION HISTORY:\n" + "\n".join(lines) + "\n"

    full_prompt = (
        f"ANALYSIS MODE: {mode}\n"
        f"{history_block}\n"
        f"=== SCIS DATABASE CONTEXT (GROUND TRUTH) ===\n"
        f"{db_context}\n"
        f"=== END DATABASE CONTEXT ===\n\n"
        f"OPERATOR REQUEST:\n{prompt}"
    )

    def _sync_call() -> str:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=full_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.2,
                max_output_tokens=1500,
            ),
        )
        text = getattr(response, "text", None)
        if not text:
            raise GeminiServiceError(
                "empty_response",
                "Gemini returned an empty response.",
                502,
            )
        return text

    try:
        reply_text = await asyncio.wait_for(asyncio.to_thread(_sync_call), timeout=timeout_s)
        return {
            "text": reply_text,
            "provider": "gemini",
            "model": model_name,
        }
    except GeminiServiceError:
        raise
    except asyncio.TimeoutError as exc:
        logger.warning("Gemini API call timed out after %ss", timeout_s)
        raise GeminiServiceError(
            "timeout",
            f"Gemini API timed out after {timeout_s}s.",
            504,
        ) from exc
    except Exception as exc:
        err = _classify_api_error(exc)
        logger.warning("Gemini API error (%s): %s", err.code, err.message)
        raise err from exc
