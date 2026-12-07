import React from 'react';
import { NavLink } from 'react-router-dom';
import { Bot, BookOpen, History, LogOut, TrendingUp } from 'lucide-react';

export default function Navbar({ user, ragCount, reportsCount, onLogout }) {
  return (
    <header className="topbar">
      <div className="topbar-left">
        <div className="brand-icon small">
          <TrendingUp size={18} />
        </div>
        <div>
          <strong>CryptoPulse AI</strong>
          <span className="pill-sub">LangChain + Groq + Exa + RAG</span>
        </div>
      </div>

      <nav className="nav-tabs">
        <NavLink
          to="/"
          end
          className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
        >
          <Bot size={16} /> Multi-Agent Analysis
        </NavLink>
        <NavLink
          to="/rag"
          className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
        >
          <BookOpen size={16} /> RAG Knowledge Base ({ragCount})
        </NavLink>
        <NavLink
          to="/reports"
          className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
        >
          <History size={16} /> Saved Reports ({reportsCount})
        </NavLink>
      </nav>

      <div className="topbar-right">
        <span className="user-name">{user.name}</span>
        <button className="btn-ghost" onClick={onLogout} title="Sign Out">
          <LogOut size={16} />
        </button>
      </div>
    </header>
  );
}
