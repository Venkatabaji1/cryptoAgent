# CryptoPulse AI

CryptoPulse AI is a full-stack, multi-agent cryptocurrency analysis and Retrieval-Augmented Generation (RAG) platform built with FastAPI, LangChain, Groq (Llama 3), Exa Search, Alpha Vantage, and React.

It orchestrates four specialized AI agents to analyze real-time news and 60-day historical price action, automatically indexes generated reports into a per-user RAG knowledge base, and provides JWT-authenticated access across dedicated frontend pages.

---

## Key Features

- 4-Agent LangChain + Groq Pipeline
  1. Customer Communicator — Extracts the target cryptocurrency ticker symbol (e.g., `BTC`, `ETH`, `SOL`) from natural-language queries.
  2. Cryptocurrency News Analyst — Analyzes real-time news articles alongside relevant context from the user's RAG Knowledge Base.
  3. Cryptocurrency Price Analyst — Evaluates 60-day daily closing prices, 7-day / 20-day SMAs, range highs/lows, and daily volatility.
  4. Cryptocurrency Report Writer — Synthesizes news, technicals, and prior research into an executive market outlook (`Bullish`, `Bearish`, or `Neutral`).
- Live Market Data (No Static Data)
  - News: Uses Exa Search API when `EXA_API_KEY` is configured, or Cointelegraph Live RSS as a live public feed.
  - Prices: Uses Alpha Vantage (`DIGITAL_CURRENCY_DAILY`) when `ALPHA_VANTAGE_API_KEY` is configured, or Binance Public Klines API for live 60-day daily closing prices.
- Per-User RAG Knowledge Base
  - Automatically indexes every generated analysis report.
  - Supports pasting research notes or uploading `.txt`, `.md`, `.csv`, and `.json` files.
  - Uses SQLite-backed TF-IDF cosine similarity retrieval and Groq Llama 3 synthesis with inline source citations.
- JWT Authentication & Middleware
  - PBKDF2-HMAC-SHA256 salted password hashing and HS256 JWT tokens.
  - `JWTAuthMiddleware` enforces authentication on protected `/api/` routes and injects `request.state.user`.
  - `RequestTimingMiddleware` attaches `X-Process-Time` headers, alongside CORS middleware.
- Multi-Page React Frontend
  - `/login` — Sign In / Create Account
  - `/` — Multi-Agent Analysis runner, 60-day SVG price chart, and live news sources
  - `/rag` — RAG Knowledge Base Q&A, note/file indexing, and document management
  - `/reports` — Saved Reports history

---

## Project Structure

```text
Crypto Agent/
├── .env.example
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

## Prerequisites

- Python 3.11+
- Node.js 18+ and npm
- Groq API Key — [Groq Console](https://console.groq.com/keys) (required for LLM agents and RAG synthesis)
- Exa API Key (optional) — [Exa Dashboard](https://dashboard.exa.ai/api-keys)
- Alpha Vantage API Key (optional) — [Alpha Vantage](https://www.alphavantage.co/support/#api-key)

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

---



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
