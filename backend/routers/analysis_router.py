import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from agents import run_crypto_analysis_pipeline
from database import get_connection
from middleware.auth_middleware import get_current_user
from rag import index_document

router = APIRouter(prefix="/api", tags=["analysis"])


class AnalyzeRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)


@router.post("/analyze")
def analyze_crypto(
    payload: AnalyzeRequest,
    current_user: dict = Depends(get_current_user),
) -> dict:
    try:
        result = run_crypto_analysis_pipeline(
            user_id=current_user["id"],
            user_query=payload.query.strip(),
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Live data or LLM request failed: {exc}",
        ) from exc

    now = datetime.now(timezone.utc).isoformat()

    conn = get_connection()
    try:
        cur = conn.execute(
            """
            INSERT INTO reports (
                user_id, symbol, user_query, communicator_output, news_analysis,
                price_analysis, final_report, sentiment, price_series_json,
                news_sources_json, used_demo_data, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (
                current_user["id"],
                result["symbol"],
                result["user_query"],
                result["communicator_output"],
                result["news_analysis"],
                result["price_analysis"],
                result["final_report"],
                result["sentiment"],
                json.dumps(result["price_series"]),
                json.dumps(result["news_sources"]),
                now,
            ),
        )
        conn.commit()
        report_id = cur.lastrowid
    finally:
        conn.close()

    rag_content = (
        f"Crypto Analysis Report for {result['symbol']} ({now[:10]})\n"
        f"Sentiment: {result['sentiment']}\n"
        f"News Analysis: {result['news_analysis']}\n"
        f"Price Analysis: {result['price_analysis']}\n"
        f"Final Report: {result['final_report']}"
    )
    index_document(
        user_id=current_user["id"],
        title=f"{result['symbol']} Analysis Report ({now[:10]})",
        content=rag_content,
        doc_type="report",
        symbol=result["symbol"],
    )

    result["id"] = report_id
    result["created_at"] = now
    return result
