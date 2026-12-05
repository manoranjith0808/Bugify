"""Provider-agnostic JSON generation for Gemini and Anthropic."""

import json
from typing import Any

from app.config import settings


def generate_json(system: str, user: str) -> dict[str, Any]:
    """Generate a parsed JSON object using the configured real provider."""

    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is not configured")
    if not settings.llm_model:
        raise RuntimeError("LLM_MODEL is not configured")

    try:
        if settings.llm_provider.lower() == "gemini":
            from google import genai

            client = genai.Client(api_key=settings.llm_api_key)
            from google.genai import types

            response = client.models.generate_content(
                model=settings.llm_model,
                contents=f"{system}\n\n{user}",
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            text = response.text.strip()
            if text.startswith("```"):
                text = text.split("```", 2)[1]
                if text.startswith("json"):
                    text = text[4:].strip()
            return json.loads(text)

        if settings.llm_provider.lower() == "anthropic":
            import anthropic

            client = anthropic.Anthropic(api_key=settings.llm_api_key)
            response = client.messages.create(
                model=settings.llm_model,
                max_tokens=700,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            text = "".join(block.text for block in response.content if hasattr(block, "text"))
            return json.loads(text)
    except Exception:
        return {"action": "finish", "args": {}, "message_to_user": "The report is saved safely. AI processing was unavailable."}

    return {"action": "finish", "args": {}, "message_to_user": "The report is saved safely. AI processing was unavailable."}
