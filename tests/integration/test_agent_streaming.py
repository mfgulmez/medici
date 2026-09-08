import json
import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.dashboard.api import router
from src.dashboard.server import create_app


from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


def _get_authenticated_client():
    with patch.dict(os.environ, {"DASHBOARD_PASSWORD": "SuperSecretPassword123!"}):
        app = create_app(router)
        storage = SQLiteAdapter(":memory:")
        app.state.storage = storage
        client = TestClient(app)
        login_res = client.post(
            "/api/v1/auth/login", json={"password": "SuperSecretPassword123!"}
        )
        assert login_res.status_code == 200
        return client, app, storage


def test_agent_chat_unauthenticated_rejected():
    app = create_app(router)
    client = TestClient(app)

    response = client.post(
        "/api/agent/chat",
        json={"messages": [{"role": "user", "content": "Merhaba"}]},
    )
    assert response.status_code == 401


def test_agent_chat_streaming_greeting():
    client, app, storage = _get_authenticated_client()

    response = client.post(
        "/api/agent/chat",
        json={
            "messages": [
                {"role": "user", "content": "Merhaba, bana nasıl yardımcı olabilirsin?"}
            ]
        },
    )
    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]

    content = response.text
    lines = [line.strip() for line in content.split("\n") if line.strip()]

    # Verify Vercel AI SDK text protocol chunks
    text_chunks = [l for l in lines if l.startswith('0:')]
    finish_chunks = [l for l in lines if l.startswith('d:')]

    assert len(text_chunks) > 0
    assert len(finish_chunks) == 1
    assert '{"finishReason": "stop"}' in finish_chunks[0]

    # Verify decoded content mentions Medici
    full_text = "".join([json.loads(c[2:]) for c in text_chunks])
    assert "Medici" in full_text


def test_agent_chat_stock_analysis_tool_calling():
    client, app, storage = _get_authenticated_client()

    response = client.post(
        "/api/agent/chat",
        json={
            "messages": [
                {"role": "user", "content": "THYAO için teknik analiz raporu ver"}
            ],
            "context_ticker": "THYAO",
        },
    )
    assert response.status_code == 200

    content = response.text
    lines = [line.strip() for line in content.split("\n") if line.strip()]

    # Verify tool call chunk (type 2)
    tool_chunks = [l for l in lines if l.startswith('2:')]
    assert len(tool_chunks) == 1

    tool_payload = json.loads(tool_chunks[0][2:])
    assert isinstance(tool_payload, list)
    assert tool_payload[0]["toolName"] == "get_stock_analysis"
    assert tool_payload[0]["args"]["ticker"] == "THYAO"

    # Verify text tokens and synthesis
    text_chunks = [l for l in lines if l.startswith('0:')]
    full_text = "".join([json.loads(c[2:]) for c in text_chunks])
    assert "THYAO" in full_text
    assert "RSI" in full_text
    assert "ATR" in full_text

    # Verify finish chunk
    finish_chunks = [l for l in lines if l.startswith('d:')]
    assert len(finish_chunks) == 1
    assert json.loads(finish_chunks[0][2:]) == {"finishReason": "stop"}


def test_agent_chat_portfolio_allocation_tool_calling():
    client, app, storage = _get_authenticated_client()

    response = client.post(
        "/api/agent/chat",
        json={
            "messages": [
                {"role": "user", "content": "Portföyümün varlık dağılımı ve nakit durumu nedir?"}
            ]
        },
    )
    assert response.status_code == 200

    content = response.text
    lines = [line.strip() for line in content.split("\n") if line.strip()]

    # Verify tool call chunk (type 2)
    tool_chunks = [l for l in lines if l.startswith('2:')]
    assert len(tool_chunks) == 1

    tool_payload = json.loads(tool_chunks[0][2:])
    assert tool_payload[0]["toolName"] == "get_portfolio_allocation"

    # Verify synthesized portfolio report
    text_chunks = [l for l in lines if l.startswith('0:')]
    full_text = "".join([json.loads(c[2:]) for c in text_chunks])
    assert "Portföy" in full_text

    finish_chunks = [l for l in lines if l.startswith('d:')]
    assert len(finish_chunks) == 1


def test_agent_chat_quick_backtest_tool_calling():
    client, app, storage = _get_authenticated_client()

    response = client.post(
        "/api/agent/chat",
        json={
            "messages": [
                {"role": "user", "content": "BIMAS için 30 günlük hızlı backtest çalıştır"}
            ],
            "context_ticker": "BIMAS",
        },
    )
    assert response.status_code == 200

    content = response.text
    lines = [line.strip() for line in content.split("\n") if line.strip()]

    tool_chunks = [l for l in lines if l.startswith('2:')]
    assert len(tool_chunks) == 1

    tool_payload = json.loads(tool_chunks[0][2:])
    assert tool_payload[0]["toolName"] == "run_quick_backtest"
    assert tool_payload[0]["args"]["ticker"] == "BIMAS"
    assert tool_payload[0]["args"]["days"] == 30

    text_chunks = [l for l in lines if l.startswith('0:')]
    full_text = "".join([json.loads(c[2:]) for c in text_chunks])
    assert "Backtest Özeti" in full_text
    assert "Sharpe" in full_text


def test_agent_chat_quota_rate_limiting():
    from src.core.models import SubscriptionStatus, User, UserTier
    from src.dashboard.deps import get_authenticated_user

    client, app, storage = _get_authenticated_client()

    # Override get_authenticated_user with a Free tier user
    free_user = User(
        id="usr_free_test",
        email="free@medici.test",
        password_hash="",
        name="Free Explorer",
        tier=UserTier.FREE,
        subscription_status=SubscriptionStatus.ACTIVE,
    )
    storage.create_user(free_user)

    app.dependency_overrides[get_authenticated_user] = lambda: free_user

    try:
        # Free tier has daily_ai_chat_quota = 5
        for i in range(5):
            res = client.post(
                "/api/agent/chat",
                json={"messages": [{"role": "user", "content": f"Test {i}"}]},
            )
            assert res.status_code == 200, f"Call {i+1} failed with {res.status_code}: {res.text}"

        # 6th call should be blocked with 429
        blocked_res = client.post(
            "/api/agent/chat",
            json={"messages": [{"role": "user", "content": "Test 6"}]},
        )
        assert blocked_res.status_code == 429
        detail = blocked_res.json()["detail"]
        assert detail["code"] == "TIER_QUOTA_EXCEEDED"
        assert detail["quota_key"] == "daily_ai_chat"
        assert detail["limit"] == 5

    finally:
        app.dependency_overrides.pop(get_authenticated_user, None)
