import React, { useState, useEffect, useRef } from 'react';
import UploadView from './components/UploadView';
import ProcessingView from './components/ProcessingView';
import ResultView from './components/ResultView';
import ErrorView from './components/ErrorView';
import './App.css';

export const STATES = {
  UPLOAD: 'UPLOAD',
  PROCESSING: 'PROCESSING',
  RESULT: 'RESULT',
  ERROR: 'ERROR'
};

const TIMEOUT_MS = 120000; // 120 seconds timeout

export default function App() {
  const [resultData, setResultData] = useState(() => {
    try {
      const saved = sessionStorage.getItem('librereq_last_result');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  const [state, setState] = useState(() => {
    try {
      const saved = sessionStorage.getItem('librereq_last_result');
      return saved ? STATES.RESULT : STATES.UPLOAD;
    } catch {
      return STATES.UPLOAD;
    }
  });

  const [currentFile, setCurrentFile] = useState(null);
  const [errorInfo, setErrorInfo] = useState(null);
  const abortControllerRef = useRef(null);
  const workspaceRef = useRef(null);

  useEffect(() => {
    if (state !== STATES.UPLOAD && workspaceRef.current) {
      const timer = setTimeout(() => {
        const heading = workspaceRef.current?.querySelector('h1, h2, [role="heading"]');
        if (heading) {
          heading.scrollIntoView({ behavior: 'smooth', block: 'start' });
          heading.focus();
        } else if (workspaceRef.current) {
          workspaceRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      }, 50);
      return () => clearTimeout(timer);
    }
  }, [state]);

  const handleFileSelected = async (file) => {
    setCurrentFile(file);
    setState(STATES.PROCESSING);
    setErrorInfo(null);

    // Setup 120s timeout controller
    const controller = new AbortController();
    abortControllerRef.current = controller;
    const timeoutId = setTimeout(() => {
      controller.abort();
    }, TIMEOUT_MS);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch('/api/process', {
        method: 'POST',
        body: formData,
        signal: controller.signal
      });

      clearTimeout(timeoutId);

      const data = await response.json().catch(() => null);

      if (!response.ok) {
        const errObj = data || {
          error_code: 'UNKNOWN_ERROR',
          message: `Server error (${response.status})`
        };
        setErrorInfo(errObj);
        setState(STATES.ERROR);
        return;
      }

      setResultData(data);
      try {
        sessionStorage.setItem('librereq_last_result', JSON.stringify(data));
      } catch {
        // ignore storage quota issues
      }
      setState(STATES.RESULT);
    } catch (err) {
      clearTimeout(timeoutId);
      if (err.name === 'AbortError') {
        setErrorInfo({ error_code: 'TIMEOUT_ERROR' });
      } else {
        setErrorInfo(err);
      }
      setState(STATES.ERROR);
    }
  };

  const handleError = (error) => {
    setErrorInfo(error);
    setState(STATES.ERROR);
  };

  const handleReset = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    try {
      sessionStorage.removeItem('librereq_last_result');
    } catch {
      // ignore
    }
    setCurrentFile(null);
    setResultData(null);
    setErrorInfo(null);
    setState(STATES.UPLOAD);
  };

  return (
    <div className="app-shell">
      {/* Institutional Top Strip */}
      <header className="catalogue-top-strip">
        <div className="top-strip-inner">
          <span className="top-strip-desktop">K.S. Institute of Technology</span>
          <span className="top-strip-desktop">Department of CSE</span>
          <span className="top-strip-mobile">KSIT · Dept. of CSE</span>
        </div>
      </header>

      {/* Main Asymmetric Layout */}
      <main className="catalogue-main">
        <div className="catalogue-grid">
          {/* Left Column: Brand & Subtitle only */}
          <aside className="catalogue-sidebar">
            <div className="brand-row">
              <svg
                className="brand-mark-svg"
                viewBox="0 0 32 32"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                aria-hidden="true"
              >
                <line
                  x1="4"
                  y1="26"
                  x2="28"
                  y2="26"
                  stroke="#14213d"
                  strokeWidth="2"
                  strokeLinecap="round"
                />
                <rect x="6" y="8" width="5" height="18" rx="1" fill="#14213d" />
                <line
                  x1="6"
                  y1="12"
                  x2="11"
                  y2="12"
                  stroke="#d6ad55"
                  strokeWidth="1.5"
                />
                <rect x="13" y="5" width="5" height="21" rx="1" fill="#b5832a" />
                <line
                  x1="13"
                  y1="9"
                  x2="18"
                  y2="9"
                  stroke="#14213d"
                  strokeWidth="1.5"
                />
                <g transform="rotate(12 20 26)">
                  <rect
                    x="20"
                    y="8"
                    width="5"
                    height="18"
                    rx="1"
                    fill="#2f4b7c"
                  />
                  <line
                    x1="20"
                    y1="12"
                    x2="25"
                    y2="12"
                    stroke="#d6ad55"
                    strokeWidth="1.5"
                  />
                </g>
              </svg>
              <h1 className="brand-title main-title">LibreReq</h1>
            </div>

            <p className="brand-subtitle subtitle">
              Upload a VTU syllabus PDF to generate the Books Indent
            </p>
          </aside>

          {/* Right Column: Working Area */}
          <section
            ref={workspaceRef}
            className="catalogue-workspace"
            aria-label="Workspace"
          >
            {state === STATES.UPLOAD && (
              <UploadView
                onFileSelected={handleFileSelected}
                onError={handleError}
              />
            )}

            {state === STATES.PROCESSING && (
              <ProcessingView fileName={currentFile?.name} />
            )}

            {state === STATES.RESULT && (
              <ResultView data={resultData} onReset={handleReset} />
            )}

            {state === STATES.ERROR && (
              <ErrorView error={errorInfo} onTryAgain={handleReset} />
            )}
          </section>
        </div>
      </main>

      {/* Footer */}
      <footer className="catalogue-footer">
        <p>Mini project BCS586, KSIT CSE, Batch 2027_CSE_34</p>
      </footer>
    </div>
  );
}
