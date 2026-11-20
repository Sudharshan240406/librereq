import React from 'react';
import { mapErrorToMessage } from '../utils/errorMapper';

export default function ErrorView({ error, onTryAgain }) {
  const friendlyMessage = mapErrorToMessage(error);

  return (
    <div className="error-card error-container" role="alert">
      <h2 className="error-heading error-card-title" tabIndex={-1}>
        We couldn't process this file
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
