import React, { useState, useEffect } from 'react';

const STATUS_MESSAGES = [
  'Reading syllabus',
  'Finding books',
  'Building Excel and PDF'
];

export default function ProcessingView({ fileName }) {
  const [msgIndex, setMsgIndex] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setMsgIndex((prev) => (prev + 1) % STATUS_MESSAGES.length);
    }, 2800);
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="processing-container" role="status" aria-live="polite">
      <div className="header-block">
        <span className="institution-badge">K.S. INSTITUTE OF TECHNOLOGY</span>
        <h1 className="main-title">LibreReq</h1>
        <p className="subtitle">Processing syllabus and creating books indent...</p>
      </div>

      <div className="processing-card">
        <div className="spinner-large" aria-hidden="true"></div>

        <h2 className="processing-status-text" data-testid="processing-status">
          {STATUS_MESSAGES[msgIndex]}...
        </h2>

        {fileName && (
          <p className="processing-filename">
            Analyzing <strong>{fileName}</strong>
          </p>
        )}

        <div className="progress-bar-container" aria-hidden="true">
          <div className="progress-bar-animated"></div>
        </div>

        <p className="processing-note">
          Please wait while courses and textbooks are rule-extracted according to VTU regulations.
        </p>
      </div>
    </div>
  );
}
