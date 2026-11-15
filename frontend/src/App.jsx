import React, { useState, useRef } from 'react';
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
        const errObj = data || { error_code: 'UNKNOWN_ERROR', message: `Server error (${response.status})` };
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
    <main className="app-shell">
      <div className="app-content">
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
          <ResultView
            data={resultData}
            onReset={handleReset}
          />
        )}

        {state === STATES.ERROR && (
          <ErrorView
            error={errorInfo}
            onTryAgain={handleReset}
          />
        )}
      </div>

      <footer className="app-footer">
        <p>LibreReq • K.S. Institute of Technology, Bengaluru • Books Indent Automation System</p>
      </footer>
    </main>
  );
}
