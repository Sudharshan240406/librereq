import React from 'react';
import { mapErrorToMessage } from '../utils/errorMapper';

export default function ErrorView({ error, onTryAgain }) {
  const friendlyMessage = mapErrorToMessage(error);

  return (
    <div className="error-container" role="alert">
      <div className="header-block">
        <span className="institution-badge">K.S. INSTITUTE OF TECHNOLOGY</span>
        <h1 className="main-title">LibreReq</h1>
        <p className="subtitle">Syllabus Processing Notice</p>
      </div>

      <div className="error-card">
        <div className="error-icon" aria-hidden="true">❌</div>
        <h2 className="error-card-title">Unable to Process Syllabus</h2>
        <p className="error-card-message" data-testid="error-message">
          {friendlyMessage}
        </p>

        <button
          type="button"
          className="btn btn-primary try-again-btn"
          onClick={onTryAgain}
          data-testid="try-again-btn"
        >
          Try again
        </button>
      </div>
    </div>
  );
}
