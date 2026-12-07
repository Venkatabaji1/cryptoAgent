import React, { useState } from 'react';
import { BookOpen, FileText, Trash2, Upload } from 'lucide-react';
import { api } from '../api';

export default function RagPage({ ragDocs, onRefreshDocs }) {
  const [ragQuestion, setRagQuestion] = useState('');
  const [ragSymbolFilter, setRagSymbolFilter] = useState('');
  const [ragAnswer, setRagAnswer] = useState(null);
  const [askingRag, setAskingRag] = useState(false);
  const [noteTitle, setNoteTitle] = useState('');
  const [noteSymbol, setNoteSymbol] = useState('');
  const [noteContent, setNoteContent] = useState('');
  const [ragStatus, setRagStatus] = useState('');
  const [ragError, setRagError] = useState('');

  const handleAskRag = async (e) => {
    e.preventDefault();
    if (!ragQuestion.trim()) return;
    setAskingRag(true);
    setRagStatus('');
    setRagError('');
    try {
      const res = await api.askRag(ragQuestion.trim(), ragSymbolFilter.trim());
      setRagAnswer(res);
    } catch (err) {
      setRagError(err.message);
    } finally {
      setAskingRag(false);
    }
  };

  const handleAddNote = async (e) => {
    e.preventDefault();
    setRagStatus('');
    setRagError('');
    try {
      await api.addRagDoc({
        title: noteTitle,
        content: noteContent,
        symbol: noteSymbol || null,
      });
      setNoteTitle('');
      setNoteSymbol('');
      setNoteContent('');
      setRagStatus('Research note indexed into RAG Knowledge Base.');
      await onRefreshDocs?.();
    } catch (err) {
      setRagError(err.message);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setRagStatus('');
    setRagError('');
    try {
      await api.uploadRagFile(file, noteSymbol || null);
      setRagStatus(`Indexed "${file.name}" into RAG Knowledge Base.`);
      await onRefreshDocs?.();
    } catch (err) {
      setRagError(err.message);
    } finally {
      e.target.value = '';
    }
  };

  const handleDeleteDoc = async (docId) => {
    try {
      await api.deleteRagDoc(docId);
      await onRefreshDocs?.();
    } catch {
      // ignore
    }
  };

  return (
    <div className="grid-2">
      <section className="card stack">
        <div className="section-title">
          <BookOpen size={18} />
          <h2>Ask Your Crypto Knowledge Base (RAG)</h2>
        </div>
        <p className="muted">
          Query across all your uploaded research notes and auto-indexed analysis reports.
        </p>

        <form onSubmit={handleAskRag} className="stack-sm">
          <input
            type="text"
            placeholder="Ask a question (e.g., What are the recent BTC catalysts?)"
            value={ragQuestion}
            onChange={(e) => setRagQuestion(e.target.value)}
          />
          <div className="row">
            <input
              type="text"
              placeholder="Optional ticker filter (e.g. BTC)"
              value={ragSymbolFilter}
              onChange={(e) => setRagSymbolFilter(e.target.value)}
              style={{ maxWidth: '200px' }}
            />
            <button type="submit" className="btn-primary" disabled={askingRag}>
              {askingRag ? 'Searching...' : 'Ask RAG'}
            </button>
          </div>
        </form>

        {ragError && <div className="error-banner">{ragError}</div>}

        {ragAnswer && (
          <div className="rag-answer-box">
            <h4>Answer</h4>
            <p style={{ whiteSpace: 'pre-wrap' }}>{ragAnswer.answer}</p>
            {ragAnswer.sources?.length > 0 && (
              <div className="sources-list">
                <strong>Cited Sources:</strong>
                {ragAnswer.sources.map((s, idx) => (
                  <div key={s.chunk_id} className="source-chip">
                    <span>
                      [{idx + 1}] {s.title} ({s.doc_type}) — score {s.score}
                    </span>
                    <p className="muted">{s.content}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </section>

      <section className="card stack">
        <div className="section-title">
          <FileText size={18} />
          <h2>Index Notes &amp; Documents</h2>
        </div>

        <form onSubmit={handleAddNote} className="stack-sm">
          <div className="row">
            <input
              type="text"
              required
              placeholder="Note title (e.g., BTC ETF Inflow Thesis)"
              value={noteTitle}
              onChange={(e) => setNoteTitle(e.target.value)}
            />
            <input
              type="text"
              placeholder="Symbol (BTC)"
              value={noteSymbol}
              onChange={(e) => setNoteSymbol(e.target.value)}
              style={{ maxWidth: '120px' }}
            />
          </div>
          <textarea
            rows={4}
            required
            minLength={10}
            placeholder="Paste research notes, whitepaper excerpts, or market observations..."
            value={noteContent}
            onChange={(e) => setNoteContent(e.target.value)}
          />
          <div className="row">
            <button type="submit" className="btn-primary">
              Save &amp; Index Note
            </button>
            <label className="btn-secondary upload-btn">
              <Upload size={15} /> Upload .txt / .md
              <input
                type="file"
                accept=".txt,.md,.csv,.json"
                hidden
                onChange={handleFileUpload}
              />
            </label>
          </div>
        </form>

        {ragStatus && <div className="info-banner">{ragStatus}</div>}

        <div className="doc-list">
          <h3>Indexed Documents ({ragDocs.length})</h3>
          {ragDocs.length === 0 ? (
            <p className="muted">No documents indexed yet.</p>
          ) : (
            ragDocs.map((doc) => (
              <div key={doc.id} className="doc-item">
                <div>
                  <strong>{doc.title}</strong>
                  <div className="muted">
                    {doc.doc_type} {doc.symbol ? `• ${doc.symbol}` : ''} • {doc.chunk_count} chunks
                  </div>
                </div>
                <button
                  className="btn-ghost danger"
                  onClick={() => handleDeleteDoc(doc.id)}
                  title="Delete document"
                >
                  <Trash2 size={15} />
                </button>
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
