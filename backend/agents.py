import os
import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from rag import retrieve_relevant_chunks
from tools import fetch_crypto_news, fetch_crypto_prices_60d


def _get_llm() -> ChatGroq:
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not groq_key or groq_key.startswith("your_"):
        raise RuntimeError(
            "GROQ_API_KEY is required for dynamic multi-agent analysis. "
            "Please add your Groq API key to .env."
        )
    model_name = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    return ChatGroq(api_key=groq_key, model=model_name, temperature=0.25)


def _infer_sentiment(text: str, change_60d_pct: float) -> str:
    lower = text.lower()
    if "bullish" in lower or "upward" in lower or "uptrend" in lower:
        return "Bullish"
    if "bearish" in lower or "downward" in lower or "downtrend" in lower:
        return "Bearish"
    if change_60d_pct > 3.0:
        return "Bullish"
    if change_60d_pct < -3.0:
        return "Bearish"
    return "Neutral"


def run_crypto_analysis_pipeline(user_id: int, user_query: str) -> dict[str, Any]:
    """
    Execute the 4-agent LangChain + Groq pipeline using live data only:
    1. Customer Communicator -> identifies cryptocurrency symbol
    2. Cryptocurrency News Analyst -> live Exa/CryptoCompare news + RAG context
    3. Cryptocurrency Price Analyst -> live Alpha Vantage/CryptoCompare 60-day closing prices
    4. Cryptocurrency Report Writer -> final synthesized report
    """
    llm = _get_llm()

    # Agent 1: Customer Communicator
    comm_resp = llm.invoke([
        SystemMessage(
            content=(
                "You are a Senior Cryptocurrency Customer Communicator. "
                "Identify the exact cryptocurrency ticker symbol (e.g., BTC, ETH, SOL) "
                "from the user's request. Reply with a short sentence stating the symbol, "
                "and end with `SYMBOL: <TICKER>`."
            )
        ),
        HumanMessage(content=user_query),
    ])
    communicator_output = comm_resp.content.strip()
    match = re.search(r"SYMBOL:\s*([A-Za-z]{2,10})", communicator_output)
    if not match:
        raise RuntimeError(
            f"Customer Communicator could not identify a valid ticker symbol from: {user_query}"
        )
    symbol = match.group(1).upper()

    # Fetch Live Tool Data & RAG Context
    news_data = fetch_crypto_news(symbol)
    price_data = fetch_crypto_prices_60d(symbol)
    rag_chunks = retrieve_relevant_chunks(
        user_id=user_id,
        query=f"{symbol} {user_query}",
        top_k=3,
        symbol=symbol,
    )
    rag_summary = "\n".join(
        f"- [{c['title']}]: {c['content']}" for c in rag_chunks
    ) or "No prior knowledge base notes found."

    articles_text = "\n".join(
        f"- {a['title']} ({a['published_date']}): {a['summary']}"
        for a in news_data["articles"]
    )
    m = price_data["metrics"]
    price_summary = (
        f"Symbol: {symbol}\n"
        f"Latest Close: ${m['latest_close']}\n"
        f"60-Day Start Close: ${m['start_close_60d']}\n"
        f"60-Day Change: {m['change_60d_pct']}%\n"
        f"7-Day SMA: ${m['sma_7']} | 20-Day SMA: ${m['sma_20']}\n"
        f"60-Day High: ${m['high_60d']} | 60-Day Low: ${m['low_60d']}\n"
        f"Daily Volatility: {m['daily_volatility_pct']}%"
    )

    # Agent 2: Cryptocurrency News Analyst
    news_resp = llm.invoke([
        SystemMessage(
            content=(
                "You are a Cryptocurrency News Analyst. Analyze the latest live news articles and "
                "any relevant prior Knowledge Base notes. Write a concise one-paragraph analysis "
                "ending with a clear market trend prediction (up, down, or neutral)."
            )
        ),
        HumanMessage(
            content=(
                f"Cryptocurrency: {symbol}\n\nLatest News ({news_data['source']}):\n{articles_text}\n\n"
                f"Knowledge Base Context:\n{rag_summary}"
            )
        ),
    ])
    news_analysis = news_resp.content.strip()

    # Agent 3: Cryptocurrency Price Analyst
    price_resp = llm.invoke([
        SystemMessage(
            content=(
                "You are a Cryptocurrency Price Analyst specializing in technical analysis. "
                "Analyze the live 60-day historical price metrics and moving averages. Write a concise "
                "one-paragraph technical report with a clear market trend prediction (up, down, or neutral)."
            )
        ),
        HumanMessage(content=f"Data Source: {price_data['source']}\n{price_summary}"),
    ])
    price_analysis = price_resp.content.strip()

    # Agent 4: Cryptocurrency Report Writer
    final_resp = llm.invoke([
        SystemMessage(
            content=(
                "You are a Cryptocurrency Report Writer. Synthesize the News Analyst's report, "
                "the Price Analyst's technical report, and any Knowledge Base context into one "
                "comprehensive, executive paragraph summarizing the market outlook and prediction "
                "(explicitly state Bullish, Bearish, or Neutral)."
            )
        ),
        HumanMessage(
            content=(
                f"Symbol: {symbol}\n\nNews Analysis:\n{news_analysis}\n\n"
                f"Price Analysis:\n{price_analysis}\n\n"
                f"Knowledge Base Context:\n{rag_summary}"
            )
        ),
    ])
    final_report = final_resp.content.strip()

    sentiment = _infer_sentiment(final_report, m["change_60d_pct"])

    return {
        "symbol": symbol,
        "user_query": user_query,
        "communicator_output": communicator_output,
        "news_analysis": news_analysis,
        "price_analysis": price_analysis,
        "final_report": final_report,
        "sentiment": sentiment,
        "price_series": price_data["series"],
        "price_metrics": price_data["metrics"],
        "news_sources": news_data["articles"],
        "rag_sources_used": rag_chunks,
        "data_sources": {
            "news": news_data["source"],
            "prices": price_data["source"],
            "llm": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        },
    }
