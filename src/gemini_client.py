"""Gemini API client wrapper."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from build_prompt import PromptBundle
from config import GeminiSettings, load_gemini_settings


@dataclass
class GeminiClient:
    settings: GeminiSettings

    def __post_init__(self) -> None:
        try:
            from google import genai
            from google.genai import types
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "Missing dependency 'google-genai'. Install requirements first."
            ) from exc

        self._types = types
        try:
            self._client = genai.Client(api_key=self.settings.api_key)
        except Exception as exc:  # pragma: no cover - SDK/network init path
            raise RuntimeError(f"Failed to initialize Gemini client: {exc}") from exc

    @classmethod
    def from_env(cls) -> "GeminiClient":
        return cls(settings=load_gemini_settings())

    def _build_config(
        self,
        system_prompt: str,
        force_json_mime: bool = True,
    ) -> Any:
        kwargs: dict[str, Any] = {
            "system_instruction": system_prompt,
            "temperature": self.settings.temperature,
            "max_output_tokens": self.settings.max_output_tokens,
        }
        if force_json_mime:
            kwargs["response_mime_type"] = "application/json"
        return self._types.GenerateContentConfig(**kwargs)

    def _extract_text(self, response: Any) -> str:
        direct_text = getattr(response, "text", None)
        if isinstance(direct_text, str) and direct_text.strip():
            return direct_text.strip()

        candidates = getattr(response, "candidates", None)
        if not isinstance(candidates, list):
            return ""

        parts: list[str] = []
        for candidate in candidates:
            content = getattr(candidate, "content", None)
            if content is None:
                continue
            content_parts = getattr(content, "parts", None)
            if not isinstance(content_parts, list):
                continue
            for part in content_parts:
                text_value = getattr(part, "text", None)
                if isinstance(text_value, str) and text_value.strip():
                    parts.append(text_value.strip())
        return "\n".join(parts).strip()

    def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        config = self._build_config(system_prompt=system_prompt, force_json_mime=True)

        try:
            response = self._client.models.generate_content(
                model=self.settings.model,
                contents=user_prompt,
                config=config,
            )
        except Exception as first_exc:  # pragma: no cover - SDK/network path
            # Retry once without response_mime_type for compatibility.
            fallback_config = self._build_config(
                system_prompt=system_prompt,
                force_json_mime=False,
            )
            try:
                response = self._client.models.generate_content(
                    model=self.settings.model,
                    contents=user_prompt,
                    config=fallback_config,
                )
            except Exception as second_exc:
                raise RuntimeError(
                    f"Gemini API request failed. first_error={first_exc}; second_error={second_exc}"
                ) from second_exc

        text = self._extract_text(response)
        if not text:
            raise RuntimeError("Gemini API returned an empty response text.")
        return text

    def generate_from_bundle(self, bundle: PromptBundle) -> str:
        return self.generate_text(
            system_prompt=bundle.system_prompt,
            user_prompt=bundle.user_prompt,
        )
