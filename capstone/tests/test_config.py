from studio.config import Settings


def test_secrets_are_hidden_and_empty_budget_uses_default(monkeypatch):
    for name in ("NEBIUS_API_KEY", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(name, f"secret-{name}")
    monkeypatch.setenv("BUDGET_CAP_USD", "")
    settings = Settings.from_env()
    assert "secret-" not in repr(settings)
    assert settings.budget_cap_usd == 0.50
