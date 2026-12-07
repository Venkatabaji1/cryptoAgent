import React, { useEffect, useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { api, getToken, setToken } from './api';
import AuthPage from './components/AuthPage';
import Navbar from './components/Navbar';
import AnalysisPage from './pages/AnalysisPage';
import RagPage from './pages/RagPage';
import ReportsPage from './pages/ReportsPage';

export default function App() {
  const [user, setUser] = useState(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [reports, setReports] = useState([]);
  const [ragDocs, setRagDocs] = useState([]);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      setCheckingAuth(false);
      return;
    }
    api
      .me()
      .then((res) => setUser(res.user))
      .catch(() => setToken(''))
      .finally(() => setCheckingAuth(false));
  }, []);

  useEffect(() => {
    if (user) {
      refreshReports();
      refreshRagDocs();
    }
  }, [user]);

  const refreshReports = async () => {
    try {
      const data = await api.getReports();
      setReports(data.reports || []);
    } catch {
      // ignore
    }
  };

  const refreshRagDocs = async () => {
    try {
      const data = await api.getRagDocs();
      setRagDocs(data.documents || []);
    } catch {
      // ignore
    }
  };

  const handleReportCreated = async () => {
    await refreshReports();
    await refreshRagDocs();
  };

  const handleLogout = () => {
    setToken('');
    setUser(null);
    setReports([]);
    setRagDocs([]);
  };

  if (checkingAuth) {
    return <div className="loading-screen">Loading CryptoPulse AI...</div>;
  }

  return (
    <BrowserRouter>
      {!user ? (
        <Routes>
          <Route path="/login" element={<AuthPage onAuthSuccess={setUser} />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      ) : (
        <div className="app-shell">
          <Navbar
            user={user}
            ragCount={ragDocs.length}
            reportsCount={reports.length}
            onLogout={handleLogout}
          />
          <main className="main-content">
            <Routes>
              <Route
                path="/"
                element={<AnalysisPage onReportCreated={handleReportCreated} />}
              />
              <Route
                path="/rag"
                element={
                  <RagPage ragDocs={ragDocs} onRefreshDocs={refreshRagDocs} />
                }
              />
              <Route
                path="/reports"
                element={
                  <ReportsPage
                    reports={reports}
                    onRefreshReports={refreshReports}
                  />
                }
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
        </div>
      )}
    </BrowserRouter>
  );
}
