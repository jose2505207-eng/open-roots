import os

import pytest
from openroots_api.config import ConfigurationError, Environment, Settings, load_settings


def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings must come only from our controlled values, not the host env/.env."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for var in list(os.environ):
        if var.startswith("OPENROOTS_"):
            monkeypatch.delenv(var)


def test_development_defaults_load(monkeypatch: pytest.MonkeyPatch) -> None:
    _clean_env(monkeypatch)
    settings = load_settings()
    assert settings.environment is Environment.DEVELOPMENT
    assert settings.api_port == 8000


def test_secrets_never_appear_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    _clean_env(monkeypatch)
    settings = Settings()
    text = repr(settings) + str(settings)
    assert "dev-insecure-secret-change-me" not in text
    assert "openroots-dev-secret" not in text


def test_production_rejects_insecure_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    _clean_env(monkeypatch)
    monkeypatch.setenv("OPENROOTS_ENVIRONMENT", "production")
    with pytest.raises(ConfigurationError) as excinfo:
        load_settings()
    message = str(excinfo.value)
    assert "OPENROOTS_SECRET_KEY" in message
    assert "OPENROOTS_DATABASE_URL" in message


def test_invalid_values_fail_with_clear_message(monkeypatch: pytest.MonkeyPatch) -> None:
    _clean_env(monkeypatch)
    monkeypatch.setenv("OPENROOTS_API_PORT", "not-a-port")
    with pytest.raises(ConfigurationError) as excinfo:
        load_settings()
    assert "Invalid Open Roots configuration" in str(excinfo.value)


def test_log_level_validated(monkeypatch: pytest.MonkeyPatch) -> None:
    _clean_env(monkeypatch)
    monkeypatch.setenv("OPENROOTS_LOG_LEVEL", "LOUD")
    with pytest.raises(ConfigurationError):
        load_settings()
