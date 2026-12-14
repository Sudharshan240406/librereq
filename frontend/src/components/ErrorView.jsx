import React from 'react';
import { mapErrorToMessage } from '../utils/errorMapper';

export default function ErrorView({ error, fileName, onTryAgain }) {
  const friendlyMessage = mapErrorToMessage(error);

  return (
    <div className="work-card error-card error-container state-enter" role="alert">
      {fileName && (
        <span className="error-file-chip" data-testid="error-file-chip">
          {fileName}
        </span>
      )}
      <h2 className="error-heading error-card-title" tabIndex={-1}>
        We couldn&apos;t process this file
      </h2>
      <p className="error-message" data-testid="error-message">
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
  );
}
