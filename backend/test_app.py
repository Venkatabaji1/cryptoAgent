import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

# Use an isolated temporary database for tests
_tmp_dir = tempfile.TemporaryDirectory()
os.environ["CRYPTO_AGENT_DB"] = str(Path(_tmp_dir.name) / "test_crypto.db")
os.environ["JWT_SECRET"] = "test-secret-key-at-least-32-bytes-long"

from fastapi.testclient import TestClient  # noqa: E402
from main import app  # noqa: E402
from tools import fetch_crypto_news, fetch_crypto_prices_60d  # noqa: E402

client = TestClient(app)


class _FakeLLM:
    def invoke(self, messages):
        sys_msg = messages[0].content.lower()
        if "customer communicator" in sys_msg:
            return SimpleNamespace(content="Identified Bitcoin. SYMBOL: BTC")
        if "news analyst" in sys_msg:
            return SimpleNamespace(content="Live news indicates constructive institutional interest. Trend: up.")
        if "price analyst" in sys_msg:
            return SimpleNamespace(content="60-day price action shows steady support above the 20-day SMA. Trend: up.")
        if "report writer" in sys_msg:
            return SimpleNamespace(content="Overall BTC outlook is Bullish based on live news and 60-day price momentum.")
        return SimpleNamespace(content="Based on [1], BTC shows bullish momentum.")


def test_live_tools_and_api():
    # 1. Verify live crypto price & news tools fetch real data (no static fallback)
    prices = fetch_crypto_prices_60d("BTC")
    assert len(prices["series"]) == 60
    assert prices["metrics"]["latest_close"] > 0
    assert prices["source"] in {"Alpha Vantage", "Binance Live"}

    news = fetch_crypto_news("BTC", limit=3)
    assert len(news["articles"]) >= 1
    assert news["articles"][0]["url"].startswith("http")
    assert news["source"] in {"Exa Search", "Cointelegraph Live RSS"}

    # 2. Health & Auth Middleware check
    r = client.get("/api/health")
    assert r.status_code == 200
    assert "x-process-time" in r.headers
    assert r.json()["status"] == "ok"

    # Unauthenticated request to protected route should be rejected by JWTAuthMiddleware
    r = client.get("/api/reports")
    assert r.status_code == 401

    r = client.post(
        "/api/auth/register",
        json={"email": "alice@example.com", "name": "Alice", "password": "password123"},
    )
    assert r.status_code == 200
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Verify no static fallback when GROQ_API_KEY is missing
    os.environ.pop("GROQ_API_KEY", None)
    r = client.post("/api/analyze", json={"query": "Analyze Bitcoin"}, headers=headers)
    assert r.status_code == 503

    # 4. Run full 4-agent pipeline with live news/prices + mocked Groq LLM
    with patch("agents._get_llm", return_value=_FakeLLM()):
        r = client.post("/api/analyze", json={"query": "Analyze Bitcoin"}, headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert data["symbol"] == "BTC"
        assert len(data["price_series"]) == 60
        assert data["data_sources"]["prices"] in {"Alpha Vantage", "Binance Live"}
        assert data["data_sources"]["news"] in {"Exa Search", "Cointelegraph Live RSS"}
        report_id = data["id"]

    # 5. Saved reports & RAG
    r = client.get("/api/reports", headers=headers)
    assert r.status_code == 200
    assert len(r.json()["reports"]) == 1

    os.environ["GROQ_API_KEY"] = "test-groq-key"
    with patch("rag.ChatGroq", return_value=_FakeLLM()):
        r = client.post(
            "/api/rag/ask",
            json={"question": "What does my report say about BTC?", "symbol": "BTC"},
            headers=headers,
        )
        assert r.status_code == 200
        assert len(r.json()["sources"]) >= 1

    r = client.delete(f"/api/reports/{report_id}", headers=headers)
    assert r.status_code == 200

    print("ALL LIVE-DATA BACKEND TESTS PASSED")


if __name__ == "__main__":
    test_live_tools_and_api()
