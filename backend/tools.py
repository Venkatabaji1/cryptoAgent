import math
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any

import httpx


def _is_configured(key_name: str) -> str:
    val = os.getenv(key_name, "").strip()
    if not val or val.startswith("your_"):
        return ""
    return val


def fetch_crypto_news(symbol: str, limit: int = 5) -> dict[str, Any]:
    """
    Fetch real-time cryptocurrency news using Exa Search API (primary)
    or Cointelegraph live RSS feed (secondary when EXA_API_KEY is unset).
    Never returns static/mock data.
    """
    symbol = symbol.upper().strip()
    exa_key = _is_configured("EXA_API_KEY")

    if exa_key:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(
                "https://api.exa.ai/search",
                headers={
                    "x-api-key": exa_key,
                    "Content-Type": "application/json",
                },
                json={
                    "query": f"{symbol} cryptocurrency market news price trend analysis",
                    "type": "auto",
                    "numResults": limit,
                    "contents": {"text": {"maxCharacters": 700}},
                },
            )
            resp.raise_for_status()
            results = resp.json().get("results", [])
            if results:
                articles = [
                    {
                        "title": r.get("title") or f"{symbol} Market Update",
                        "url": r.get("url", ""),
                        "published_date": r.get("publishedDate", ""),
                        "summary": (r.get("text") or "")[:500].strip(),
                    }
                    for r in results
                ]
                return {"symbol": symbol, "articles": articles, "source": "Exa Search"}

    # Live public news via Cointelegraph RSS
    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
        resp = client.get("https://cointelegraph.com/rss")
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
        items = root.findall(".//item")

        parsed = []
        for item in items:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            desc_raw = item.findtext("description") or ""
            summary = re.sub(r"<[^>]+>", " ", desc_raw)
            summary = re.sub(r"\s+", " ", summary).strip()[:500]
            if title and link:
                parsed.append(
                    {
                        "title": title,
                        "url": link,
                        "published_date": pub_date,
                        "summary": summary,
                    }
                )

        matched = [
            a for a in parsed
            if symbol in (a["title"] + " " + a["summary"]).upper()
        ]
        articles = (matched if len(matched) >= 2 else parsed)[:limit]
        if not articles:
            raise RuntimeError(f"No live news articles found for {symbol}.")

        return {"symbol": symbol, "articles": articles, "source": "Cointelegraph Live RSS"}


def fetch_crypto_prices_60d(symbol: str) -> dict[str, Any]:
    """
    Fetch real last-60-day daily closing prices using Alpha Vantage (primary)
    or Binance public klines API (secondary when ALPHA_VANTAGE_API_KEY is unset).
    Never returns static/mock data.
    """
    symbol = symbol.upper().strip()
    av_key = _is_configured("ALPHA_VANTAGE_API_KEY")

    if av_key:
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(
                "https://www.alphavantage.co/query",
                params={
                    "function": "DIGITAL_CURRENCY_DAILY",
                    "symbol": symbol,
                    "market": "USD",
                    "apikey": av_key,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            ts = data.get("Time Series (Digital Currency Daily)")
            if ts:
                sorted_dates = sorted(ts.keys())[-60:]
                series = []
                for d in sorted_dates:
                    entry = ts[d]
                    close_val = (
                        entry.get("4. close")
                        or entry.get("4a. close (USD)")
                        or entry.get("4b. close (USD)")
                    )
                    if close_val is not None:
                        series.append({"date": d, "close": round(float(close_val), 4)})
                if len(series) >= 5:
                    return _build_price_payload(symbol, series, source="Alpha Vantage")

    # Live public 60-day daily candles via Binance
    with httpx.Client(timeout=15.0) as client:
        resp = client.get(
            "https://api.binance.com/api/v3/klines",
            params={"symbol": f"{symbol}USDT", "interval": "1d", "limit": 60},
        )
        resp.raise_for_status()
        rows = resp.json()
        series = [
            {
                "date": datetime.fromtimestamp(r[0] / 1000, tz=timezone.utc).date().isoformat(),
                "close": round(float(r[4]), 4),
            }
            for r in rows
            if len(r) >= 5 and float(r[4]) > 0
        ]
        if len(series) < 5:
            raise RuntimeError(f"Insufficient live price history returned for {symbol}.")
        return _build_price_payload(symbol, series, source="Binance Live")


def _build_price_payload(symbol: str, series: list[dict], source: str) -> dict[str, Any]:
    closes = [p["close"] for p in series]
    latest = closes[-1]
    start = closes[0]
    change_60d = ((latest - start) / start * 100.0) if start else 0.0
    sma_7 = sum(closes[-7:]) / min(7, len(closes))
    sma_20 = sum(closes[-20:]) / min(20, len(closes))
    high_60d = max(closes)
    low_60d = min(closes)

    returns = [
        (closes[i] - closes[i - 1]) / closes[i - 1]
        for i in range(1, len(closes))
        if closes[i - 1] > 0
    ]
    mean_ret = sum(returns) / len(returns) if returns else 0.0
    variance = sum((r - mean_ret) ** 2 for r in returns) / len(returns) if returns else 0.0
    volatility_pct = math.sqrt(variance) * 100.0

    return {
        "symbol": symbol,
        "series": series,
        "metrics": {
            "latest_close": round(latest, 4),
            "start_close_60d": round(start, 4),
            "change_60d_pct": round(change_60d, 2),
            "sma_7": round(sma_7, 4),
            "sma_20": round(sma_20, 4),
            "high_60d": round(high_60d, 4),
            "low_60d": round(low_60d, 4),
            "daily_volatility_pct": round(volatility_pct, 2),
        },
        "source": source,
    }
