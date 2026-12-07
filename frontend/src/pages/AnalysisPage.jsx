import React, { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { Newspaper, Send, Sparkles } from 'lucide-react';
import { api } from '../api';
import PriceChart from '../components/PriceChart';

const QUICK_SYMBOLS = ['BTC', 'ETH', 'SOL', 'ADA', 'XRP', 'DOGE'];

export default function AnalysisPage({ onReportCreated }) {
  const location = useLocation();
  const [query, setQuery] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState('');
  const [currentReport, setCurrentReport] = useState(location.state?.report || null);

  useEffect(() => {
    if (location.state?.report) {
      setCurrentReport(location.state.report);
    }
  }, [location.state]);

  const handleRunAnalysis = async (inputQuery) => {
    const q = (inputQuery ?? query).trim();
    if (!q) return;
    setAnalyzing(true);
    setAnalysisError('');
    try {
      const result = await api.analyze(q);
      setCurrentReport(result);
      onReportCreated?.();
    } catch (err) {
      setAnalysisError(err.message);
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="stack">
      <section className="card">
        <div className="section-title">
          <Sparkles size={18} />
          <h2>Run 4-Agent Cryptocurrency Analysis</h2>
        </div>
        <p className="muted">
          Ask about any cryptocurrency (e.g. &ldquo;Analyze Bitcoin&rdquo; or &ldquo;SOL&rdquo;).
          Customer Communicator, News Analyst, Price Analyst, and Report Writer will collaborate
          and auto-index the report into your RAG Knowledge Base.
        </p>

        <form
          className="query-bar"
          onSubmit={(e) => {
            e.preventDefault();
            handleRunAnalysis();
          }}
        >
          <input
            type="text"
            placeholder="Enter a crypto symbol or question (e.g., Analyze Bitcoin market trend)..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button type="submit" className="btn-primary" disabled={analyzing}>
            <Send size={16} />
            {analyzing ? 'Agents Running...' : 'Run Analysis'}
          </button>
        </form>

        <div className="quick-picks">
          <span className="muted">Quick pick:</span>
          {QUICK_SYMBOLS.map((sym) => (
            <button
              key={sym}
              type="button"
              className="chip"
              disabled={analyzing}
              onClick={() => {
                setQuery(`Analyze ${sym}`);
                handleRunAnalysis(`Analyze ${sym}`);
              }}
            >
              {sym}
            </button>
          ))}
        </div>

        {analysisError && <div className="error-banner">{analysisError}</div>}
      </section>

      {currentReport && (
        <div className="stack">
          <section className="card highlight-card">
            <div className="report-header">
              <div>
                <span className="muted">Final Executive Report</span>
                <h2>{currentReport.symbol} Market Outlook</h2>
              </div>
              <div className="badges">
                <span className={`sentiment-badge ${currentReport.sentiment.toLowerCase()}`}>
                  {currentReport.sentiment}
                </span>
                {currentReport.data_sources && (
                  <span className="demo-badge">
                    {currentReport.data_sources.news} • {currentReport.data_sources.prices}
                  </span>
                )}
              </div>
            </div>
            <p className="report-body">{currentReport.final_report}</p>
          </section>

          <div className="grid-2">
            <section className="card">
              <div className="agent-label">Agent 1 — Customer Communicator</div>
              <p>{currentReport.communicator_output}</p>
            </section>

            <section className="card">
              <div className="agent-label">Agent 2 — Cryptocurrency News Analyst</div>
              <p>{currentReport.news_analysis}</p>
            </section>
          </div>

          <div className="grid-2">
            <section className="card">
              <div className="agent-label">Agent 3 — Cryptocurrency Price Analyst</div>
              <p>{currentReport.price_analysis}</p>
            </section>

            <section className="card">
              <PriceChart
                series={currentReport.price_series}
                symbol={currentReport.symbol}
              />
            </section>
          </div>

          {currentReport.news_sources?.length > 0 && (
            <section className="card">
              <div className="section-title">
                <Newspaper size={18} />
                <h3>News Sources Retrieved</h3>
              </div>
              <div className="news-list">
                {currentReport.news_sources.map((art, i) => (
                  <div key={i} className="news-item">
                    <a href={art.url} target="_blank" rel="noreferrer">
                      {art.title}
                    </a>
                    <p className="muted">{art.summary}</p>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
