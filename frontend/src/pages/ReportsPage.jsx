import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { History, Trash2 } from 'lucide-react';
import { api } from '../api';

export default function ReportsPage({ reports, onRefreshReports }) {
  const navigate = useNavigate();
  const [error, setError] = useState('');

  const handleOpenReport = async (id) => {
    setError('');
    try {
      const detail = await api.getReport(id);
      navigate('/', { state: { report: detail } });
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteReport = async (id) => {
    try {
      await api.deleteReport(id);
      await onRefreshReports?.();
    } catch {
      // ignore
    }
  };

  return (
    <section className="card stack">
      <div className="section-title">
        <History size={18} />
        <h2>Saved Analysis Reports</h2>
      </div>
      {error && <div className="error-banner">{error}</div>}
      {reports.length === 0 ? (
        <p className="muted">
          No reports yet. Run your first multi-agent analysis on the Analysis page.
        </p>
      ) : (
        <div className="history-list">
          {reports.map((r) => (
            <div key={r.id} className="history-item">
              <div
                className="history-clickable"
                onClick={() => handleOpenReport(r.id)}
              >
                <div className="row">
                  <strong>{r.symbol}</strong>
                  <span className={`sentiment-badge ${r.sentiment.toLowerCase()}`}>
                    {r.sentiment}
                  </span>
                  <span className="muted">
                    {new Date(r.created_at).toLocaleString()}
                  </span>
                </div>
                <p className="muted">{r.final_report}</p>
              </div>
              <button
                className="btn-ghost danger"
                onClick={() => handleDeleteReport(r.id)}
                title="Delete report"
              >
                <Trash2 size={16} />
              </button>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
