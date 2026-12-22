import asyncio

from app.main import options


def test_invites_use_lan_ip_and_configured_port(monkeypatch):
    monkeypatch.delenv("PUBLIC_ORIGIN", raising=False)
    monkeypatch.setenv("LAN_IP", "192.168.1.42")
    monkeypatch.setenv("PUBLIC_PORT", "9090")
    assert asyncio.run(options())["inviteOrigin"] == "http://192.168.1.42:9090"


def test_explicit_origin_overrides_detected_ip(monkeypatch):
    monkeypatch.setenv("PUBLIC_ORIGIN", "http://192.168.1.99:8080/")
    monkeypatch.setenv("LAN_IP", "192.168.1.42")
    assert asyncio.run(options())["inviteOrigin"] == "http://192.168.1.99:8080"


def test_without_configuration_browser_origin_is_used(monkeypatch):
    monkeypatch.delenv("PUBLIC_ORIGIN", raising=False)
    monkeypatch.delenv("LAN_IP", raising=False)
    result = asyncio.run(options())
    assert result["inviteOrigin"] == ""
    assert "defaults" in result
    assert "OPENAI_API_KEY" not in result
