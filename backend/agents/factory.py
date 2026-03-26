from __future__ import annotations

from browser_use.llm import ChatOpenAI, ChatAnthropic, ChatGoogle, BaseChatModel

from backend.config.settings import settings
from backend.core.exceptions import ProviderNotConfiguredError


_PROVIDER_CONFIG: dict[str, tuple[str, type, str]] = {
    "openai": ("openai_api_key", ChatOpenAI, "api_key"),
    "anthropic": ("anthropic_api_key", ChatAnthropic, "api_key"),
    "google": ("google_api_key", ChatGoogle, "api_key"),
}


def get_llm(model_name: str, provider: str) -> BaseChatModel:
    """Create a browser-use chat model for the given provider."""
    if provider not in _PROVIDER_CONFIG:
        raise ProviderNotConfiguredError(f"Unknown provider: {provider}")

    settings_attr, llm_class, key_param = _PROVIDER_CONFIG[provider]
    api_key = getattr(settings, settings_attr, "")

    if not api_key:
        raise ProviderNotConfiguredError(
            f"Provider '{provider}' not configured: {settings_attr} is empty"
        )

    return llm_class(model=model_name, **{key_param: api_key})  # type: ignore[call-arg, arg-type]


def get_available_providers() -> list[str]:
    """Return providers that have non-empty API keys configured."""
    available = []
    for provider, (settings_attr, _, _) in _PROVIDER_CONFIG.items():
        if getattr(settings, settings_attr, ""):
            available.append(provider)
    return available


def get_display_name(model_name: str, provider: str) -> str:
    """Return a human-readable display name."""
    return f"{model_name} ({provider})"
