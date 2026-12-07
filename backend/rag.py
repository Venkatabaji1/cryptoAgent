import json
import math
import os
import re
from collections import Counter
from datetime import datetime, timezone
from typing import Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from database import get_connection

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he",
    "in", "is", "it", "its", "of", "on", "that", "the", "to", "was", "were", "will",
    "with", "this", "these", "those", "or", "but", "not", "can", "could", "should",
    "would", "about", "into", "over", "after", "before", "between", "such", "their",
}


def tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    words = cleaned.split(" ")
    if len(words) <= 80:
        return [cleaned]

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for word in words:
        current.append(word)
        current_len += len(word) + 1
        if current_len >= chunk_size:
            chunks.append(" ".join(current))
            overlap_words = max(1, overlap // 6)
            current = current[-overlap_words:]
            current_len = sum(len(w) + 1 for w in current)
    if current:
        tail = " ".join(current)
        if not chunks or tail != chunks[-1]:
            chunks.append(tail)
    return chunks


def index_document(
    user_id: int,
    title: str,
    content: str,
    doc_type: str = "note",
    symbol: Optional[str] = None,
) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    chunks = chunk_text(content)
    conn = get_connection()
    try:
        cur = conn.execute(
            """
            INSERT INTO rag_documents (user_id, title, doc_type, symbol, content, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, title, doc_type, symbol.upper() if symbol else None, content, now),
        )
        doc_id = cur.lastrowid

        for idx, chunk in enumerate(chunks):
            tf = dict(Counter(tokenize(chunk)))
            conn.execute(
                """
                INSERT INTO rag_chunks (document_id, user_id, chunk_index, content, term_freq_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (doc_id, user_id, idx, chunk, json.dumps(tf)),
            )
        conn.commit()
        return {
            "id": doc_id,
            "title": title,
            "doc_type": doc_type,
            "symbol": symbol.upper() if symbol else None,
            "chunk_count": len(chunks),
            "created_at": now,
        }
    finally:
        conn.close()


def list_documents(user_id: int) -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT d.id, d.title, d.doc_type, d.symbol, d.created_at,
                   LENGTH(d.content) AS char_count,
                   COUNT(c.id) AS chunk_count
            FROM rag_documents d
            LEFT JOIN rag_chunks c ON c.document_id = d.id
            WHERE d.user_id = ?
            GROUP BY d.id
            ORDER BY d.id DESC
            """,
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def delete_document(user_id: int, doc_id: int) -> bool:
    conn = get_connection()
    try:
        cur = conn.execute(
            "DELETE FROM rag_documents WHERE id = ? AND user_id = ?",
            (doc_id, user_id),
        )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def retrieve_relevant_chunks(
    user_id: int,
    query: str,
    top_k: int = 5,
    symbol: Optional[str] = None,
) -> list[dict]:
    query_tokens = tokenize(query)
    if not query_tokens:
        return []

    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT c.id, c.document_id, c.chunk_index, c.content, c.term_freq_json,
                   d.title, d.doc_type, d.symbol, d.created_at
            FROM rag_chunks c
            JOIN rag_documents d ON d.id = c.document_id
            WHERE c.user_id = ?
            """,
            (user_id,),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return []

    num_docs = len(rows)
    df: Counter[str] = Counter()
    parsed_tfs: list[dict[str, int]] = []
    for row in rows:
        tf = json.loads(row["term_freq_json"])
        parsed_tfs.append(tf)
        for term in tf:
            df[term] += 1

    def idf(term: str) -> float:
        return math.log((1 + num_docs) / (1 + df.get(term, 0))) + 1.0

    q_tf = Counter(query_tokens)
    q_vec = {t: (1 + math.log(freq)) * idf(t) for t, freq in q_tf.items()}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    scored: list[dict] = []
    target_symbol = symbol.upper() if symbol else None
    for row, tf in zip(rows, parsed_tfs):
        if not tf:
            continue
        d_vec = {t: (1 + math.log(freq)) * idf(t) for t, freq in tf.items()}
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
        dot = sum(q_vec[t] * d_vec[t] for t in q_vec if t in d_vec)
        score = dot / (q_norm * d_norm)
        if target_symbol and row["symbol"] == target_symbol:
            score += 0.12
        if score > 0.02:
            scored.append(
                {
                    "chunk_id": row["id"],
                    "document_id": row["document_id"],
                    "title": row["title"],
                    "doc_type": row["doc_type"],
                    "symbol": row["symbol"],
                    "content": row["content"],
                    "score": round(float(score), 4),
                    "created_at": row["created_at"],
                }
            )

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]


def answer_with_rag(user_id: int, question: str, symbol: Optional[str] = None) -> dict:
    matches = retrieve_relevant_chunks(user_id=user_id, query=question, top_k=5, symbol=symbol)
    if not matches:
        return {
            "answer": (
                "No relevant documents or past reports were found in your Knowledge Base. "
                "Run a crypto analysis or upload research notes first."
            ),
            "sources": [],
            "used_llm": False,
        }

    context_blocks = [
        f"[{idx + 1}] Title: {m['title']} (Type: {m['doc_type']}, Score: {m['score']})\n{m['content']}"
        for idx, m in enumerate(matches)
    ]
    context_text = "\n\n".join(context_blocks)

    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if not groq_key or groq_key.startswith("your_"):
        raise RuntimeError(
            "GROQ_API_KEY is required for RAG question answering. "
            "Please add your Groq API key to .env."
        )

    model_name = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    llm = ChatGroq(api_key=groq_key, model=model_name, temperature=0.2)
    messages = [
        SystemMessage(
            content=(
                "You are a cryptocurrency research assistant. Answer the user's question "
                "using ONLY the provided Knowledge Base context. Cite sources using [1], [2], etc. "
                "Be concise, accurate, and clear about uncertainty."
            )
        ),
        HumanMessage(
            content=f"Context:\n{context_text}\n\nQuestion: {question}"
        ),
    ]
    response = llm.invoke(messages)
    return {
        "answer": response.content,
        "sources": matches,
        "used_llm": True,
    }
