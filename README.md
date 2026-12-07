# CryptoPulse AI — Multi-Agent LLM & RAG Cryptocurrency Analyst

CryptoPulse AI is a full-stack Python, LLM, and Retrieval-Augmented Generation (RAG) application that automates cryptocurrency market research. It orchestrates four specialized LangChain + Groq (Llama 3) agents over live market data and indexes every generated report alongside user-uploaded research into a per-user RAG knowledge base.

---

## Core Engineering Highlights

### 1. Python Backend Engineering
- Modular FastAPI Architecture: Clean separation across `backend/routers/` (auth, analysis, reports, RAG), `backend/middleware/` (`JWTAuthMiddleware`, `RequestTimingMiddleware`, CORS), and `backend/database.py` (SQLite with parameterized queries and foreign-key cascades).
- Security & Authentication: PBKDF2-HMAC-SHA256 salted password hashing and HS256 JWT tokens enforced at the middleware layer (`request.state.user`).
- Live Market Data Ingestion: Real-time HTTP/RSS clients (`httpx`, `xml.etree.ElementTree`) fetching Exa Search / Cointelegraph Live RSS news and Alpha Vantage / Binance 60-day daily OHLCV closing prices, plus quantitative calculations (7-day/20-day SMAs, 60-day return, daily volatility).
- Automated Integration Testing: End-to-end `TestClient` suite in `backend/test_app.py` verifying middleware auth enforcement, live data ingestion, multi-agent execution, and RAG retrieval.

### 2. Multi-Agent LLM Orchestration (LangChain + Groq Llama 3)
Four specialized LLM agents collaborate sequentially in `backend/agents.py`:
1. Customer Communicator — Parses natural-language queries to identify the target cryptocurrency ticker symbol (e.g., `BTC`, `ETH`, `SOL`).
2. Cryptocurrency News Analyst — Evaluates live news articles combined with historical context retrieved from the user's RAG Knowledge Base.
3. Cryptocurrency Price Analyst — Interprets 60-day historical closing prices, moving averages, and volatility metrics.
4. Cryptocurrency Report Writer — Synthesizes news sentiment, technical indicators, and RAG context into an executive outlook (`Bullish`, `Bearish`, or `Neutral`).

### 3. End-to-End RAG Pipeline
Implemented from scratch in `backend/rag.py` with SQLite persistence:
- Document Ingestion & Chunking: Accepts pasted notes, uploaded `.txt`/`.md`/`.csv`/`.json` files, and auto-indexed analysis reports, splitting them into overlapping word-boundary chunks.
- Indexing & Retrieval: Computes term frequencies and IDF-weighted cosine similarity across the user's corpus with ticker-symbol boosting to surface top-k relevant chunks.
- Grounded Generation: Injects retrieved context into Groq Llama 3 prompts to answer user questions with inline source citations (`[1]`, `[2]`).

---

## Multi-Page React Frontend

- `/login` — Sign In and Create Account
- `/` — Multi-Agent Analysis runner, 60-day SVG price chart, and live news sources
- `/rag` — RAG Knowledge Base Q&A with citations, note editor, file upload, and document manager
- `/reports` — Saved Reports history

---

## Project Structure

```text
Crypto Agent/
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── main.py                       # FastAPI app entrypoint & /api/health
│   ├── auth.py                       # PBKDF2 password hashing & JWT helpers
│   ├── database.py                   # SQLite schema & connection management
│   ├── agents.py                     # 4-agent LangChain + Groq pipeline
│   ├── tools.py                      # Live Exa/RSS news & Alpha Vantage/Binance price tools
│   ├── rag.py                        # Chunking, TF-IDF retrieval, and RAG Q&A
│   ├── test_app.py                   # Integration test suite
│   ├── requirements.txt
│   ├── middleware/
│   │   ├── auth_middleware.py        # JWTAuthMiddleware & get_current_user
│   │   └── setup.py                  # CORS, auth, and request timing registration
│   └── routers/
│       ├── auth_router.py            # /api/auth/ routes
│       ├── analysis_router.py        # /api/analyze route
│       ├── reports_router.py         # /api/reports/ routes
│       └── rag_router.py             # /api/rag/ routes
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx                   # React Router routes & protected shell
        ├── api.js                    # Authenticated API client
        ├── components/
        │   ├── AuthPage.jsx
        │   ├── Navbar.jsx
        │   └── PriceChart.jsx
        └── pages/
            ├── AnalysisPage.jsx
            ├── RagPage.jsx
            └── ReportsPage.jsx
```

---



## Setup & Running Locally

### 1. Configure Environment Variables

Copy `.env.example` to `.env` in the project root:

```powershell
Copy-Item .env.example .env
```

Update `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
EXA_API_KEY=your_exa_api_key_here
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_api_key_here
JWT_SECRET=replace-with-a-32-char-random-secret
GROQ_MODEL=llama-3.3-70b-versatile
```

### 2. Backend Setup & Start

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe main:app --reload --port 8000
```

### 3. Frontend Setup & Start

```powershell
cd frontend
npm install
npm run dev
```



## API Overview

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Public | Service status and configured API key flags |
| `POST` | `/api/auth/register` | Public | Register a new user and return JWT |
| `POST` | `/api/auth/login` | Public | Authenticate user and return JWT |
| `GET` | `/api/auth/me` | Bearer | Get current authenticated user |
| `POST` | `/api/analyze` | Bearer | Run 4-agent analysis and auto-index report |
| `GET` | `/api/reports` | Bearer | List saved reports for current user |
| `GET` | `/api/reports/{id}` | Bearer | Retrieve full report and 60-day price series |
| `DELETE` | `/api/reports/{id}` | Bearer | Delete a saved report |
| `GET` | `/api/rag/documents` | Bearer | List indexed RAG documents |
| `POST` | `/api/rag/documents` | Bearer | Index a text/markdown research note |
| `POST` | `/api/rag/upload` | Bearer | Upload and index a UTF-8 file |
| `DELETE` | `/api/rag/documents/{id}` | Bearer | Delete an indexed RAG document |
| `POST` | `/api/rag/ask` | Bearer | Ask a grounded question against the RAG store |
