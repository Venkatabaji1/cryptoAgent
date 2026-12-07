import json

from fastapi import APIRouter, Depends, HTTPException, status

from database import get_connection
from middleware.auth_middleware import get_current_user

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("")
def get_reports(current_user: dict = Depends(get_current_user)) -> dict:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, symbol, user_query, sentiment, final_report, used_demo_data, created_at
            FROM reports
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 50
            """,
            (current_user["id"],),
        ).fetchall()
        return {"reports": [dict(r) for r in rows]}
    finally:
        conn.close()


@router.get("/{report_id}")
def get_report_detail(
    report_id: int,
    current_user: dict = Depends(get_current_user),
) -> dict:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM reports WHERE id = ? AND user_id = ?",
            (report_id, current_user["id"]),
        ).fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    data = dict(row)
    data["price_series"] = json.loads(data.pop("price_series_json"))
    data["news_sources"] = json.loads(data.pop("news_sources_json"))
    data["used_demo_data"] = bool(data["used_demo_data"])
    return data


@router.delete("/{report_id}")
def delete_report(
    report_id: int,
    current_user: dict = Depends(get_current_user),
) -> dict:
    conn = get_connection()
    try:
        cur = conn.execute(
            "DELETE FROM reports WHERE id = ? AND user_id = ?",
            (report_id, current_user["id"]),
        )
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
        return {"deleted": True}
    finally:
        conn.close()
