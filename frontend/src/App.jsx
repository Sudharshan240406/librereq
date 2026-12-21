import React, { useState, useEffect, useRef } from 'react';
import UploadView from './components/UploadView';
import ProcessingView from './components/ProcessingView';
import ResultView from './components/ResultView';
import ErrorView from './components/ErrorView';
import Shelf from './components/Shelf';
import { apiUrl } from './api';
import './App.css';

export const STATES = {
  UPLOAD: 'UPLOAD',
  PROCESSING: 'PROCESSING',
  RESULT: 'RESULT',
  ERROR: 'ERROR'
};

const TIMEOUT_MS = 120000; // 120 seconds timeout

const BRAND_STEPS = [
  {
    num: 1,
    desktop: 'Upload the syllabus PDF',
    mobile: 'Upload'
  },
  {
    num: 2,
    desktop: "We read every course's book list",
    mobile: 'We read it'
  },
  {
    num: 3,
    desktop: 'Download the Excel and the PDF',
    mobile: 'Download'
  }
];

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
  const [isWakingUp, setIsWakingUp] = useState(false);
  const abortControllerRef = useRef(null);
  const workspaceRef = useRef(null);

  // Background health check for Render free-tier cold start notice
  useEffect(() => {
    let settled = false;
    const controller = new AbortController();

    const wakeTimer = setTimeout(() => {
      if (!settled) {
        setIsWakingUp(true);
      }
    }, 5000);

    Promise.resolve()
      .then(() => fetch(apiUrl('/health'), { signal: controller.signal }))
      .catch(() => null)
      .finally(() => {
        settled = true;
        clearTimeout(wakeTimer);
        setIsWakingUp(false);
      });

    return () => {
      settled = true;
      clearTimeout(wakeTimer);
      controller.abort();
    };
  }, []);

  useEffect(() => {
    if (state !== STATES.UPLOAD && workspaceRef.current) {
      const timer = setTimeout(() => {
        const heading = workspaceRef.current?.querySelector('h2, [role="heading"]');
        if (heading) {
          heading.scrollIntoView?.({ behavior: 'smooth', block: 'start' });
          heading.focus?.();
        } else if (workspaceRef.current) {
          workspaceRef.current.scrollIntoView?.({ behavior: 'smooth', block: 'start' });
        }
      }, 50);
      return () => clearTimeout(timer);
    }
  }, [state]);

  const handleFileSelected = async (file) => {
    setCurrentFile(file);
    setState(STATES.PROCESSING);
    setErrorInfo(null);

    const controller = new AbortController();
    abortControllerRef.current = controller;
    const timeoutId = setTimeout(() => {
      controller.abort();
    }, TIMEOUT_MS);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch(apiUrl('/api/process'), {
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
      <header className="brand-panel">
        <div className="brand-panel-content">
          <div className="brand-identity">
            <div className="ksit-logo-badge">
              <img
                src="/ksit-logo.png"
                alt="KSIT Logo"
                className="ksit-logo-img"
              />
            </div>
            <div className="brand-titles">
              <h1 className="brand-title main-title">LibreReq</h1>
              <p className="brand-college">
                K.S. Institute of Technology, Bengaluru
              </p>
            </div>
          </div>

          <p className="brand-tagline subtitle">
            Turn a VTU syllabus into the library&apos;s Books Indent.
          </p>

          <ol className="brand-steps">
            {BRAND_STEPS.map((step) => (
              <li key={step.num} className="brand-step-item">
                <span className="brand-step-num" aria-hidden="true">
                  {step.num}
                </span>
                <span className="step-text-desktop">{step.desktop}</span>
                <span className="step-text-mobile">{step.mobile}</span>
              </li>
            ))}
          </ol>
        </div>

        <div className="brand-shelf-bottom">
          <Shelf />
        </div>
      </header>

      <main
        ref={workspaceRef}
        className="working-area"
        aria-label="Workspace"
      >
        <div className="working-area-inner">
          {state === STATES.UPLOAD && (
            <UploadView
              onFileSelected={handleFileSelected}
              onError={handleError}
              isWakingUp={isWakingUp}
            />
          )}

          {state === STATES.PROCESSING && (
            <ProcessingView fileName={currentFile?.name} />
          )}

          {state === STATES.RESULT && (
            <ResultView data={resultData} onReset={handleReset} />
          )}

          {state === STATES.ERROR && (
            <ErrorView
              error={errorInfo}
              fileName={currentFile?.name}
              onTryAgain={handleReset}
            />
          )}
        </div>
      </main>
    </div>
  );
}
